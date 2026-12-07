#!/usr/bin/env bash
# TamBot: one-time setup on the Raspberry Pi (Raspberry Pi OS Bookworm 64-bit, with desktop).
#
#   cd ~/tambot && ./deploy/setup-pi.sh [--sample-data] [--allow-lan]
#
#   --sample-data  add the 11 sample medicines (testing only: NOT pharmacy-verified)
#   --allow-lan    let other computers on the network open the admin panel (port 8000).
#                  The admin panel has no sign-in yet, so the default is this Pi only.
#
# Run it as the user the kiosk logs in as (not root); it asks for sudo where needed.
# Safe to run again: every step skips work that is already done.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$REPO/backend"
MODELS="$BACKEND/models_data"
KIOSK_USER="$(id -un)"
HOST=127.0.0.1
SAMPLE_DATA=0
for arg in "$@"; do
  case "$arg" in
    --sample-data) SAMPLE_DATA=1 ;;
    --allow-lan) HOST=0.0.0.0 ;;
    *) echo "Unknown option: $arg"; exit 1 ;;
  esac
done

VOSK_MODEL=vosk-model-small-en-us-0.15
PIPER_VOICE=en_US-lessac-medium
PIPER_URL=https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium
OLLAMA_MODEL=qwen2.5:1.5b # keep in step with OLLAMA_MODEL in backend/.env.example

step() { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mSTOPPED: %s\033[0m\n' "$*"; exit 1; }

[[ $EUID -ne 0 ]] || fail "run as the kiosk user, not with sudo (the script calls sudo itself)."

# ---------------------------------------------------------------------------
step "1/9 System packages"
# Chromium's package is 'chromium' on current Pi OS images, 'chromium-browser' on older ones.
if apt-cache policy chromium 2>/dev/null | grep -q 'Candidate: [0-9]'; then CHROMIUM=chromium; else CHROMIUM=chromium-browser; fi
sudo apt-get update
# libzbar0: barcodes · tesseract-ocr: label reading · libportaudio2: microphone
sudo apt-get install -y python3-venv python3-dev libzbar0 tesseract-ocr libportaudio2 alsa-utils curl unzip "$CHROMIUM"

PY_VERSION="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
[[ "$PY_VERSION" == "3.11" ]] || echo "WARNING: Python $PY_VERSION found; TamBot is tested on 3.11 (Bookworm's default)."

# ---------------------------------------------------------------------------
step "2/9 Camera and sound permissions for $KIOSK_USER"
sudo usermod -aG video,audio "$KIOSK_USER"

# ---------------------------------------------------------------------------
step "3/9 Python packages (backend/.venv)"
[[ -d "$BACKEND/.venv" ]] || python3 -m venv "$BACKEND/.venv"
"$BACKEND/.venv/bin/pip" install --upgrade pip
"$BACKEND/.venv/bin/pip" install -r "$BACKEND/requirements.txt"

# ---------------------------------------------------------------------------
step "4/9 Speech models (backend/models_data) and local AI (Ollama)"
if [[ -d "$MODELS/$VOSK_MODEL/am" ]]; then
  echo "Vosk model already there."
else
  curl -fL --retry 3 -o /tmp/vosk.zip "https://alphacephei.com/vosk/models/$VOSK_MODEL.zip"
  unzip -q -o /tmp/vosk.zip -d "$MODELS" && rm /tmp/vosk.zip
fi
for f in "$PIPER_VOICE.onnx" "$PIPER_VOICE.onnx.json"; do
  if [[ -s "$MODELS/$f" ]]; then echo "$f already there."; else curl -fL --retry 3 -o "$MODELS/$f" "$PIPER_URL/$f"; fi
done
# Speech recognition (Whisper); Vosk above is the fallback
if [[ -s "$MODELS/whisper-base.en/model.bin" ]]; then
  echo "Whisper model already there."
else
  "$BACKEND/.venv/bin/python" -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-base.en', local_dir='$MODELS/whisper-base.en', allow_patterns=['*.json', '*.txt', 'model.bin'])"
fi
# Filipino and Cebuano voices (Meta MMS-TTS, non-commercial licence; see models_data/README.md)
for m in mms-tts-tgl mms-tts-ceb; do
  if [[ -s "$MODELS/$m/config.json" ]]; then
    echo "$m already there."
  else
    "$BACKEND/.venv/bin/python" -c "from huggingface_hub import snapshot_download; snapshot_download('facebook/$m', local_dir='$MODELS/$m', allow_patterns=['*.json', '*.safetensors'])"
  fi
done

# Local AI for "Ask about this medicine". Ollama's installer adds its own systemd service
# (ollama.service, localhost:11434 only). Needs a Pi 5 with 8 GB; without it, Ask still answers
# suggested and clearly matched questions from the record.
if command -v ollama >/dev/null; then
  echo "Ollama already installed."
else
  curl -fsSL https://ollama.com/install.sh | sh
fi
sudo systemctl enable --now ollama
for _ in $(seq 1 30); do curl -fs http://127.0.0.1:11434/api/version >/dev/null && break; sleep 1; done
ollama pull "$OLLAMA_MODEL"

# ---------------------------------------------------------------------------
step "5/9 Settings (backend/.env)"
if [[ -f "$BACKEND/.env" ]]; then
  echo "backend/.env exists; leaving it as it is."
else
  cp "$BACKEND/.env.example" "$BACKEND/.env"
  echo "Created backend/.env from .env.example."
fi

# ---------------------------------------------------------------------------
step "6/9 Database (backend/tambot.db)"
# Importing the app creates any missing tables; existing data is never touched.
(cd "$BACKEND" && .venv/bin/python -c "import app.main" && echo "Tables ready.")
if [[ $SAMPLE_DATA -eq 1 ]]; then
  (cd "$BACKEND" && .venv/bin/python -m app.seed)
fi
# Philippine FDA product list for the admin's "Add medicine" form (~23 MB, downloaded once).
(cd "$BACKEND" && .venv/bin/python -m app.fda_import --if-empty)

# ---------------------------------------------------------------------------
step "7/9 Kiosk screen files (frontend/dist)"
if [[ -f "$REPO/frontend/dist/index.html" ]]; then
  echo "frontend/dist found."
elif command -v node >/dev/null && [[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ]]; then
  (cd "$REPO/frontend" && npm ci && npm run build)
else
  fail "frontend/dist is missing. On your PC run 'npm run build' in frontend/, then copy the
frontend/dist folder to $REPO/frontend/dist on the Pi and run this script again.
(Or install Node.js 20+ on the Pi; Bookworm's own Node is too old for Vite.)"
fi

# ---------------------------------------------------------------------------
step "8/9 Backend service (systemd: tambot.service)"
sudo tee /etc/systemd/system/tambot.service >/dev/null <<EOF
[Unit]
Description=TamBot backend (API + kiosk screens)
After=network.target sound.target

[Service]
User=$KIOSK_USER
Group=$KIOSK_USER
SupplementaryGroups=audio video
WorkingDirectory=$BACKEND
# The microphone goes through the desktop's sound server (PipeWire), which lives in the kiosk
# user's session folder; this lets the service reach it once the desktop has started.
Environment=XDG_RUNTIME_DIR=/run/user/$(id -u)
ExecStart=$BACKEND/.venv/bin/uvicorn app.main:app --host $HOST --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable tambot.service
sudo systemctl restart tambot.service
echo "tambot.service enabled (starts on every boot) and started."

# ---------------------------------------------------------------------------
step "9/9 Full-screen kiosk on boot"
chmod +x "$REPO/deploy/kiosk.sh"
# Log in to the desktop automatically, and never blank the screen.
sudo raspi-config nonint do_boot_behaviour B4
sudo raspi-config nonint do_blanking 1
# Start kiosk.sh with the desktop. Pi OS has used three desktops; set up whichever exists.
# kiosk.sh exits if a kiosk window is already open, so two of these firing is harmless.
mkdir -p "$HOME/.config/autostart"
cat >"$HOME/.config/autostart/tambot-kiosk.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=TamBot kiosk
Exec=$REPO/deploy/kiosk.sh
EOF
if command -v labwc >/dev/null; then # Wayland, labwc (Pi OS since late 2024)
  mkdir -p "$HOME/.config/labwc"
  grep -qs "deploy/kiosk.sh" "$HOME/.config/labwc/autostart" || echo "$REPO/deploy/kiosk.sh &" >>"$HOME/.config/labwc/autostart"
fi
if [[ -f "$HOME/.config/wayfire.ini" ]] && ! grep -q "deploy/kiosk.sh" "$HOME/.config/wayfire.ini"; then # Wayland, wayfire
  grep -q '^\[autostart\]' "$HOME/.config/wayfire.ini" || printf '\n[autostart]\n' >>"$HOME/.config/wayfire.ini"
  sed -i "/^\[autostart\]/a tambot = $REPO/deploy/kiosk.sh" "$HOME/.config/wayfire.ini"
fi

step "Done"
echo "Check the backend:  curl http://localhost:8000/api/health"
echo "Backend log:        journalctl -u tambot -f"
echo "Reboot to start the kiosk:  sudo reboot"
