from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..services import stt, tts

router = APIRouter(prefix="/api/voice", tags=["voice"])


class ListenRequest(BaseModel):
    language: str = "en"  # TODO: pick a Vosk model per language (en / fil / ceb)
    seconds: float = Field(5.0, gt=0, le=15)


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: str = "en"


@router.post("/listen")
def listen(body: ListenRequest):
    # TODO: match the transcript to a verified medicine (+ any sound-alike) before returning.
    return stt.listen(body.seconds)


@router.post("/speak")
def speak(body: SpeakRequest):
    return tts.speak(body.text)
