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
      {"type": "answer", "kind": "greeting"}                      "hi", "thanks", "salamat"...
      {"type": "answer", "kind": "unclear"}                       not a question about this medicine
      {"type": "answer", "kind": "lines", "sources"}              no sure AI answer: the record lines
                                                                  that mention the question's subject
      {"type": "start", "kind": "ai"}, then {"type": "delta", "text"}..., then
      {"type": "done", "sources": [{"section", "line"}]}          AI answer and the lines it is based on
      {"type": "error", "error": "ai_unavailable" | "ai_model_missing"}
    "record" and "ai" events also have "answerLang", the language the answer is written in, and
    "speechLang", the language to read it aloud in (null when no voice can read it).
    The answer is in `lang` only when Pharmacy has entered the record in `lang`; otherwise it is in
    English (the AI never translates medical text itself). Questions may be in any of the three.
    "refused", "notInRecord", "greeting" and "unclear" are fixed screen messages: the kiosk reads them in its own text's language.
    """
    question = (body.question or "").strip()
    if not question and not body.section:
        raise HTTPException(422, {"error": "empty_question"})
    m = catalog.get(db, medicine_id)
    if m is None:
        raise HTTPException(404, {"error": "not_found", "id": medicine_id})
    d = catalog.detail(db, m, body.lang)

    def voice(lang: str) -> str | None:
        return lang if tts.speech_language(lang) == lang else None

    def record(section: str) -> dict:
        if not d["info"][section]:
            return {"type": "answer", "kind": "notInRecord"}
        # Exact record text: in `lang` only if that section is really translated (else it is English).
        lang = body.lang if catalog.translated(m, body.lang, (section,)) else "en"
        return {
            "type": "answer", "kind": "record", "section": section, "lines": d["info"][section],
            "answerLang": lang, "speechLang": voice(lang),
        }

    def events():
        if body.section:
            yield _line(record(body.section))
        elif ask.is_refused(question):
            yield _line({"type": "answer", "kind": "refused"})
        elif ask.is_greeting(question):
            yield _line({"type": "answer", "kind": "greeting"})
        elif section := ask.match_section(question):
            yield _line(record(section))
        elif ask.is_unclear(question):
            yield _line({"type": "answer", "kind": "unclear"})
        else:
            # The AI answers in the language of the record it is given: `lang` if the whole record is
            # translated, else English. Its answer is checked against that same text.
            lang = body.lang if catalog.translated(m, body.lang) else "en"
            yield from _ai(d if lang == body.lang else catalog.detail(db, m, "en"), question, lang, voice(lang))

    return StreamingResponse(events(), media_type="application/x-ndjson")


def _ai(d: dict, question: str, lang: str, speech_lang: str | None):
    # The whole answer is checked against the record before any of it is shown, so a wrong
    # answer never reaches the screen (answers are one to three sentences, so the wait is short).
    try:
        answer = ask.ai_answer(d, question, lang)
    except ask.AiUnavailable as err:
        # No AI: record lines that mention the question's subject still help, if there are any.
        yield _line(_fallback(d, question, lang, speech_lang) or {"type": "error", "error": err.code})
        return
    # Shown only if it answers what was asked, agrees with the record, AND at least one record
    # line clearly supports it.
    usable = (
        not answer.startswith(ask.MARKERS)
        and ask.answers_question(question, answer)
        and ask.grounded(d, answer)
        and ask.names_kept(d, answer)  # every medicine name spelled exactly as in the record
    )
    sources = ask.sources(d, answer) if usable else []
    if not sources:
        # Off topic, not in the record, or an answer that failed the check (often a bare "No.").
        unclear = answer.startswith(ask.OFF_TOPIC) or not ask.looks_like_question(question)
        yield _line(
            _fallback(d, question, lang, speech_lang)
            or {"type": "answer", "kind": "unclear" if unclear else "notInRecord"}
        )
        return
    yield _line({"type": "start", "kind": "ai", "answerLang": lang, "speechLang": speech_lang})
    yield _line({"type": "delta", "text": answer})
    yield _line({"type": "done", "sources": sources})


def _fallback(d: dict, question: str, lang: str, speech_lang: str | None) -> dict | None:
    """The exact record lines that mention what was asked, or None if no line does."""
    lines = ask.matching_lines(d, question)
    if not lines:
        return None
    return {"type": "answer", "kind": "lines", "sources": lines, "answerLang": lang, "speechLang": speech_lang}
