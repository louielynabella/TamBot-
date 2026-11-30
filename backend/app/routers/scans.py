import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db
from ..services import scanner
from ..services.camera import camera

router = APIRouter(prefix="/api/scans", tags=["scans"])

PREVIEW_FPS = 12


@router.get("/current")
def current_scan(db: Session = Depends(get_db)):
    """Read the barcodes in the camera frame right now and match each to a verified medicine.

    Each slot has `medicine: null` when the code is not registered (or not verified).
    503 {"error": "camera_unavailable" | "barcode_reader_unavailable"} if scanning can't run.
    Nothing is stored: scans are not logged.
    """
    try:
        frame = scanner.scan_frame()
    except scanner.ScannerUnavailable as err:
        raise HTTPException(status_code=503, detail={"error": err.code}) from err

    pairs = catalog.look_alike_map(db)
    slots = []
    for c in frame["codes"]:
        m = catalog.by_barcode(db, c["code"])
        slots.append({**c, "medicine": catalog.summary(m, pairs) if m else None})
    return {"frame": frame["frame"], "slots": slots, "maxSlots": scanner.MAX_SLOTS}


@router.get("/preview")
async def preview(request: Request):
    """Live camera preview as MJPEG: a never-ending series of JPEGs a plain <img> can show."""
    if scanner.is_fake():
        raise HTTPException(status_code=404, detail={"error": "no_camera_in_fake_mode"})
    # Grab one frame first so a missing camera gives a 503 instead of an empty stream.
    first = await run_in_threadpool(camera.jpeg)
    if first is None:
        raise HTTPException(status_code=503, detail={"error": "camera_unavailable"})

    async def frames():
        jpg = first
        # Stop when the kiosk leaves the scan screen (the browser closes the connection).
        while jpg is not None and not await request.is_disconnected():
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
            await asyncio.sleep(1 / PREVIEW_FPS)
            jpg = await run_in_threadpool(camera.jpeg)

    return StreamingResponse(frames(), media_type="multipart/x-mixed-replace; boundary=frame")
