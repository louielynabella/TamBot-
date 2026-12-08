# TamBot: where we are and what to do next

For everyone on the team. Read this first, then [README.md](README.md) for setup and commands.

## Where we are (6 December 2026)

TamBot is an offline medicine-information kiosk for nurses, running on a Raspberry Pi with a
touchscreen. Every main feature works **on a PC**, and TamBot is now **installed and running on
our Raspberry Pi 5 (8 GB)**. On the Pi, search, medicine pages, admin and Ask (including the AI)
are tested. Camera, microphone, speaker and touchscreen are not, because we don't have them yet.

| Feature | Status | What it does |
|---|---|---|
| Medicine database | ✅ works | SQLite, 3 languages of text per medicine, look-alike pairs, barcodes |
| Admin panel | ✅ works | Add / edit / delete medicines, link barcodes, mark verified. **No sign-in yet** |
| Kiosk screens | ✅ works | Sleep → home → scan / search / voice → medicine page, as in the mockups |
| Barcode scanning | ✅ works* | Camera preview on the scan screen, up to 5 boxes at once |
| Read label (OCR) | ✅ works* | "Read label instead" on the scan screen suggests up to 3 medicines |
| Read aloud | ✅ works | Speaks the medicine explanation (English voice) |
| Voice commands | ✅ works | English: "scan", "read again", "go back", "help", or a medicine name |
| Pi deployment | ✅ works | `deploy/setup-pi.sh` ran on our Pi 5. Ask's AI answers on the Pi, no overheating. See "Our Raspberry Pi" below |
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

## Our Raspberry Pi

| | |
|---|---|
| Board | Raspberry Pi 5 Model B, 8 GB RAM (enough for the AI: about 2.7 GB used with everything running) |
| OS | Raspberry Pi OS **Bookworm** 64-bit ("Legacy" in Raspberry Pi Imager: the newer Trixie has Python 3.13, we need 3.11) |
| Name / user | hostname `tambot`, user `tambot_eusella` (ask the group for the password; never put it in git) |
| Address | `192.168.1.12` on the home Wi-Fi. On another network, find it in the router's device list |
| Attached | Nothing yet: no screen, webcam, microphone or speaker |

**Use the kiosk without a screen** (your laptop becomes the screen):

1. Power on the Pi and wait about 1 minute.
2. On your laptop: `ssh -L 8000:localhost:8000 tambot_eusella@192.168.1.12` and keep that window open.
3. Open http://localhost:8000/personnel (kiosk) or http://localhost:8000/admin (admin) in your
   laptop's browser. Stop any `uvicorn` on your laptop first: the tunnel needs port 8000.

Read aloud plays on the **Pi's** speaker, and scan / voice use the **Pi's** camera and
microphone, so those wait for the hardware. Plug each part into the Pi, then `sudo reboot`.

**Update the Pi after a `git pull`:** the Pi has no Node.js 20, so the screens are built on a PC.

1. On your PC: `git pull`, then in `frontend/`: `npm run build`, then
   `scp -r dist tambot_eusella@192.168.1.12:/home/tambot_eusella/tambot/frontend/`
2. On the Pi: `cd ~/tambot && git pull && ./deploy/setup-pi.sh` (it skips what is already done).

**Turn it off safely:** `sudo poweroff`, and wait for the green light to stop before unplugging
(pulling the power can corrupt the SD card).

**Things that went wrong during setup, so you don't repeat them:**

- `pip` on the Pi downloads the huge NVIDIA (CUDA) build of PyTorch, several GB that a Pi can't
  use. Create the venv and install the CPU build **before** running `setup-pi.sh`:
  `python3 -m venv backend/.venv` then
  `backend/.venv/bin/pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu`.
- `setup-pi.sh` stops at step 7/9 if `frontend/dist` wasn't copied over (see the update steps).
  Run `scp` from your **PC's** terminal (`PS C:\...`), not inside the SSH window.
- Raspberry Pi Imager hides a laptop's built-in SD reader until you untick "Exclude system
  drives". Pick the card by its size, never the laptop's own SSD.

## What to do next

Pick a task, tell the group you've taken it, and keep each change small. In order of priority:

### 1. Before any demo with real users (must do)

- [x] **Install on the real Pi.** Done on the Pi 5 (see "Our Raspberry Pi" above).
- [ ] **Test the hardware on the Pi** once we have the webcam, microphone, speaker and
      touchscreen: work through the README's list **"Must be tested on the real Pi"**. Write
      down the results (times, what failed). They're also thesis data.
- [x] **Shared medicine data for the team (local, not Supabase).** Instead of an online
      database, everyone runs the same two commands in `backend/`: `python -m app.seed`
      (sample medicines) and `python -m app.fda_import` (the Philippine FDA list of about 50,000
      registered products). Same rows on every PC and the Pi, no password to share, and the kiosk
      stays offline. Why not Supabase: the kiosk must work without internet, and the hospital's
      data shouldn't leave the hospital. See "Database tables" in the README.
- [ ] **Swap the FDA list for the hospital's list** once the partner hospital shares it. Ask
      for a CSV with the same columns (Registration Number, Generic Name, Brand Name, Dosage
      Strength, Dosage Form...) and load it with `python -m app.fda_import --file their-list.csv`.
      If their columns differ, only `read_products()` in `backend/app/fda_import.py` changes.
- [ ] **Enter real medicine data with Pharmacy.** The admin's **Add medicine** form now has
      "Find in the FDA list", which fills in generic name, brand, strength and form. The 11
      sample medicines are **not** pharmacy-verified. Delete them (`python -m app.seed --reset` only re-adds samples, so
      use the admin panel instead) and enter the ward's real medicines, barcodes and look-alike
      pairs. Only "Verified" medicines show on the kiosk.
- [ ] **Admin sign-in.** Anyone who can open the admin panel can change medicine
      information. Until sign-in exists, the Pi only allows the admin panel on the Pi itself
      (don't use `--allow-lan` on a hospital network). Needs: a sign-in screen (no mockup yet),
      password hashing, and protecting the `/api/admin/...` routes.

### 2. Decisions we still have to make (team + adviser)

- [x] **Which Pi**: Raspberry Pi 5, 8 GB.
- [ ] **Which camera**. A USB webcam works now; the Pi Camera Module would need extra code in
      `backend/app/services/camera.py`.
- [ ] **Buy the rest of the hardware**: touchscreen (HDMI), USB microphone, speaker.
- [ ] **UPS HAT model**, so the battery indicator can show real values (`backend/app/services/power.py`).
- [ ] **Filipino and Cebuano**:
  - Screen words: `frontend/src/i18n/fil.js` and `ceb.js` exist as drafts. Native speakers
    should read every line (on the kiosk, in both languages) and fix the wording, then check
    the safety messages (refusals, look-alike warning) with Pharmacy. Also check the
    Tagalog/Bisaya question words (`LOCAL_WORDS` in `backend/app/services/ask.py`).
  - Medicine text: Pharmacy enters it in the admin panel's FIL / CEB tabs. Names stay exactly
    as in English (the form refuses a changed name), and each field suggests the word-list
    term for its medical words.
  - **Word list and names** (`backend/app/glossary.py`): a native speaker should check every
    Filipino and Cebuano word in `MEDICAL_TERMS`, and Pharmacy should add the ward's own
    medicines to `NEVER_TRANSLATE`.
  - **Native-speaker check of 5 medicines:** once their FIL / CEB text is entered, run
    `python -m app.translation_review --limit 5` in `backend/`, give the reviewer the CSV,
    then make their corrections in the admin panel.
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
