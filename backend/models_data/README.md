# Model files (gitignored)

Offline speech models live here. They are large, so they are never committed.
The backend finds them by the names in `backend/.env` (`VOSK_MODEL`, `PIPER_VOICE`).

## Voice commands: Vosk (English only)

1. Download `vosk-model-small-en-us-0.15.zip` (~40 MB, runs on a Pi) from
   https://alphacephei.com/vosk/models
   - Filipino/Cebuano: no Vosk model exists, so voice commands are English only (agreed scope).
     The "big" English models are more accurate but need 2+ GB RAM: not for the Pi.
2. Unzip so the folder sits directly here (name it in `backend/.env`, `VOSK_MODEL=`):

```
backend/models_data/vosk-model-small-en-us-0.15/
    am/  conf/  graph/  ivector/ ...
```

## Voice output: Piper ("Read aloud")

1. Download a voice from https://huggingface.co/rhasspy/piper-voices. You need **both** files,
   e.g. from `en/en_US/lessac/medium/`:
   - `en_US-lessac-medium.onnx` (63 MB)
   - `en_US-lessac-medium.onnx.json`
2. Put them directly in this folder and name the `.onnx` in `backend/.env` (`PIPER_VOICE=`).

```
backend/models_data/en_US-lessac-medium.onnx
backend/models_data/en_US-lessac-medium.onnx.json
```

Which voice:

- **English (default): `en_US-lessac-medium`**. Clear, neutral, and "medium" quality runs at a
  usable speed on a Pi 4/5. Alternatives of the same size: `en_US-amy-medium` (female),
  `en_US-ryan-medium` (male), `en_GB-alba-medium` (British). Avoid `-high` voices on the Pi
  (about 2x slower); `-low` voices are faster but sound rougher.
- **Filipino and Cebuano: Piper has no voice** (checked against the official voice list,
  `voices.json`, Nov 2026). Until one exists, the kiosk reads those languages' medicines in
  **English** (English text, English voice). If a voice is trained or published later, put it
  here and set `PIPER_VOICE_FIL=` / `PIPER_VOICE_CEB=` in `backend/.env`; the section words
  ("Uses.", "Precautions.", ...) for that language go in `SECTION_WORDS` in
  `backend/app/services/tts.py`.

Check the licence of each voice/model before shipping it on the kiosk.

## OCR: Tesseract

Not stored here. The engine and its `eng.traineddata` come with the system install
(see the main README).
