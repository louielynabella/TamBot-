"""Speech-to-text for "Ask by voice".

Planned stack: vosk (offline recogniser) + sounddevice (mic input).
Offline on purpose: the kiosk must work without internet, and patient questions stay on the device.
"""

import os
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parents[2] / "models_data"
# Small model keeps memory low enough for the Pi.
DEFAULT_MODEL = "vosk-model-small-en-us-0.15"


def model_path() -> Path:
    return MODELS_DIR / os.getenv("VOSK_MODEL", DEFAULT_MODEL)


def listen(seconds: float = 5.0) -> dict:
    """Record from the mic and return the transcript.

    TODO(phase-voice-input):
      - vosk.Model(str(model_path())); KaldiRecognizer(model, 16000)
      - sounddevice.RawInputStream(samplerate=16000, channels=1, dtype="int16")
      - stop on silence or after `seconds`; return recogniser.FinalResult()["text"]
    """
    return {"heard": "What is hydroxyzine used for?", "fake": True}
