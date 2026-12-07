from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db
from ..services import stt, tts, voice_commands

router = APIRouter(prefix="/api/voice", tags=["voice"])

Language = Literal["en", "fil", "ceb"]


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: Language = "en"


def _names(db: Session) -> list[str]:
    """Generic and brand names of the verified medicines: what the recogniser should expect to hear."""
    medicines = catalog.search(db)
    return list(dict.fromkeys(n for m in medicines for n in (m.generic_name, m.brand_name) if n))


def understand(db: Session, heard: dict) -> dict:
    """What the kiosk should do with `heard` (stt.listen() result). For a medicine, also any sound-alike."""
    result = voice_commands.interpret(heard, catalog.search(db))
    out = {"heard": heard["text"], "intent": result["intent"], "medicine": None, "soundsLike": None}
    if result["matches"]:
        m = result["matches"][0]["medicine"]
        d = catalog.detail(db, m, "en")
        out["medicine"] = {k: d[k] for k in ("id", "name", "strength", "form", "status")}
        out["confidence"] = result["matches"][0]["confidence"]
        # Names that sound alike are the real danger with voice, so flag one if it exists.
        out["soundsLike"] = next((la for la in d["lookAlikes"] if la["kind"] in ("sound", "both")), None)
    return out


@router.post("/listen")
async def listen(db: Session = Depends(get_db)):
    """Listen on the kiosk microphone (English) until the nurse stops talking, then interpret.

    Returns {heard, intent: scan | readAgain | goBack | help | medicine | unknown,
    medicine, soundsLike, confidence}. heard = "" if nobody spoke or the listen was cancelled.
    503 {"error": "voice_model_missing" | "microphone_unavailable"}, 409 {"error": "busy"}.
    """
    try:
        heard = await run_in_threadpool(stt.listen, voice_commands.PHRASES, _names(db))  # up to ~12 s while recording
    except stt.VoiceUnavailable as err:
        raise HTTPException(status_code=409 if err.code == "busy" else 503, detail={"error": err.code}) from err
    return understand(db, heard)


@router.post("/dictate")
async def dictate(db: Session = Depends(get_db)):
    """Listen on the kiosk microphone (English) and return what was said, without treating it as a
    command. Used by the Ask screen's mic. Returns {heard}; same errors as /listen."""
    try:
        heard = await run_in_threadpool(stt.listen, [], _names(db))
    except stt.VoiceUnavailable as err:
        raise HTTPException(status_code=409 if err.code == "busy" else 503, detail={"error": err.code}) from err
    return {"heard": heard["text"]}


@router.post("/listen/cancel", status_code=204)
def cancel_listen():
    """Stop listening early (the Cancel button on the Listening screen)."""
    stt.cancel()


async def _wav(text: str, language: str) -> Response:
    try:
        # Piper takes a few seconds on the Pi; run it off the event loop.
        clip = await run_in_threadpool(tts.synthesize, text, language)
    except tts.VoiceUnavailable as err:
        raise HTTPException(status_code=503, detail={"error": err.code}) from err
    # Content-Language says which language is really spoken (English if `language` has no voice).
    return Response(clip, media_type="audio/wav", headers={"Content-Language": tts.speech_language(language)})


@router.get("/medicines/{medicine_id}")
async def read_medicine_aloud(medicine_id: int, lang: Language = "en", db: Session = Depends(get_db)):
    """A verified medicine's explanation as speech (audio/wav), for the kiosk "Read aloud" button.

    Read in `lang` only if this kiosk has a voice for it AND the record is fully translated into
    it; otherwise in English (English text, English voice), never a mix.
    503 {"error": "voice_missing"} if the voice file isn't in backend/models_data/.
    """
    m = catalog.get(db, medicine_id)
    if m is None:
        raise HTTPException(status_code=404, detail={"error": "not_found"})
    spoken = tts.speech_language(lang) if catalog.translated(m, lang) else "en"
    return await _wav(tts.medicine_script(catalog.detail(db, m, spoken), spoken), spoken)


@router.post("/speak")
async def speak(body: SpeakRequest):
    """Any short text as speech (audio/wav). Used for Ask answers and for testing voices.
    Units are written out first ("5 mg" is read as "5 milligrams")."""
    return await _wav(tts.spoken(body.text), body.language)
