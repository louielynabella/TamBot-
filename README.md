# TamBot

TamBot is a medicine-check kiosk for hospital ward staff. A nurse puts up to five medicine
packages under the camera. TamBot reads the barcodes, shows each medicine's pharmacy-verified
record and warns about look-alike/sound-alike (LASA) medicines before anything is given.
It can read records aloud and take questions by voice, in English, Filipino and Cebuano.

Pharmacy admins use a separate desktop/tablet screen to manage medicine records, look-alike
pairs, linked barcodes and kiosk status.

It runs on a Raspberry Pi with a touchscreen, camera, mic and speaker, and is built to work
**offline**: fonts, speech models and the database all live on the device.

> Status: all features work offline: medicine database + admin panel, barcode scanning,
> label reading (OCR), read aloud (Piper for English, MMS-TTS for Filipino/Cebuano), English voice
> commands (Whisper), Ask about a medicine (local AI), and kiosk screens in English, Filipino and
> Cebuano (Filipino/Cebuano text is a draft for native speakers to check). Still to come: admin
> sign-in, UPS battery status, Filipino/Cebuano medicine text (entered by Pharmacy).
> See "Deploy on the Raspberry Pi".

**New to the project? Start with [NEXT-STEPS.md](NEXT-STEPS.md)**: what works, how to get
it running, and the team's to-do list.

## Folder structure

```
TamBot/
├── backend/                 FastAPI + SQLite
│   ├── app/
│   │   ├── main.py          app setup, CORS, routers, serves frontend/dist in production
│   │   ├── database.py      engine, session, Base
│   │   ├── models.py        SQLAlchemy tables
│   │   ├── routers/         one file per feature: health, users, medicines, ask, scans, ocr, voice
│   │   └── services/        hardware code: camera, scanner, ocr, tts, stt (real); power (stub)
│   ├── models_data/         downloaded Whisper, Vosk, Piper and MMS-TTS models (gitignored; see its README)
│   ├── tests/               check_ask.py: safety checks for Ask (python -m tests.check_ask)
│   ├── requirements.txt
│   └── .env.example         copy to .env
├── deploy/                  Raspberry Pi: setup-pi.sh (one-time setup), kiosk.sh (Chromium kiosk)
├── frontend/                React (Vite)
│   └── src/
│       ├── styles/          tokens.css (all colours/sizes), typography, global
│       ├── components/      atoms / molecules / organisms (see COMPONENT-MAP.md)
│       ├── layouts/         kiosk (personnel) and admin shells
│       ├── pages/           personnel/, admin/, login, dev/ (component gallery)
│       ├── services/        api.js (all backend calls), mockData.js (signed-in admin only)
│       ├── i18n/            kiosk screen text: en.js, fil.js, ceb.js (fil/ceb: drafts to review)
│       └── assets/mascot/   mascot pose images (drop exports here)
└── design/                  mockups and component sheets (reference only)
```

## Install order

Install in this order on the dev PC. Steps 5–8 add the system programs and model files the
hardware features need; the kiosk still opens without them (each feature shows a clear message).
On the Pi, `deploy/setup-pi.sh` does all of this.

| # | What | Windows (dev) | Raspberry Pi OS Bookworm |
|---|---|---|---|
| 1 | Python 3.11, VS Code, Git | `winget install Python.Python.3.11 Microsoft.VisualStudioCode Git.Git` | Python 3.11 ships with Bookworm; `sudo apt install git python3-venv` |
| 2 | Node.js LTS | `winget install OpenJS.NodeJS.LTS` | NodeSource LTS repo, or build the frontend on your PC and copy `dist/` |
| 3 | React + react-router-dom | `cd frontend && npm install` (already in package.json) | same |
| 4 | FastAPI stack | `pip install -r backend/requirements.txt` (in the venv) | same |
| 5 | Scanning | installed by step 4. pyzbar also needs the **Visual C++ 2013 x64 runtime** (`vcredist_x64.exe` from Microsoft) | `sudo apt install libzbar0` |
| 6 | Label reading (OCR) | packages installed by step 4; install the **Tesseract** program (UB Mannheim installer, default folder) | `sudo apt install tesseract-ocr` |
| 7 | Voice commands (Whisper; Vosk as fallback) | installed by step 4; download both models into `backend/models_data/` | `sudo apt install libportaudio2`, then same |
| 8 | Read aloud (Piper for English; MMS-TTS for Filipino/Cebuano) | installed by step 4 (includes PyTorch, a large download); download the Piper voice and the two MMS model folders into `backend/models_data/` | same |
| 9 | Ask about a medicine (local AI) | `winget install Ollama.Ollama`, then `ollama pull qwen2.5:1.5b` (about 1 GB; no account needed: choose "use Ollama locally") | `curl -fsSL https://ollama.com/install.sh \| sh`, then same pull (Pi 5, 8 GB) |

Model downloads: see [backend/models_data/README.md](backend/models_data/README.md).
After uncommenting a block in `requirements.txt`, re-run `pip install -r requirements.txt`.

## Setup: Windows (development)

Do this once, in PowerShell, from the repo folder. Each feature that is missing a program or
model just shows a clear message on the kiosk, so you can do steps 3-5 later.

**1. Programs** (skip what you already have; open a new terminal afterwards):

```powershell
winget install Python.Python.3.11
winget install OpenJS.NodeJS.LTS
winget install Git.Git
winget install UB-Mannheim.TesseractOCR      # label reading
winget install Ollama.Ollama                 # Ask about a medicine
```

pyzbar (barcodes) also needs the **Visual C++ 2013 x64 runtime** (`vcredist_x64.exe` from
Microsoft) if it isn't installed already.

**2. Backend and frontend:**

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt   # includes PyTorch for the Filipino/Cebuano voices (large)
copy .env.example .env
python -m app.seed                # sample medicines (creates backend/tambot.db)
python -m app.fda_import          # Philippine FDA product list for the admin form (~23 MB download, once)

cd ..\frontend
npm install
copy .env.example .env
```

**3. Speech models** (into `backend/models_data/`, with the backend venv active, from `backend/`):

```powershell
# Voice commands: Whisper (English, ~145 MB)
python -c "from huggingface_hub import snapshot_download as d; d('Systran/faster-whisper-base.en', local_dir='models_data/whisper-base.en', allow_patterns=['*.json', '*.txt', 'model.bin'])"

# Voice commands, fallback: Vosk (~40 MB)
curl.exe -L -o vosk.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
Expand-Archive vosk.zip models_data; del vosk.zip

# Read aloud in English: Piper (~63 MB)
$piper = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium"
curl.exe -L -o models_data/en_US-lessac-medium.onnx "$piper/en_US-lessac-medium.onnx"
curl.exe -L -o models_data/en_US-lessac-medium.onnx.json "$piper/en_US-lessac-medium.onnx.json"

# Read aloud in Filipino and Cebuano: MMS-TTS (~145 MB each)
python -c "from huggingface_hub import snapshot_download as d; [d(f'facebook/{m}', local_dir=f'models_data/{m}', allow_patterns=['*.json', '*.safetensors']) for m in ('mms-tts-tgl', 'mms-tts-ceb')]"
```

Details, other voices and licences: [backend/models_data/README.md](backend/models_data/README.md).

**4. Local AI for Ask** (once; works offline afterwards):

```powershell
ollama pull qwen2.5:1.5b
```

Ollama runs in the background after install (its icon is in the system tray). If Windows asks,
choose to use it locally; no account is needed. Without Ollama, Ask still answers the suggested
questions and clear section questions ("what are the side effects?") from the record.

**5. Check** everything works: see "Check the setup" below.

### Already set up? After pulling new changes

```powershell
cd backend
.venv\Scripts\Activate.ps1
pip install -r requirements.txt   # if requirements.txt changed
cd ..\frontend
npm install                       # if package.json changed
```

Then compare `backend/.env.example` with your `backend/.env` and copy over any new lines, and
download any model that `backend/models_data/README.md` lists but you don't have yet (step 3).
If you don't have the FDA list yet (the admin's "Find in the FDA list" says it isn't loaded),
run `python -m app.fda_import` in `backend/`. Restart the backend afterwards.

### Check the setup

With the backend running (see "Run"):

| What | How | Working if |
|---|---|---|
| Backend | open http://localhost:8000/api/health | `{"status":"ok",...}` |
| Ollama running | `curl.exe http://127.0.0.1:11434/api/version` | a version number (if it fails: start Ollama from the Start menu) |
| AI model downloaded | `ollama list` | `qwen2.5:1.5b` is listed |
| AI model loaded now | `ollama ps` | it's listed after the first question (stays loaded 30 min) |
| Ask uses the AI | on the kiosk, open a medicine > Ask, type "does it cause dizziness?" | the answer is labelled "AI answer from the record" |
| Ask safety checks | `python -m tests.check_ask` in `backend/` (venv active; no AI needed) | `All ... checks passed.` |
| Read aloud | open any medicine on the kiosk | it starts reading by itself |
| Filipino/Cebuano screens | on the welcome screen pick Filipino or Cebuano | the home screen says "Ano ang kailangan mo?" / "Unsa ang imong kinahanglan?" |

On the Ask screen, "The AI isn't running on this kiosk" means Ollama isn't running, and "The AI
model isn't installed" means `ollama pull qwen2.5:1.5b` is still needed. A typed question that
gets "Not in TamBot's record" is not an error: the AI answered, but the answer didn't match the
record, so it was blocked.

## Deploy on the Raspberry Pi

Target: Raspberry Pi 4 or 5 (4 GB+), **Raspberry Pi OS Bookworm 64-bit with desktop**,
touchscreen, USB webcam, USB microphone, speaker. On the Pi, the backend serves the built
screens itself, and Chromium opens them full screen on boot: no Vite, no second terminal.

1. **On your PC**, build the screens (Node isn't needed on the Pi this way):

   ```bash
   cd frontend
   npm run build          # creates frontend/dist/
   ```

2. **On the Pi**, get the code and copy `frontend/dist/` from your PC into it:

   ```bash
   sudo apt update && sudo apt install -y git
   git clone <repo-url> ~/tambot
   # then from the PC, e.g.:  scp -r frontend/dist pi@<pi-address>:~/tambot/frontend/
   ```

3. **On the Pi**, run the setup script as the user that will log in to the kiosk:

   ```bash
   cd ~/tambot
   ./deploy/setup-pi.sh                 # add --sample-data for the 11 test medicines
   sudo reboot
   ```

   It installs the system packages (zbar, Tesseract, PortAudio, Chromium), creates
   `backend/.venv` and installs `requirements.txt`, downloads the Vosk model, the Piper voice
   and the two MMS-TTS voices into `backend/models_data/`, installs Ollama and pulls the AI
   model, creates `backend/.env` and the database, installs the
   `tambot` systemd service (backend on port 8000, starts on boot, restarts if it crashes), and
   makes the desktop log in automatically, never blank the screen and open
   [deploy/kiosk.sh](deploy/kiosk.sh) (Chromium in kiosk mode at `/personnel`). Running it
   again is safe.

After the reboot the kiosk opens on its own. Useful commands on the Pi:

| What | Command |
|---|---|
| Backend running? | `curl http://localhost:8000/api/health` |
| AI (Ollama) running? | `systemctl status ollama`, then `ollama list` |
| Backend log (live) | `journalctl -u tambot -f` |
| Restart backend after changes | `sudo systemctl restart tambot` |
| Leave the kiosk (maintenance) | `pkill -f deploy/kiosk.sh; pkill chromium` (from SSH or a terminal) |
| Admin panel | open http://localhost:8000/admin/medicines on the Pi |
| Update | `git pull`, copy a fresh `frontend/dist/`, `./deploy/setup-pi.sh`, `sudo systemctl restart tambot` |

**Security:** the admin panel has no sign-in yet, so the backend only listens on the Pi itself
(`127.0.0.1`). `./deploy/setup-pi.sh --allow-lan` opens port 8000 to the network so the
pharmacy can use the admin panel from a PC; only do that on a trusted network.

### Must be tested on the real Pi

Everything below works on the Windows dev PC, but depends on the Pi's hardware, OS image or
speed, so check each one on the device before the thesis demo:

1. **pip install on ARM**: `opencv-python-headless`, `onnxruntime` (Piper), `vosk` and
   `pyzbar` all install from wheels on 64-bit Pi OS; watch step 3 of the script for errors.
   32-bit Pi OS is not supported (no wheels for several of these).
2. **Camera**: a USB webcam works through OpenCV directly. The **Pi Camera Module** does not
   (Bookworm uses libcamera); it would need `picamera2` code in `services/camera.py`. Check the
   preview on the scan screen and that boxes line up with the barcodes. Set `CAMERA_INDEX` in
   `backend/.env` if the wrong camera opens.
3. **Barcode speed**: how fast boxes appear with 1 and with 5 packages (the Pi decodes slower
   than a PC; the screen asks about twice a second).
4. **OCR speed and accuracy**: time from "Read label instead" to suggestions (expect 2-5 s on a
   Pi 4) under the ward's lighting.
5. **Read aloud**: first-play delay for a long medicine (expect several seconds on a Pi 4; repeat
   plays are instant), and that sound comes out of the right speaker (set the default output in
   the desktop's volume menu). The Filipino/Cebuano voices (MMS-TTS) are slower: on the dev PC a
   medicine takes 3-5 s to prepare, plus 6-10 s the first time; expect 2-3x that on the Pi. If it
   is too slow, make the audio when Pharmacy saves a record instead. Also time a typed Ask
   question on the Pi 5 (the AI model loads once, then stays in memory for 30 minutes).
6. **Microphone from the service**: the backend runs as a systemd service but uses the desktop's
   sound server. Check that voice commands work **after a reboot without logging in by hand**,
   and pick the right default input in the volume menu. If it can't find the mic, check
   `journalctl -u tambot` for `microphone_unavailable`.
7. **Voice accuracy** with real nurses, ward noise and the chosen mic, especially drug names the
   model doesn't know (losartan, prednisolone, hydroxyzine...).
8. **Kiosk start**: Chromium opens full screen on boot with no pop-ups, the screen never
   blanks, a crash reopens it, swipes don't zoom or navigate back, and touch targets feel right
   at the screen's real size. Hide the mouse pointer if one shows (desktop settings).
9. **Memory and heat**: everything loaded at once (camera + Whisper + Piper + Ollama + Chromium) stays under
   the Pi's RAM (`free -h`) and doesn't throttle (`vcgencmd measure_temp`). A Pi 4 needs a heatsink/fan.
10. **Power loss**: pull the plug while idle and while an admin saves; on restart the kiosk
    comes back and the database is intact (`backend/tambot.db`). UPS battery status is still fake.
11. **Offline**: unplug the network and repeat a scan, OCR, read aloud and a voice command.

## Run

Do the setup above once. After that, every time you work on TamBot, open **two terminals**
in the repo folder: one for the backend, one for the frontend. Leave both running.

**Terminal 1: backend** (API on port 8000)

```powershell
# Windows (PowerShell)
cd backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

```bash
# Raspberry Pi / Linux / macOS
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

You should see `Uvicorn running on http://127.0.0.1:8000`. Check it at
http://localhost:8000/api/health (expect `{"status":"ok",...}`); API docs are at
http://localhost:8000/docs. `--reload` restarts the server when you save a Python file.
On Windows, reload stops the old server with Ctrl+C, so it only works when the backend runs in
a normal terminal window. Started from a background tool, it hangs at `Reloading...` and keeps
serving the old code; then stop it and start it again in a terminal.

**Sample records from the FDA list:** `python -m app.fda_samples` copies 10,000 of the FDA
products into Medicine records for testing (one per generic + strength + form; human medicines
only, currently registered ones first). They are **drafts**, so the kiosk hides them unless
`KIOSK_SHOW_SAMPLES=1` is in `backend/.env` (demos only; leave it off on a real kiosk). Then Search
shows them marked "Sample, not verified", without read aloud or Ask. Run it after `app.seed` and `app.fda_import`. `--count 500` sets another
number; `--remove` deletes the samples nobody has edited.

**Draft explanations for the samples:** `python -m app.label_texts` (after `app.fda_samples`) fills
in uses, precautions, side effects and storage for the samples that match an official US drug
label with the same active ingredients and route. The labels are in `backend/app/data/` (from
[openFDA](https://open.fda.gov), public domain), so this works offline. The dosage is filled in
only when the label's whole dosage text is safe to copy. The text is **not** pharmacy-checked and
may not fit the Philippine product: the records stay drafts, and the form shows a warning.

**Medicine names and the word list (`backend/app/glossary.py`):** TamBot never translates
medicine text live. Each language's text is written in the admin panel by a person, checked by
a native speaker and Pharmacy, and stored in the database. The glossary keeps that text
consistent:

- **Names are never translated.** `NEVER_TRANSLATE` lists common generic and brand names
  (Paracetamol, Biogesic, Amoxicillin...); each record's own names and look-alikes are added
  automatically. The admin form refuses a Filipino/Cebuano text that drops or respells a name
  its English text has (`name_changed`), and an Ask AI answer that respells a name
  ("Parasetamol") is never shown.
- **Medical word list.** `MEDICAL_TERMS` gives the agreed Filipino and Cebuano word for terms
  like *tablet*, *after meals* and *side effects* (drafts until a native speaker checks them).
  The admin form's FIL/CEB tabs show "Word list: after meals → pagkatapos kumain" under a field
  that doesn't use it yet. The kiosk shows the dosage form from it ("500 mg · Tableta"), and the
  Ask AI is told it.
- **Review sheet for native speakers:** `python -m app.translation_review --limit 5` writes
  `translation-review.csv` (opens in Excel): English, Filipino and Cebuano side by side for each
  section, what the checks found, and columns for the reviewer's verdict. Fixes go in through
  the admin panel.
- After changing `glossary.py`, run `python -m tests.check_glossary` (in `backend/`).

Why names aren't hidden behind placeholders before the AI: we tried swapping them for `[M1]`,
`[M2]` and putting them back afterwards, and the small model mixed the placeholders up (it
answered "contains Biogesic" for a line about Paracetamol). Checking the names in its answer
instead is safer.

**Ask checks:** after changing `backend/app/services/ask.py`, run `python -m tests.check_ask` (in `backend/`,
venv active). It checks that dose questions are refused, greetings and unrelated messages get the
right reply, Filipino/Cebuano questions are understood, and wrong AI answers are blocked; no AI needed.

**Sample data:** `python -m app.seed` adds 11 sample medicines (10 verified, 1 draft) once.
`python -m app.seed --reset` wipes the medicine tables and seeds again. The text is general
sample information for testing, **not** pharmacy-verified content.

**Draft with AI (admin form, optional):** the button fills the empty Explanation boxes in English,
Filipino and Cebuano, using Google Gemini. It needs internet only while drafting; the kiosk stays
offline. To set it up, create a key at https://aistudio.google.com/apikey, put it in `backend/.env`
as `GEMINI_API_KEY=...`, and restart the backend. Never commit the key.

- Paste the package leaflet first, or the AI writes from memory. Never paste patient information:
  on the free tier, Google may use what is sent to improve its products.
- Nothing is saved until the admin saves, and the record goes back to Draft. Pharmacy and native
  speakers must check the text before it is marked Verified.
- Google's [API terms](https://ai.google.dev/gemini-api/terms) don't allow use in clinical practice
  or to provide medical advice. Use it for the prototype only, and settle this before a real ward uses it.
- After changing `services/drafting.py`, run `python -m tests.check_drafting` (no key needed).

**FDA reference list:** `python -m app.fda_import` downloads the Philippine FDA list of
registered drug products (about 50,000, medical devices left out) and loads it into
`tambot.db`. The admin's **Add medicine** form can then search it and fill in the generic
name, brand, strength and form. It never reaches the kiosk by itself: Pharmacy still writes the
explanation, links the barcode and marks the record Verified. The file is pinned to one version
and checked, so everyone gets the same rows; running it again replaces the list. It's temporary
until the partner hospital gives us its own medicine list (`--file their-list.csv` loads a file
with the same column names). Source: the open
[searchmedsfda](https://github.com/niccoreyes/searchmedsfda) project, from public FDA data.

If PowerShell refuses to run `Activate.ps1`, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

**Terminal 2: frontend** (UI on port 5173)

```bash
cd frontend
npm run dev
```

Open http://localhost:5173. Vite reloads the page when you save a frontend file.

Stop either server with **Ctrl+C**.

Other frontend commands:

```bash
npm run build      # production build into frontend/dist/
npm run lint
```

To try the production setup on your PC (what the Pi runs): `npm run build`, start the backend,
and open http://localhost:8000/personnel; the backend then serves the built screens itself.

**No microphone?** Set `VOICE_FAKE_TEXT=losartan` (or `help`, `scan`, `go back`, ...) in
`backend/.env`: every voice command then "hears" that text. Nothing heard is saved.

**No camera?** Set `SCANNER_FAKE=1` in `backend/.env`: the scan screen then "finds" three fixed
sample codes (Losartan, predniSONE, one unregistered), and "Read label instead" reads a fake
"PREDNISONE 5 mg TABLET" label. The camera is only opened while the scan
screen is showing and is released 20 s after; frames are never saved.

Useful dev URLs:

- `/personnel`: the kiosk (starts on the sleep screen)
- `/admin/medicines`: admin records
- `/dev/components`: every component and variant (dev builds only)
- `?battery=6` or `?plugged=1`: simulate battery states on kiosk screens

## API (current)

| Route | Status |
|---|---|
| `GET /api/health` | live |
| `GET /` + any non-API path | the built screens from `frontend/dist/` (only after `npm run build`; production / Pi) |
| `GET /api/health/power` | fake (UPS HAT not chosen) |
| `GET /api/medicines?q=` | live: verified medicines, name search |
| `GET /api/medicines/{id}?lang=en|fil|ceb` | live: one medicine + explanation (falls back to English) |
| `GET /api/medicines/barcode/{code}` | live: 404 `not_found` if no verified medicine has that code |
| `GET /api/admin/medicines?q=&page=&size=` | live: one page of records (default 50), drafts included, verified first; `total` counts all matches |
| `POST /api/admin/medicines`, `GET/PUT/DELETE /api/admin/medicines/{id}` | live: create, read, update, delete (validated) |
| `POST /api/admin/medicines/{id}/codes`, `DELETE .../codes/{code}` | live: link/unlink a barcode (GTIN-13 check digit, no duplicates) |
| `GET /api/admin/fda-products?q=` | live: up to 10 FDA-registered products matching every word of `q` (generic, brand, strength or registration number); `loaded: false` until `python -m app.fda_import` has run |
| `POST /api/admin/draft` | live: AI draft of a medicine's explanation in three languages (Gemini, needs internet); saves nothing; 503 `ai_key_missing`, `ai_offline`, ... |
| `GET /api/users`, `GET /api/users/me` | list is live (DB); `me` is fake until auth |
| `GET /api/scans/current` | live: reads EAN-13 codes in the newest camera frame (OpenCV + pyzbar) and matches each to a verified medicine (`medicine: null` = not registered); 503 `camera_unavailable` / `barcode_reader_unavailable` |
| `GET /api/scans/preview` | live: camera preview as an MJPEG stream (`<img src>`) |
| `POST /api/ocr` | live: upload a label photo (multipart field `image`); returns the OCR text and up to 3 suggested medicines with a 0-1 `confidence`; 422 `invalid_image`/`too_large`, 503 `ocr_engine_unavailable` |
| `POST /api/ocr/camera` | live: same, reading the label held in front of the kiosk camera (used by the scan screen) |
| `POST /api/voice/listen` | live: records from the kiosk mic until the speaker stops (English, Whisper) and returns `{heard, intent: scan \| readAgain \| goBack \| help \| medicine \| unknown, medicine, soundsLike}`; 503 `voice_model_missing` / `microphone_unavailable`, 409 `busy` |
| `POST /api/voice/listen/cancel` | live: stop listening early |
| `POST /api/voice/dictate` | live: records a question from the kiosk mic and returns `{heard}` (Ask screen); same errors as `/listen` |
| `POST /api/medicines/{id}/ask` | live: `{question}` or `{section}`, `lang`. Streams NDJSON events: an exact record section, a refusal (dose / patient / diagnosis), a greeting reply, "didn't understand" (unclear or unrelated message), "not in record", a local-AI answer (Ollama) shown only if it matches the record, with its source lines, or, when the AI answer can't be shown, the record lines that mention the question's subject. Questions may be in English, Filipino or Cebuano; answers are in `lang` only when the record is translated into it, otherwise in English (`answerLang` says which). See `backend/app/services/ask.py` |
| `GET /api/voice/medicines/{id}?lang=` | live: the medicine's explanation as speech (`audio/wav`, cached): Piper for English, MMS-TTS for Filipino/Cebuano, only if the record is translated; otherwise English (`Content-Language` says which); 503 `voice_missing` |
| `POST /api/voice/speak` | live: any text as speech (`audio/wav`); used for Ask answers |

Still mocked in `frontend/src/services/api.js` (each says which phase replaces it): power status, and the signed-in admin. Admin routes have no sign-in yet.

### Database tables

`medicines` (one product), `medicine_texts` (its explanation per language), `medicine_codes`
(barcodes, unique across all medicines), `look_alike_pairs`, `users`, `fda_products` (the FDA
reference list, replaced whole by each import), `fda_samples` (which records are test samples), `label_texts` (which US label a sample's text came from). No patient data is stored.

**Why a local SQLite file and not an online database (Supabase, Neon):** the kiosk must keep
working in the ward when the Wi-Fi or internet is down, and the hospital's medicine data
shouldn't leave the hospital. Everyone still gets the same data: `python -m app.seed` and
`python -m app.fda_import` load identical rows on every PC and on the Pi. `DATABASE_URL` in
`backend/.env` can point SQLAlchemy at another SQLite file.

## Rules for contributors

- Colours and sizes come from `frontend/src/styles/tokens.css` only.
- UI text goes in `frontend/src/i18n/`: add every new string to `en.js`, `fil.js` and `ceb.js`
  (a string missing from fil/ceb is shown in English). Medical text in Filipino/Cebuano must be
  written by a native speaker and checked by Pharmacy, not machine-translated. Medicine names
  (generic and brand) are never translated; common medical terms use the word list in
  `backend/app/glossary.py`.
- No secrets in code: use `backend/.env` (see `.env.example`).
- Keep paths cross-platform (`pathlib`, no drive letters).
