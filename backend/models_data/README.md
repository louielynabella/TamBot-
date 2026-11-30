# Model files (gitignored)

Offline speech models live here. They are large, so they are never committed.
The backend finds them by the names in `backend/.env` (`VOSK_MODEL`, `PIPER_VOICE`).

## Voice input: Vosk

1. Download from https://alphacephei.com/vosk/models
   - English: `vosk-model-small-en-us-0.15` (~40 MB, runs on a Pi)
   - Filipino/Cebuano: no official Vosk model at the time of writing. TODO: decide
     (custom model, or English-only voice input with typed search for other languages).
2. Unzip so the folder sits directly here:

```
backend/models_data/vosk-model-small-en-us-0.15/
    am/  conf/  graph/  ivector/ ...
```

## Voice output: Piper

1. Download a voice from https://huggingface.co/rhasspy/piper-voices
   (e.g. `en/en_US/lessac/medium/`). You need **both** files:
   - `en_US-lessac-medium.onnx`
   - `en_US-lessac-medium.onnx.json`
2. Put them directly in this folder.

Check the licence of each voice/model before shipping it on the kiosk.

## OCR: Tesseract

Not stored here. The engine and its `eng.traineddata` come with the system install
(see the main README).
