# TamBot: where we are and what to do next

For everyone on the team. Read this first, then [README.md](README.md) for setup and commands.

## Where we are (30 November 2026)

TamBot is an offline medicine-information kiosk for nurses, running on a Raspberry Pi with a
touchscreen. Every main feature now works **on a PC**. **None of it has been tested on a Pi
yet.**

| Feature | Status | What it does |
|---|---|---|
| Medicine database | ✅ works | SQLite, 3 languages of text per medicine, look-alike pairs, barcodes |
| Admin panel | ✅ works | Add / edit / delete medicines, link barcodes, mark verified. **No sign-in yet** |
| Kiosk screens | ✅ works | Sleep → home → scan / search / voice → medicine page, as in the mockups |
| Barcode scanning | ✅ works* | Camera preview on the scan screen, up to 5 boxes at once |
| Read label (OCR) | ✅ works* | "Read label instead" on the scan screen suggests up to 3 medicines |
| Read aloud | ✅ works | Speaks the medicine explanation (English voice) |
| Voice commands | ✅ works | English: "scan", "read again", "go back", "help", or a medicine name |
| Pi deployment | ✅ written, ❌ untested | `deploy/setup-pi.sh` sets up the Pi and starts the kiosk on boot |
| Battery status | ❌ fake | Waiting for the UPS HAT choice |
| Filipino / Cebuano | ⚠️ partly | Medicine text can be entered in all 3 languages; the screens' own words are English only; no voice exists for them |

\* On Windows these also need the system programs in step 2 below.

The work is split into one commit per phase (`git log --oneline`). Each commit message says
what changed.

## Get it running on your PC

1. Follow **"Setup: Windows (development)"** and **"Run"** in [README.md](README.md). You
   need Python 3.11 and Node.js LTS. Run `python -m app.seed` once for 11 sample medicines.
2. Install these Windows programs so the hardware features work:
   - **Visual C++ 2013 x64 runtime** (`vcredist_x64.exe`, from Microsoft) for barcode reading
   - **Tesseract OCR** (UB Mannheim installer, default folder) for label reading
3. Download the speech models into `backend/models_data/`. They're too big for git; see
   [backend/models_data/README.md](backend/models_data/README.md):
   - Whisper `whisper-base.en` (command in `backend/models_data/README.md`)
   - Vosk `vosk-model-small-en-us-0.15` (unzip the folder there)
   - Piper `en_US-lessac-medium.onnx` + `en_US-lessac-medium.onnx.json`
4. No camera or microphone? In `backend/.env` set `SCANNER_FAKE=1` (fake barcodes and label)
   or `VOICE_FAKE_TEXT=losartan` (every voice command "hears" that).

Then open http://localhost:5173/personnel (kiosk) and http://localhost:5173/admin/medicines (admin).

## What to do next

Pick a task, tell the group you've taken it, and keep each change small. In order of priority:

### 1. Before any demo with real users (must do)

- [ ] **Test on the real Pi.** Follow "Deploy on the Raspberry Pi" in the README, then work
      through its list **"Must be tested on the real Pi"** (11 checks). Write down the
      results (times, what failed). They're also thesis data.
- [ ] **Enter real medicine data with Pharmacy.** The 11 sample medicines are **not**
      pharmacy-verified. Delete them (`python -m app.seed --reset` only re-adds samples, so
      use the admin panel instead) and enter the ward's real medicines, barcodes and look-alike
      pairs. Only "Verified" medicines show on the kiosk.
- [ ] **Admin sign-in.** Anyone who can open the admin panel can change medicine
      information. Until sign-in exists, the Pi only allows the admin panel on the Pi itself
      (don't use `--allow-lan` on a hospital network). Needs: a sign-in screen (no mockup yet),
      password hashing, and protecting the `/api/admin/...` routes.

### 2. Decisions we still have to make (team + adviser)

- [ ] **Which Pi** (4 or 5, RAM) and **which camera**. A USB webcam works now; the Pi Camera
      Module would need extra code in `backend/app/services/camera.py`.
- [ ] **UPS HAT model**, so the battery indicator can show real values (`backend/app/services/power.py`).
- [ ] **Filipino and Cebuano**:
  - Screen words: `frontend/src/i18n/fil.js` and `ceb.js` exist as drafts. Native speakers
    should read every line (on the kiosk, in both languages) and fix the wording, then check
    the safety messages (refusals, look-alike warning) with Pharmacy. Also check the
    Tagalog/Bisaya question words (`LOCAL_WORDS` in `backend/app/services/ask.py`).
  - Medicine text: Pharmacy enters it in the admin panel's FIL / CEB tabs.
  - Read aloud: Filipino and Cebuano use Meta's MMS-TTS voices (offline, non-commercial licence).
    A medicine is read in those languages only once Pharmacy has entered its text in them;
    until then it is read in English. Native speakers should check the draft section words
    (`SECTION_WORDS` in `backend/app/services/tts.py`).
  - Voice commands: English only, because no offline model exists for Filipino or Cebuano.
- [ ] **Export button** in the admin panel: what should it export (CSV? PDF?) and for whom?

### 3. Design work (whoever does the UI)

- [ ] **Mascot art**: export each pose as PNG or SVG into `frontend/src/assets/mascot/`, named
      after the pose (e.g. `askMe.png`, `sleeping.png`; pose names are in `design/09-mascot.png`).
      Until then, a placeholder with the pose name shows.
- [ ] **Mockups still missing**: admin sign-in, look-alike pairs page, kiosk status page,
      activity log (these pages exist only as empty shells). These screens were built without
      a mockup, from existing components: the admin add/edit page, the "read label"
      suggestions, the voice help and "didn't understand" messages, and the top-bar **Voice**
      button. Please review them against the design system
      (`frontend/src/components/COMPONENT-MAP.md` lists them).

### 4. Thesis evaluation (measure, don't guess)

- [ ] **Voice accuracy**: the small English model doesn't know many drug names (losartan,
      prednisolone, hydroxyzine...); TamBot matches them by how they sound, but it will miss
      some. Test with nurses and ward noise: % of names recognised, % of commands understood.
      If too low, the next step is a list of extra "sounds like" spellings per medicine.
- [ ] **OCR accuracy and speed** on real boxes under ward lighting.
- [ ] **Barcode speed** with 1 and with 5 packages on the Pi.
- [ ] **Usability with nurses** (touch target size, read-aloud usefulness, look-alike warnings).

## How the code is organised

| If you work on… | Look in |
|---|---|
| Kiosk screens | `frontend/src/pages/personnel/` (+ `layouts/PersonnelLayout.jsx` for top bar, voice, idle timer) |
| Admin screens | `frontend/src/pages/admin/` |
| Buttons, cards, modals | `frontend/src/components/` (see `COMPONENT-MAP.md`) |
| All screen text | `frontend/src/i18n/en.js` |
| All colours and sizes | `frontend/src/styles/tokens.css` |
| Calls to the backend | `frontend/src/services/api.js` |
| API routes | `backend/app/routers/` (list in README "API") |
| Database tables | `backend/app/models.py` |
| Camera, barcodes, OCR, voice | `backend/app/services/` (`camera`, `scanner`, `ocr`, `stt`, `tts`, `voice_commands`, `name_match`) |
| Pi setup | `deploy/setup-pi.sh`, `deploy/kiosk.sh` |

## Team rules (so the code stays consistent)

1. **Fully offline.** No cloud services, ever. Store **no patient data** (no names, no
   prescriptions, no scan history linked to a person). Camera frames and audio are never saved.
2. **Don't redesign.** Use the existing components and the tokens in `tokens.css`. Never
   type a colour or size directly. All screen text goes in `i18n/en.js`, `fil.js` and `ceb.js`.
3. **New package? Ask the group first**, then add it, pinned, to `backend/requirements.txt` or
   `frontend/package.json`. Remember it must also work on the Pi (ARM, 64-bit).
4. **Python 3.11** for the backend venv (same as the Pi).
5. **Small changes, short comments** explaining anything non-obvious (it's a thesis: examiners
   read the code).
6. Run `npm run lint` and `npm run build` in `frontend/` before you commit. Never commit
   `backend/.env`, `backend/tambot.db`, model files or `frontend/dist/`; `.gitignore` already
   excludes them.
7. `design/` is the reference for the UI: read-only.
