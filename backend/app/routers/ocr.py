from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db
from ..services import ocr, scanner
from ..services.camera import camera

router = APIRouter(prefix="/api/ocr", tags=["ocr"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # a phone photo is 2-6 MB
FAKE_LABEL_TEXT = "PREDNISONE 5 mg TABLET\nRx only. Store below 30 °C"


def _unavailable(code: str) -> HTTPException:
    return HTTPException(status_code=503, detail={"error": code})


def _result(db: Session, text: str) -> dict:
    """OCR text + suggested medicines (verified only), best first. Never auto-accepted."""
    pairs = catalog.look_alike_map(db)
    matches = ocr.match(text, catalog.search(db))
    return {
        "text": text.strip(),
        "matches": [
            {"medicine": catalog.summary(r["medicine"], pairs), "confidence": r["confidence"], "matchedText": r["matchedText"]}
            for r in matches
        ],
    }


async def _read(image) -> str:
    try:
        # Tesseract takes 0.5-3 s; run it off the event loop so the server stays responsive.
        return await run_in_threadpool(ocr.read_text, image)
    except ocr.OcrUnavailable as err:
        raise _unavailable(err.code) from err


@router.post("")
async def read_uploaded_label(image: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a label photo (multipart field `image`, JPEG/PNG). Nothing is stored.

    422 {"fields": {"image": "invalid_image" | "too_large"}} for a bad file,
    503 {"error": "ocr_engine_unavailable"} if Tesseract isn't installed.
    """
    data = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=422, detail={"fields": {"image": "too_large"}})
    picture = ocr.decode_image(data)
    if picture is None:
        raise HTTPException(status_code=422, detail={"fields": {"image": "invalid_image"}})
    return _result(db, await _read(picture))


@router.post("/camera")
async def read_camera_label(db: Session = Depends(get_db)):
    """Read the label held in front of the kiosk camera right now (the backend owns the camera)."""
    if scanner.is_fake():
        return _result(db, FAKE_LABEL_TEXT)  # no camera in fake mode: pretend we read a box
    frame = await run_in_threadpool(camera.latest)
    if frame is None:
        raise _unavailable("camera_unavailable")
    return _result(db, await _read(frame))
