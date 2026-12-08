"""The admin form's "Draft with AI" button. See services/drafting.py."""

from fastapi import APIRouter, HTTPException

from ..schemas import DraftIn
from ..services import drafting

# TODO(auth): protect with the other /api/admin routes once sign-in exists (it uses the team's Gemini quota).
router = APIRouter(prefix="/api/admin/draft", tags=["admin"])


@router.post("")
def draft(body: DraftIn):
    """Write (but don't save) a draft explanation in English, Filipino and Cebuano."""
    try:
        return drafting.write_draft(body)
    except drafting.DraftUnavailable as err:
        raise HTTPException(503, {"error": str(err)}) from err
