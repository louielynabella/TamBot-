from fastapi import APIRouter

from ..services import scanner

router = APIRouter(prefix="/api/scans", tags=["scans"])


@router.get("/current")
def current_scan():
    # TODO: look each code up in the medicines table and attach medicineId (null = not registered).
    return {"slots": scanner.scan_frame(), "maxSlots": scanner.MAX_SLOTS}
