"""Speech-to-text for voice commands, fully offline with Vosk (English only).

The backend owns the microphone, like the camera: sounddevice records, Vosk turns speech into
text as it arrives, and recording stops at the end of the sentence. The same audio goes to two
recognisers: one writes down anything (for medicine names), the other may only choose between
the command phrases, which makes short commands like "scan" far more reliable. Audio is never saved,
and nothing heard is stored or linked to a person.

Set VOICE_FAKE_TEXT in backend/.env (e.g. "losartan") to develop without a microphone:
listen() then returns that text instead of recording.
"""

import json
import os
import queue
import threading
import time
import wave
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parents[2] / "models_data"
DEFAULT_MODEL = "vosk-model-small-en-us-0.15"  # ~40 MB, light enough for the Pi
MAX_SECONDS = 8.0  # longest a nurse can talk
SILENCE_SECONDS = 4.0  # give up if nobody starts talking within this time
BLOCK_SECONDS = 0.1  # audio arrives in 100 ms blocks


class VoiceUnavailable(Exception):
    """Model or microphone missing, or already listening. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_model = None
_busy = threading.Lock()  # one microphone, so one listen at a time
_cancel = threading.Event()


def model_path() -> Path:
    return MODELS_DIR / os.getenv("VOSK_MODEL", DEFAULT_MODEL)


def _recognizer(sample_rate: int, phrases: list[str] | None = None):
    """A fresh Vosk recogniser, limited to `phrases` if given. The model (~1 s to load) is
    loaded once and kept."""
    global _model
    try:
        import vosk
    except ImportError as err:
        raise VoiceUnavailable("voice_model_missing") from err
    if _model is None:
        if not (model_path() / "am").is_dir():
            raise VoiceUnavailable("voice_model_missing")
        vosk.SetLogLevel(-1)  # Vosk is chatty on stderr
        _model = vosk.Model(str(model_path()))
    # Any sample rate works: Vosk resamples to what the model was trained on (16 kHz).
    if phrases:
        # "[unk]" lets this recogniser say "none of these" instead of forcing a command.
        return vosk.KaldiRecognizer(_model, sample_rate, json.dumps([*phrases, "[unk]"]))
    return vosk.KaldiRecognizer(_model, sample_rate)


def _command(rec) -> str:
    """The command phrase the limited recogniser chose, or "" for none."""
    text = json.loads(rec.FinalResult())["text"]
    return "" if "[unk]" in text else text


def cancel() -> None:
    """Stop a listen() in progress (the kiosk's Cancel button)."""
    _cancel.set()


def listen(phrases: list[str]) -> dict:
    """Record until the speaker finishes (or MAX_SECONDS).

    Returns {"text": everything heard, "command": one of `phrases` or ""}, lowercased;
    both "" if nobody spoke or the listen was cancelled."""
    fake = os.getenv("VOICE_FAKE_TEXT")
    if fake:
        time.sleep(1.5)  # so the "Listening" screen is visible during development
        return {"text": fake.lower(), "command": fake.lower() if fake.lower() in phrases else ""}

    if not _busy.acquire(blocking=False):
        raise VoiceUnavailable("busy")
    try:
        _cancel.clear()
        return _record(phrases)
    finally:
        _busy.release()


def _record(phrases: list[str]) -> dict:
    try:
        import sounddevice as sd

        rate = int(sd.query_devices(kind="input")["default_samplerate"])
    except Exception as err:  # no PortAudio, no input device...
        raise VoiceUnavailable("microphone_unavailable") from err

    rec = _recognizer(rate)
    rec_cmd = _recognizer(rate, phrases)
    blocks: queue.Queue[bytes] = queue.Queue()

    def on_audio(data, frames, time_info, status):  # runs on sounddevice's own thread
        blocks.put(bytes(data))

    started = time.monotonic()
    heard_something = False
    try:
        with sd.RawInputStream(samplerate=rate, blocksize=int(rate * BLOCK_SECONDS), channels=1, dtype="int16", callback=on_audio):
            while not _cancel.is_set():
                elapsed = time.monotonic() - started
                if elapsed > MAX_SECONDS or (elapsed > SILENCE_SECONDS and not heard_something):
                    break
                try:
                    block = blocks.get(timeout=0.5)
                except queue.Empty:
                    continue
                rec_cmd.AcceptWaveform(block)
                if rec.AcceptWaveform(block):
                    # True = Vosk detected a pause after speech: the sentence is complete.
                    text = json.loads(rec.Result())["text"]
                    if text:
                        return {"text": text, "command": _command(rec_cmd)}
                elif json.loads(rec.PartialResult())["partial"]:
                    heard_something = True
    except sd.PortAudioError as err:
        raise VoiceUnavailable("microphone_unavailable") from err
    if _cancel.is_set():
        return {"text": "", "command": ""}
    return {"text": json.loads(rec.FinalResult())["text"], "command": _command(rec_cmd)}


def transcribe_wav(path: str, phrases: list[str]) -> dict:
    """Same result as listen(), from a 16-bit mono WAV file. Used by tests (e.g. speech made by
    Piper), not by the kiosk."""
    with wave.open(path, "rb") as wav:
        rec = _recognizer(wav.getframerate())
        rec_cmd = _recognizer(wav.getframerate(), phrases)
        while data := wav.readframes(4000):
            rec.AcceptWaveform(data)
            rec_cmd.AcceptWaveform(data)
    return {"text": json.loads(rec.FinalResult())["text"], "command": _command(rec_cmd)}
