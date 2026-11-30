"""Admin medicine routes: sees drafts too. Create/update/delete arrive in the admin phase."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import catalog
from ..database import get_db

# TODO(auth): protect every /api/admin route once sign-in exists.
router = APIRouter(prefix="/api/admin/medicines", tags=["admin"])


@router.get("")
def list_records(q: str = "", db: Session = Depends(get_db)):
    pairs = catalog.look_alike_map(db)
    records = [catalog.summary(m, pairs) for m in catalog.search(db, q, verified_only=False)]
    edited = [r["updatedAt"] for r in records if r["updatedAt"]]
    return {"records": records, "total": len(records), "lastEdited": max(edited, default=None)}
