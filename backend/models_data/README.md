# Model files (gitignored)

Offline speech models live here. They are large, so they are never committed.
The backend finds them by the names in `backend/.env` (`WHISPER_MODEL`, `VOSK_MODEL`, `PIPER_VOICE`).

## Voice commands and spoken questions: Whisper (English only)

The main recogniser (`base.en`, ~145 MB). It is told the ward's medicine names, so it can write
names like "losartan" that Vosk's small model doesn't know. From `backend/`, venv active:

```
python -c "from huggingface_hub import snapshot_download as d; d('Systran/faster-whisper-base.en', local_dir='models_data/whisper-base.en', allow_patterns=['*.json', '*.txt', 'model.bin'])"
```

If it is too slow on the Pi, download `Systran/faster-whisper-tiny.en` into
`models_data/whisper-tiny.en` the same way and set `WHISPER_MODEL=whisper-tiny.en` in `.env`.

## Voice commands, fallback: Vosk (English only)

Used only when the Whisper folder above is missing.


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
  `voices.json`, Nov 2026), so these use Meta's MMS-TTS instead (next section).

## Voice output: MMS-TTS (Filipino and Cebuano)

Meta's MMS-TTS has offline voices for Tagalog (`facebook/mms-tts-tgl`) and Cebuano
(`facebook/mms-tts-ceb`). They need PyTorch and Transformers (in `requirements.txt`).

1. Download each model folder (~145 MB each) once, with the backend venv active:

```
python -c "from huggingface_hub import snapshot_download as d; [d(f'facebook/{m}', local_dir=f'models_data/{m}', allow_patterns=['*.json', '*.safetensors']) for m in ('mms-tts-tgl', 'mms-tts-ceb')]"
```

```
backend/models_data/mms-tts-tgl/   config.json  model.safetensors  vocab.json ...
backend/models_data/mms-tts-ceb/
```

2. The folder names are the defaults (`MMS_VOICE_FIL=mms-tts-tgl`, `MMS_VOICE_CEB=mms-tts-ceb`
   in `backend/.env`); nothing to set unless you rename them.

- **Licence: CC BY-NC 4.0 (non-commercial only).** Fine for the thesis; selling TamBot or using
  it commercially would need a different voice.
- **When they are used:** a medicine is read in Filipino or Cebuano only if Pharmacy has entered
  its text in that language (every section). Otherwise it is read in English by Piper, so the
  voice never reads English text with a Tagalog accent, or a mix of both.
- The words spoken between sections ("Paano inumin.", "Unsaon pag-inom." ...) are drafts in
  `SECTION_WORDS` in `backend/app/services/tts.py`: have native speakers check them.
- Numbers are said in English words ("thirty"), the way they are usually said in Filipino and
  Cebuano speech about medicines; MMS voices can't read digits.

Check the licence of each voice/model before shipping it on the kiosk.

## OCR: Tesseract

Not stored here. The engine and its `eng.traineddata` come with the system install
(see the main README).
