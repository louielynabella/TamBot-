from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db
from ..services import stt, tts

router = APIRouter(prefix="/api/voice", tags=["voice"])

Language = Literal["en", "fil", "ceb"]


class ListenRequest(BaseModel):
    language: str = "en"  # TODO: pick a Vosk model per language (en / fil / ceb)
    seconds: float = Field(5.0, gt=0, le=15)


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: Language = "en"


@router.post("/listen")
def listen(body: ListenRequest):
    # TODO: match the transcript to a verified medicine (+ any sound-alike) before returning.
    return stt.listen(body.seconds)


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

    Languages without a Piper voice are read in English (English text, English voice).
    503 {"error": "voice_missing"} if the voice file isn't in backend/models_data/.
    """
    m = catalog.get(db, medicine_id)
    if m is None:
        raise HTTPException(status_code=404, detail={"error": "not_found"})
    spoken = tts.speech_language(lang)
    return await _wav(tts.medicine_script(catalog.detail(db, m, spoken), spoken), spoken)


@router.post("/speak")
async def speak(body: SpeakRequest):
    """Any short text as speech (audio/wav). Used for testing voices."""
    return await _wav(body.text, body.language)
