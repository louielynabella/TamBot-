"""Text-to-speech for "Read aloud".

Planned stack: piper-tts + an .onnx voice (with its .onnx.json config) in models_data/.
"""

import os
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parents[2] / "models_data"
DEFAULT_VOICE = "en_US-lessac-medium.onnx"

# Rough speaking rate, used only by the fake to return a believable clip length.
WORDS_PER_SECOND = 2.5


def voice_path() -> Path:
    return MODELS_DIR / os.getenv("PIPER_VOICE", DEFAULT_VOICE)


def speak(text: str) -> dict:
    """Synthesise `text` and play it on the kiosk speaker.

    TODO(phase-voice-output):
      - piper.PiperVoice.load(str(voice_path()))
      - synthesise to a WAV buffer, play with sounddevice
      - return the real clip length so the UI progress bar matches
    """
    words = max(1, len(text.split()))
    return {"seconds": round(words / WORDS_PER_SECOND, 1), "fake": True}
