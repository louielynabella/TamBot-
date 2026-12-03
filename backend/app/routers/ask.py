"""Ask about one medicine (kiosk "Ask" screen). See services/ask.py for how questions are answered."""

import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db
from ..services import ask, tts

router = APIRouter(prefix="/api/medicines", tags=["ask"])

Language = Literal["en", "fil", "ceb"]
Section = Literal["uses", "howToTake", "precautions", "sideEffects", "storage"]


class AskRequest(BaseModel):
    # A typed or spoken question, or `section` for a suggested-question button.
    question: str | None = Field(default=None, max_length=300)
    section: Section | None = None
    lang: Language = "en"


def _line(event: dict) -> bytes:
    return (json.dumps(event, ensure_ascii=False) + "\n").encode()


@router.post("/{medicine_id}/ask")
def ask_about_medicine(medicine_id: int, body: AskRequest, db: Session = Depends(get_db)):
    """Answer a question about one verified medicine, only from its record.

    Streams newline-delimited JSON (application/x-ndjson), one event per line:
      {"type": "answer", "kind": "record", "section", "lines"}   exact text of one section
      {"type": "answer", "kind": "refused"}                       dose / patient / diagnosis question
      {"type": "answer", "kind": "notInRecord"}                   the record doesn't say
      {"type": "start", "kind": "ai"}, then {"type": "delta", "text"}..., then
      {"type": "done", "sources": [{"section", "line"}]}          AI answer and the lines it is based on
      {"type": "error", "error": "ai_unavailable" | "ai_model_missing"}
    Every answer event also has "speakable": whether Read aloud has a voice for `lang`.
    """
    question = (body.question or "").strip()
    if not question and not body.section:
        raise HTTPException(422, {"error": "empty_question"})
    m = catalog.get(db, medicine_id)
    if m is None:
        raise HTTPException(404, {"error": "not_found", "id": medicine_id})
    d = catalog.detail(db, m, body.lang)
    speakable = tts.speech_language(body.lang) == body.lang

    def record(section: str) -> dict:
        if not d["info"][section]:
            return {"type": "answer", "kind": "notInRecord", "speakable": speakable}
        return {"type": "answer", "kind": "record", "section": section, "lines": d["info"][section], "speakable": speakable}

    def events():
        if body.section:
            yield _line(record(body.section))
        elif ask.is_refused(question):
            yield _line({"type": "answer", "kind": "refused", "speakable": speakable})
        elif section := ask.match_section(question):
            yield _line(record(section))
        else:
            yield from _ai(d, question, body.lang, speakable)

    return StreamingResponse(events(), media_type="application/x-ndjson")


def _ai(d: dict, question: str, lang: str, speakable: bool):
    # The whole answer is checked against the record before any of it is shown, so a wrong
    # answer never reaches the screen (answers are one to three sentences, so the wait is short).
    try:
        answer = "".join(ask.stream_answer(d, question, lang)).strip()
    except ask.AiUnavailable as err:
        yield _line({"type": "error", "error": err.code})
        return
    # Shown only if it answers what was asked, agrees with the record, AND at least one record
    # line clearly supports it.
    usable = not answer.startswith(ask.NOT_IN_RECORD) and ask.answers_question(question, answer) and ask.grounded(d, answer)
    sources = ask.sources(d, answer) if usable else []
    if not sources:
        yield _line({"type": "answer", "kind": "notInRecord", "speakable": speakable})
        return
    yield _line({"type": "start", "kind": "ai", "speakable": speakable})
    yield _line({"type": "delta", "text": answer})
    yield _line({"type": "done", "sources": sources})
