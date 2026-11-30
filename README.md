# TamBot

TamBot is a medicine-check kiosk for hospital ward staff. A nurse puts up to five medicine
packages under the camera. TamBot reads the barcodes, shows each medicine's pharmacy-verified
record and warns about look-alike/sound-alike (LASA) medicines before anything is given.
It can read records aloud and take questions by voice, in English, Filipino and Cebuano.

Pharmacy admins use a separate desktop/tablet screen to manage medicine records, look-alike
pairs, linked barcodes and kiosk status.

It runs on a Raspberry Pi with a touchscreen, camera, mic and speaker, and is built to work
**offline**: fonts, speech models and the database all live on the device.

> Status: scaffold. The UI runs on mock data (`frontend/src/services/api.js`); hardware
> features (scanning, OCR, voice) are stubs that return fake data until their packages are installed.

## Folder structure

```
TamBot/
├── backend/                 FastAPI + SQLite
│   ├── app/
│   │   ├── main.py          app setup, CORS, router registration
│   │   ├── database.py      engine, session, Base
│   │   ├── models.py        SQLAlchemy tables
│   │   ├── routers/         one file per feature: health, users, scans, ocr, voice
│   │   └── services/        hardware code: camera, scanner, ocr, tts, stt (real); power (stub)
│   ├── models_data/         downloaded Vosk/Piper models (gitignored; see its README)
│   ├── requirements.txt
│   └── .env.example         copy to .env
├── frontend/                React (Vite)
│   └── src/
│       ├── styles/          tokens.css (all colours/sizes), typography, global
│       ├── components/      atoms / molecules / organisms (see COMPONENT-MAP.md)
│       ├── layouts/         kiosk (personnel) and admin shells
│       ├── pages/           personnel/, admin/, login, dev/ (component gallery)
│       ├── services/        api.js (mock + live calls), mockData.js
│       ├── i18n/            UI text (en; fil/ceb pending translation)
│       └── assets/mascot/   mascot pose images (drop exports here)
└── design/                  mockups and component sheets (reference only)
```

## Install order

Install in this order. Steps 5–8 are not needed to run the UI; do them when you start that feature.

| # | What | Windows (dev) | Raspberry Pi OS Bookworm |
|---|---|---|---|
| 1 | Python 3.11, VS Code, Git | `winget install Python.Python.3.11 Microsoft.VisualStudioCode Git.Git` | Python 3.11 ships with Bookworm; `sudo apt install git python3-venv` |
| 2 | Node.js LTS | `winget install OpenJS.NodeJS.LTS` | NodeSource LTS repo, or build the frontend on your PC and copy `dist/` |
| 3 | React + react-router-dom | `cd frontend && npm install` (already in package.json) | same |
| 4 | FastAPI stack | `pip install -r backend/requirements.txt` (in the venv) | same |
| 5 | Scanning | installed by step 4. pyzbar also needs the **Visual C++ 2013 x64 runtime** (`vcredist_x64.exe` from Microsoft) | `sudo apt install libzbar0` |
| 6 | Label reading (OCR) | packages installed by step 4; install the **Tesseract** program (UB Mannheim installer, default folder) | `sudo apt install tesseract-ocr` |
| 7 | Voice commands (Vosk) | installed by step 4; download the Vosk model into `backend/models_data/` | `sudo apt install libportaudio2`, then same |
| 8 | Read aloud (Piper) | installed by step 4; download the voice into `backend/models_data/` | same |

Model downloads: see [backend/models_data/README.md](backend/models_data/README.md).
After uncommenting a block in `requirements.txt`, re-run `pip install -r requirements.txt`.

## Setup: Windows (development)

```powershell
# Backend
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m app.seed        # sample medicines (creates backend/tambot.db)

# Frontend (new terminal)
cd frontend
npm install
copy .env.example .env
```

## Setup: Raspberry Pi

Target: Raspberry Pi OS Bookworm (64-bit), Python 3.11.

```bash
sudo apt update && sudo apt install -y git python3-venv
git clone <repo-url> tambot && cd tambot

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.seed
```

For the frontend, either install Node LTS on the Pi and follow the frontend steps below, or
run `npm run build` on your PC and copy `frontend/dist/` to the Pi.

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
On Windows the reload sometimes stops at `Reloading...` and keeps serving the old code;
if a change doesn't show up, press Ctrl+C and start it again.

**Sample data:** `python -m app.seed` adds 11 sample medicines (10 verified, 1 draft) once.
`python -m app.seed --reset` wipes the medicine tables and seeds again. The text is general
sample information for testing, **not** pharmacy-verified content.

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
| `GET /api/health/power` | fake (UPS HAT not chosen) |
| `GET /api/medicines?q=` | live: verified medicines, name search |
| `GET /api/medicines/{id}?lang=en|fil|ceb` | live: one medicine + explanation (falls back to English) |
| `GET /api/medicines/barcode/{code}` | live: 404 `not_found` if no verified medicine has that code |
| `GET /api/admin/medicines` | live: all records, drafts included |
| `POST /api/admin/medicines`, `GET/PUT/DELETE /api/admin/medicines/{id}` | live: create, read, update, delete (validated) |
| `POST /api/admin/medicines/{id}/codes`, `DELETE .../codes/{code}` | live: link/unlink a barcode (GTIN-13 check digit, no duplicates) |
| `GET /api/users`, `GET /api/users/me` | list is live (DB); `me` is fake until auth |
| `GET /api/scans/current` | live: reads EAN-13 codes in the newest camera frame (OpenCV + pyzbar) and matches each to a verified medicine (`medicine: null` = not registered); 503 `camera_unavailable` / `barcode_reader_unavailable` |
| `GET /api/scans/preview` | live: camera preview as an MJPEG stream (`<img src>`) |
| `POST /api/ocr` | live: upload a label photo (multipart field `image`); returns the OCR text and up to 3 suggested medicines with a 0-1 `confidence`; 422 `invalid_image`/`too_large`, 503 `ocr_engine_unavailable` |
| `POST /api/ocr/camera` | live: same, reading the label held in front of the kiosk camera (used by the scan screen) |
| `POST /api/voice/listen` | live: records from the kiosk mic until the speaker stops (English, Vosk) and returns `{heard, intent: scan \| readAgain \| goBack \| help \| medicine \| unknown, medicine, soundsLike}`; 503 `voice_model_missing` / `microphone_unavailable`, 409 `busy` |
| `POST /api/voice/listen/cancel` | live: stop listening early |
| `GET /api/voice/medicines/{id}?lang=` | live: the medicine's explanation as speech (`audio/wav`, Piper, cached); languages without a voice are read in English (`Content-Language` says which); 503 `voice_missing` |
| `POST /api/voice/speak` | live: any text as speech (`audio/wav`), for trying voices |

Still mocked in `frontend/src/services/api.js` (each says which phase replaces it): power status, and the signed-in admin. Admin routes have no sign-in yet.

### Database tables

`medicines` (one product), `medicine_texts` (its explanation per language), `medicine_codes`
(barcodes, unique across all medicines), `look_alike_pairs`, `users`. No patient data is stored.

## Rules for contributors

- Colours and sizes come from `frontend/src/styles/tokens.css` only.
- UI text goes in `frontend/src/i18n/`; medical text in Filipino/Cebuano must be written by a
  native speaker and checked by Pharmacy, not machine-translated.
- No secrets in code: use `backend/.env` (see `.env.example`).
- Keep paths cross-platform (`pathlib`, no drive letters).
