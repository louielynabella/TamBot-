from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db
from ..services import scanner

router = APIRouter(prefix="/api/scans", tags=["scans"])


@router.get("/current")
def current_scan(db: Session = Depends(get_db)):
    """Codes in the camera frame, each matched to a verified medicine (null = not registered)."""
    pairs = catalog.look_alike_map(db)
    slots = []
    for s in scanner.scan_frame():
        m = catalog.by_barcode(db, s["code"])
        slots.append({**s, "medicine": catalog.summary(m, pairs) if m else None})
    return {"slots": slots, "maxSlots": scanner.MAX_SLOTS}
