from fastapi import APIRouter

from ..services import power

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health():
    return {"status": "ok", "service": "tambot-backend"}


@router.get("/health/power")
def power_status():
    return power.read_power()
