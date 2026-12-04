"""Text-to-speech for "Read aloud" and Ask answers, fully offline.

The backend turns text into a WAV file and sends it to the kiosk browser, which plays it through
the Pi's speaker. That gives the UI real play / pause / progress without any extra audio library.

Voices, all in backend/models_data/ and named in backend/.env:
- English: Piper (PIPER_VOICE, an .onnx file + its .onnx.json). Fast and clear.
- Filipino and Cebuano: Meta MMS-TTS (MMS_VOICE_FIL = mms-tts-tgl, MMS_VOICE_CEB = mms-tts-ceb,
  each a downloaded model folder). Piper has no voice for these. MMS is heavier (it needs
  PyTorch) and its licence is non-commercial only (CC BY-NC 4.0): fine for the thesis, not for
  selling TamBot. A Piper voice set as PIPER_VOICE_FIL / PIPER_VOICE_CEB would be used instead.
A language whose voice is missing is read in English (English text, English voice).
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
DEFAULT_MMS = {"fil": "mms-tts-tgl", "ceb": "mms-tts-ceb"}
CACHE_CLIPS = 16  # recently spoken clips kept in memory (~1-2 MB each): repeat plays are instant

# Words spoken between sections of a medicine.
# TODO(i18n): the Filipino and Cebuano lines are drafts. Like all kiosk text they must be checked
# by native speakers (and Pharmacy) before real use; see "Rules for contributors" in the README.
SECTION_WORDS = {
    "en": {
        "confuse": "Warning. Do not confuse with {other}.",
        "howToTake": "How to take.",
        "uses": "Uses.",
        "precautions": "Precautions.",
        "sideEffects": "Side effects.",
        "storage": "Storage.",
    },
    "fil": {
        "confuse": "Babala. Huwag ipagkamali sa {other}.",
        "howToTake": "Paano inumin.",
        "uses": "Gamit.",
        "precautions": "Mga pag-iingat.",
        "sideEffects": "Mga side effect.",
        "storage": "Paano itago.",
    },
    "ceb": {
        "confuse": "Pasidaan. Ayaw ilibog sa {other}.",
        "howToTake": "Unsaon pag-inom.",
        "uses": "Gamit.",
        "precautions": "Mga pag-amping.",
        "sideEffects": "Mga side effect.",
        "storage": "Unsaon pagtipig.",
    },
}


class VoiceUnavailable(Exception):
    """No voice file / engine not usable. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def voice_for(language: str) -> tuple[str, Path] | None:
    """("piper" | "mms", path) for `language`, or None if it has no voice on this kiosk."""
    if language == "en":
        return "piper", MODELS_DIR / os.getenv("PIPER_VOICE", DEFAULT_VOICE)
    piper = os.getenv(f"PIPER_VOICE_{language.upper()}")
    if piper and (MODELS_DIR / piper).exists():
        return "piper", MODELS_DIR / piper
    mms = MODELS_DIR / os.getenv(f"MMS_VOICE_{language.upper()}", DEFAULT_MMS.get(language, ""))
    if language in DEFAULT_MMS and (mms / "config.json").exists() and _mms_installed():
        return "mms", mms
    return None


def speech_language(language: str) -> str:
    """The language actually spoken: the requested one if it has a voice, else English."""
    return language if voice_for(language) else "en"


def _mms_installed() -> bool:
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
    except ImportError:
        return False
    return True


# Abbreviations a voice would spell out letter by letter ("m g"), written the way they are said.
# Filipino and Cebuano speakers say units in English too ("limang milligrams"), so these apply to all.
SPOKEN_FORMS = [
    (re.compile(r"(\d)\s*mcg\b", re.I), r"\1 micrograms"),
    (re.compile(r"(\d)\s*mg\b", re.I), r"\1 milligrams"),
    (re.compile(r"(\d)\s*ml\b", re.I), r"\1 millilitres"),
    (re.compile(r"(\d)\s*g\b"), r"\1 grams"),
    (re.compile(r"\s*°\s*C\b"), " degrees Celsius"),
    (re.compile(r"\be\.g\.", re.I), "for example"),
]


def spoken(text: str) -> str:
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
            # A full stop after each line makes the voice pause between bullet points.
            parts.append(words[key] + " " + " ".join(line.rstrip(".") + "." for line in lines))
    return spoken(" ".join(parts))


# ---------- Numbers in words (MMS voices can't read digits) ----------
# MMS models were trained on text without digits, so "30" would be skipped silently. Numbers are
# written out in English words, the way they are usually said in Filipino and Cebuano speech
# about medicines ("thirty degrees", "limang milligrams" aside).
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _number_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return _ONES[n // 100] + " hundred" + ("" if rest == 0 else " " + _number_words(rest))
    if n < 1_000_000:
        rest = n % 1000
        return _number_words(n // 1000) + " thousand" + ("" if rest == 0 else " " + _number_words(rest))
    return " ".join(_ONES[int(d)] for d in str(n))  # very long numbers: digit by digit


def _numbers_in_words(text: str) -> str:
    text = re.sub(r"(\d+)\.(\d+)", lambda m: f"{_number_words(int(m[1]))} point {' '.join(_ONES[int(d)] for d in m[2])}", text)
    return re.sub(r"\d+", lambda m: _number_words(int(m[0])), text)


# ---------- Engines ----------

_voices: dict[Path, object] = {}
_clips: OrderedDict[tuple[Path, str], bytes] = OrderedDict()
# One synthesis at a time: on the Pi two at once would just make both slow.
_lock = threading.Lock()


def _load_piper(path: Path):
    if path not in _voices:
        if not path.exists() or not path.with_suffix(".onnx.json").exists():
            raise VoiceUnavailable("voice_missing")
        try:
            from piper import PiperVoice  # imported late so the backend runs without piper installed
        except ImportError as err:
            raise VoiceUnavailable("voice_missing") from err
        _voices[path] = PiperVoice.load(str(path))  # ~1 s, so voices stay loaded
    return _voices[path]


def _load_mms(path: Path):
    if path not in _voices:
        try:
            import torch
            from transformers import AutoTokenizer, VitsModel
        except ImportError as err:
            raise VoiceUnavailable("voice_missing") from err
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        # local_files_only: never reach for the internet, the model must already be downloaded.
        model = VitsModel.from_pretrained(str(path), local_files_only=True).eval()
        tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
        _voices[path] = (model, tokenizer)  # a few seconds to load, so voices stay loaded
    return _voices[path]


def _piper_wav(path: Path, text: str) -> bytes:
    voice = _load_piper(path)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        voice.synthesize_wav(text, wav)  # sets rate/channels from the voice config
    return buf.getvalue()


def _mms_wav(path: Path, text: str) -> bytes:
    import numpy as np
    import torch

    model, tokenizer = _load_mms(path)
    text = _numbers_in_words(text).lower()
    # One sentence at a time with a short pause between: long inputs make VITS rush and slur.
    sentences = [s.strip() for s in re.split(r"(?<=[.!?;])\s+", text) if s.strip()]
    rate = model.config.sampling_rate
    pause = np.zeros(int(rate * 0.35), dtype=np.float32)
    pieces = []
    for sentence in sentences:
        inputs = tokenizer(sentence, return_tensors="pt")
        if inputs["input_ids"].shape[-1] == 0:
            continue  # nothing this voice can pronounce (symbols only)
        with torch.no_grad():
            audio = model(**inputs).waveform[0].numpy()
        pieces += [audio, pause]
    samples = np.concatenate(pieces) if pieces else pause
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm.tobytes())
    return buf.getvalue()


def synthesize(text: str, language: str) -> bytes:
    """`text` spoken by the voice for `language` (or English), as WAV bytes."""
    engine, path = voice_for(speech_language(language))
    key = (path, text)
    with _lock:
        if key in _clips:
            _clips.move_to_end(key)
            return _clips[key]
        clip = _mms_wav(path, text) if engine == "mms" else _piper_wav(path, text)
        _clips[key] = clip
        if len(_clips) > CACHE_CLIPS:
            _clips.popitem(last=False)  # forget the oldest clip
        return clip
