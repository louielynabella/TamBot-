"""Speech-to-text for voice commands and spoken questions, fully offline (English only).

The backend owns the microphone, like the camera. Two recognisers:
- Whisper (faster-whisper, "base.en"): the normal one. It is told the ward's medicine names, so
  it can write "losartan", which Vosk's small model cannot (the word isn't in its vocabulary).
- Vosk: the fallback when Whisper's package or model isn't installed. Lighter, less accurate.

Audio stays in memory, is never saved, and nothing heard is stored or linked to a person.

Set VOICE_FAKE_TEXT in backend/.env (e.g. "losartan") to develop without a microphone:
listen() then returns that text instead of recording.
"""

import json
import logging
import os
import queue
import threading
import time
import wave
from pathlib import Path

import numpy as np

log = logging.getLogger("uvicorn.error")

MODELS_DIR = Path(__file__).resolve().parents[2] / "models_data"
DEFAULT_VOSK = "vosk-model-small-en-us-0.15"
DEFAULT_WHISPER = "whisper-base.en"

RATE = 16000  # what both recognisers were trained on
MAX_SECONDS = 12.0  # longest a nurse can talk
SILENCE_SECONDS = 6.0  # give up if nobody starts talking within this time
END_PAUSE_SECONDS = 1.2  # a pause this long ends the sentence; shorter ones are just thinking
CHECK_SECONDS = 0.3  # how often to look for that pause
BLOCK_SECONDS = 0.1  # audio arrives in 100 ms blocks
MAX_GAIN = 8.0  # quiet microphones are turned up by at most this much


class VoiceUnavailable(Exception):
    """Model or microphone missing, or already listening. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_vosk = None
_whisper = None
_busy = threading.Lock()  # one microphone, so one listen at a time
_cancel = threading.Event()


def cancel() -> None:
    """Stop a listen() in progress (the kiosk's Cancel button)."""
    _cancel.set()


def listen(phrases: list[str], names: list[str] | None = None) -> dict:
    """Record until the speaker finishes (or MAX_SECONDS).

    phrases: the command phrases ([] when dictating a question). names: medicine names to expect.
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
        return _record(phrases, names or [])
    finally:
        _busy.release()


# ---------- Microphone ----------


def _device(sd):
    """MIC_DEVICE from backend/.env (a number, or part of the name), else the system default."""
    wanted = os.getenv("MIC_DEVICE", "").strip()
    if wanted:
        return int(wanted) if wanted.isdigit() else wanted
    return None


def _open_microphone(sd, on_audio):
    """An input stream (not started), and its sample rate: 16 kHz, or the microphone's own."""
    # PortAudio lists devices once, at start-up; restart it so a microphone plugged in later (or a
    # new system default) is found. Safe: only one listen runs at a time.
    sd._terminate()
    sd._initialize()
    device = _device(sd)
    info = sd.query_devices(device, "input")
    for rate in (RATE, int(info["default_samplerate"])):
        try:
            stream = sd.RawInputStream(
                device=device, samplerate=rate, blocksize=int(rate * BLOCK_SECONDS), channels=1, dtype="int16", callback=on_audio
            )
            log.info("Voice: listening on %r at %d Hz", info["name"], rate)
            return stream, rate
        except sd.PortAudioError:
            if rate != RATE:
                raise


def _record(phrases: list[str], names: list[str]) -> dict:
    blocks: queue.Queue[bytes] = queue.Queue()
    try:
        import sounddevice as sd

        stream, rate = _open_microphone(sd, lambda data, frames, time_info, status: blocks.put(bytes(data)))
    except Exception as err:  # no PortAudio, no input device, device in use...
        raise VoiceUnavailable("microphone_unavailable") from err

    def incoming():
        """Audio blocks as they arrive, until Cancel, MAX_SECONDS, or the microphone dies."""
        started = time.monotonic()
        while not _cancel.is_set() and time.monotonic() - started < MAX_SECONDS + 5:
            try:
                yield blocks.get(timeout=2)
            except queue.Empty:
                raise VoiceUnavailable("microphone_unavailable") from None

    try:
        # Start recording BEFORE loading a model (seconds, the first time): blocks queue up
        # meanwhile, so the first words are not lost.
        with stream:
            if not whisper_ready():
                return _vosk_listen(incoming(), rate, phrases)
            audio = _until_quiet(incoming(), rate)
    except sd.PortAudioError as err:
        raise VoiceUnavailable("microphone_unavailable") from err
    if audio is None or _cancel.is_set():
        return {"text": "", "command": ""}
    return _whisper_text(audio, phrases, names)


# ---------- Whisper ----------


def whisper_path() -> Path:
    return MODELS_DIR / os.getenv("WHISPER_MODEL", DEFAULT_WHISPER)


def whisper_ready() -> bool:
    if not (whisper_path() / "model.bin").is_file():
        return False
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return True


def _loud_enough(audio):
    """Turn quiet speech up to a normal level."""
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    return audio * min(MAX_GAIN, 0.9 / peak) if peak > 0 else audio


def _until_quiet(blocks, rate: int):
    """Collect audio until the speaker pauses. 16 kHz float audio, or None if nobody spoke.
    Speech is told apart from noise by Silero VAD, which comes with faster-whisper."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    options = VadOptions(min_speech_duration_ms=150, min_silence_duration_ms=300, speech_pad_ms=100)
    parts, seconds, next_check = [], 0.0, CHECK_SECONDS
    audio, speech = None, []
    for block in blocks:
        part = np.frombuffer(block, dtype=np.int16)
        parts.append(part)
        seconds += len(part) / rate
        if seconds < next_check:
            continue
        next_check = seconds + CHECK_SECONDS
        audio = np.concatenate(parts).astype(np.float32) / 32768
        if rate != RATE:
            count = int(len(audio) * RATE / rate)
            audio = np.interp(np.arange(count) * rate / RATE, np.arange(len(audio)), audio).astype(np.float32)
        audio = _loud_enough(audio)
        speech = get_speech_timestamps(audio, options)
        if speech and (len(audio) - speech[-1]["end"]) / RATE >= END_PAUSE_SECONDS:
            break
        if seconds >= MAX_SECONDS or (not speech and seconds >= SILENCE_SECONDS):
            break
    return audio if speech else None


def _whisper_text(audio, phrases: list[str], names: list[str]) -> dict:
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel

        _whisper = WhisperModel(str(whisper_path()), device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    # A prompt only hints at the spelling. (faster-whisper's stronger "hotwords" option turned
    # unclear speech into the WRONG medicine from the list, so it is not used.)
    hint = f"Medicines: {', '.join(names)}."
    if phrases:
        hint += " Commands: scan, read again, go back, help."
    segments, _ = _whisper.transcribe(
        audio, language="en", beam_size=3, initial_prompt=hint, condition_on_previous_text=False,
        without_timestamps=True, vad_filter=True,
    )
    text = " ".join(s.text.strip() for s in segments if s.no_speech_prob < 0.8).lower().strip()
    if not any(c.isalnum() for c in text):
        text = ""
    return {"text": text, "command": ""}  # commands are found in the text (voice_commands.py)


# ---------- Vosk (fallback) ----------


def model_path() -> Path:
    return MODELS_DIR / os.getenv("VOSK_MODEL", DEFAULT_VOSK)


def _recognizer(sample_rate: int, phrases: list[str] | None = None):
    """A fresh Vosk recogniser, limited to `phrases` if given. The model (~1 s to load) is
    loaded once and kept."""
    global _vosk
    try:
        import vosk
    except ImportError as err:
        raise VoiceUnavailable("voice_model_missing") from err
    if _vosk is None:
        if not (model_path() / "am").is_dir():
            raise VoiceUnavailable("voice_model_missing")
        vosk.SetLogLevel(-1)  # Vosk is chatty on stderr
        _vosk = vosk.Model(str(model_path()))
    # Any sample rate works: Vosk resamples to what the model was trained on (16 kHz).
    if phrases:
        # "[unk]" lets this recogniser say "none of these" instead of forcing a command.
        return vosk.KaldiRecognizer(_vosk, sample_rate, json.dumps([*phrases, "[unk]"]))
    return vosk.KaldiRecognizer(_vosk, sample_rate)


def _command(rec, phrases: list[str]) -> str:
    """The command phrase the limited recogniser chose, or "" for none."""
    text = json.loads(rec.FinalResult())["text"]
    return "" if not phrases or "[unk]" in text else text


def _vosk_listen(blocks, rate: int, phrases: list[str]) -> dict:
    """One recogniser writes down anything; the other may only choose a command phrase, which
    makes short commands like "scan" more reliable."""
    rec, rec_cmd = _recognizer(rate), _recognizer(rate, phrases)
    seconds, heard_something = 0.0, False
    for block in blocks:
        seconds += len(block) / 2 / rate
        rec_cmd.AcceptWaveform(block)
        if rec.AcceptWaveform(block):  # True = Vosk detected a pause after speech
            text = json.loads(rec.Result())["text"]
            if text:
                return {"text": text, "command": _command(rec_cmd, phrases)}
        elif json.loads(rec.PartialResult())["partial"]:
            heard_something = True
        if seconds >= MAX_SECONDS or (seconds >= SILENCE_SECONDS and not heard_something):
            break
    if _cancel.is_set():
        return {"text": "", "command": ""}
    return {"text": json.loads(rec.FinalResult())["text"], "command": _command(rec_cmd, phrases)}


# ---------- Tests ----------


def transcribe_wav(path: str, phrases: list[str], names: list[str] | None = None) -> dict:
    """Same result as listen(), from a 16-bit mono WAV file. Used by tests (e.g. speech made by
    Piper), not by the kiosk."""
    with wave.open(path, "rb") as wav:
        rate, data = wav.getframerate(), wav.readframes(wav.getnframes())
    data += bytes(2 * int(rate * 2))  # 2 s of silence, so the end of the sentence is noticed
    size = 2 * int(rate * BLOCK_SECONDS)
    blocks = (data[i : i + size] for i in range(0, len(data), size))
    if not whisper_ready():
        return _vosk_listen(blocks, rate, phrases)
    audio = _until_quiet(blocks, rate)
    return _whisper_text(audio, phrases, names or []) if audio is not None else {"text": "", "command": ""}
