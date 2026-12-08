"""Kiosk medicine routes. Verified records only, plus, in a demo (KIOSK_SHOW_SAMPLES=1), FDA samples
with status "draft", which the kiosk marks as not verified."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db

router = APIRouter(prefix="/api/medicines", tags=["medicines"])

Language = Literal["en", "fil", "ceb"]


@router.get("")
def list_medicines(q: str = "", db: Session = Depends(get_db)):
    """Up to 50 medicines whose display, generic or brand name contains `q`."""
    pairs = catalog.look_alike_map(db)
    return [catalog.summary(m, pairs) for m in catalog.kiosk_search(db, q)]


# Declared before /{medicine_id}: otherwise "barcode" would be parsed as an id and fail with 422.
@router.get("/barcode/{code}")
def get_by_barcode(code: str, lang: Language = "en", db: Session = Depends(get_db)):
    m = catalog.by_barcode(db, code)
    if m is None:
        # 404 with a machine-readable reason so the kiosk can show "Not registered".
        raise HTTPException(404, {"error": "not_found", "code": catalog.normalise_code(code)})
    return catalog.detail(db, m, lang)


@router.get("/{medicine_id}")
def get_medicine(medicine_id: int, lang: Language = "en", db: Session = Depends(get_db)):
    m = catalog.kiosk_get(db, medicine_id)
    if m is None:
        raise HTTPException(404, {"error": "not_found", "id": medicine_id})
    return catalog.detail(db, m, lang)
