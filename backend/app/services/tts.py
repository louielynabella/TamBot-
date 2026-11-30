"""Text-to-speech for "Read aloud", fully offline with Piper.

The backend turns text into a WAV file and sends it to the kiosk browser, which plays it through
the Pi's speaker. That gives the UI real play / pause / progress without any extra audio library.

Voices: one Piper .onnx file (+ its .onnx.json) per language in backend/models_data/, named in
backend/.env (PIPER_VOICE for English, PIPER_VOICE_FIL / PIPER_VOICE_CEB if a voice is ever
added). A language without a voice falls back to English text read by the English voice.
"""

import io
import os
import re
import threading
import wave
from collections import OrderedDict
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parents[2] / "models_data"
DEFAULT_VOICE = "en_US-lessac-medium.onnx"
CACHE_CLIPS = 16  # recently spoken clips kept in memory (~1-2 MB each): repeat plays are instant

# Words spoken between sections. Only English for now: Piper has no Filipino or Cebuano voice.
SECTION_WORDS = {
    "en": {
        "confuse": "Warning. Do not confuse with {other}.",
        "howToTake": "How to take.",
        "uses": "Uses.",
        "precautions": "Precautions.",
        "sideEffects": "Side effects.",
        "storage": "Storage.",
    },
}


class VoiceUnavailable(Exception):
    """No voice file / piper not usable. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def voice_file(language: str) -> Path | None:
    """The voice for `language`, or None if that language has no voice configured."""
    name = os.getenv("PIPER_VOICE", DEFAULT_VOICE) if language == "en" else os.getenv(f"PIPER_VOICE_{language.upper()}")
    return MODELS_DIR / name if name else None


def speech_language(language: str) -> str:
    """The language actually spoken: the requested one if it has a voice, else English."""
    return language if voice_file(language) else "en"


# Abbreviations a voice would spell out letter by letter ("m g"), written the way they are said.
SPOKEN_FORMS = [
    (re.compile(r"(\d)\s*mcg\b", re.I), r"\1 micrograms"),
    (re.compile(r"(\d)\s*mg\b", re.I), r"\1 milligrams"),
    (re.compile(r"(\d)\s*ml\b", re.I), r"\1 millilitres"),
    (re.compile(r"(\d)\s*g\b"), r"\1 grams"),
    (re.compile(r"\s*°\s*C\b"), " degrees Celsius"),
    (re.compile(r"\be\.g\.", re.I), "for example"),
]


def _spoken(text: str) -> str:
    for pattern, said in SPOKEN_FORMS:
        text = pattern.sub(said, text)
    return text


def medicine_script(d: dict, language: str) -> str:
    """What "Read aloud" says for one medicine (catalog.detail output): name first, then the
    look-alike warning, then each section, in the order a nurse needs them."""
    words = SECTION_WORDS.get(language, SECTION_WORDS["en"])
    # Names are lowercased: tall-man lettering ("predniSONE") helps eyes but confuses the voice.
    parts = [f"{d['name'].lower()}, {d['strength']}, {d['form']}."]
    for other in d["lookAlikes"]:
        parts.append(words["confuse"].format(other=f"{other['name'].lower()} {other['strength']}"))
    for key in ("howToTake", "uses", "precautions", "sideEffects", "storage"):
        lines = d["info"][key]
        if lines:
            # A full stop after each line makes Piper pause between bullet points.
            parts.append(words[key] + " " + " ".join(line.rstrip(".") + "." for line in lines))
    return _spoken(" ".join(parts))


_voices: dict[Path, object] = {}
_clips: OrderedDict[tuple[Path, str], bytes] = OrderedDict()
# One synthesis at a time: on the Pi two at once would just make both slow.
_lock = threading.Lock()


def _load(path: Path):
    if path not in _voices:
        if not path.exists() or not path.with_suffix(".onnx.json").exists():
            raise VoiceUnavailable("voice_missing")
        try:
            from piper import PiperVoice  # imported late so the backend runs without piper installed
        except ImportError as err:
            raise VoiceUnavailable("voice_missing") from err
        _voices[path] = PiperVoice.load(str(path))  # ~1 s, so voices stay loaded
    return _voices[path]


def synthesize(text: str, language: str) -> bytes:
    """`text` spoken by the voice for `language` (or English), as WAV bytes."""
    path = voice_file(speech_language(language))
    key = (path, text)
    with _lock:
        if key in _clips:
            _clips.move_to_end(key)
            return _clips[key]
        voice = _load(path)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            voice.synthesize_wav(text, wav)  # sets rate/channels from the voice config
        clip = buf.getvalue()
        _clips[key] = clip
        if len(_clips) > CACHE_CLIPS:
            _clips.popitem(last=False)  # forget the oldest clip
        return clip
