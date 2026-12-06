"""Search the Philippine FDA reference list (app/fda_import.py) from the admin's "Add medicine" form."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import FdaProduct

# TODO(auth): protect with the other /api/admin routes once sign-in exists.
router = APIRouter(prefix="/api/admin/fda-products", tags=["admin"])

MAX_RESULTS = 10


@router.get("")
def search(q: str = Query("", max_length=100), db: Session = Depends(get_db)):
    """Products matching every word of `q` in their generic name, brand, strength or registration
    number, so "losartan 50", "amlo norvasc" and "DR-XY33208" all work. `loaded` is false until the list is imported."""
    loaded = db.scalar(select(FdaProduct.registration_number).limit(1)) is not None
    words = q.split()
    if not loaded or not words or len(q.strip()) < 2:
        return {"loaded": loaded, "results": []}

    query = select(FdaProduct)
    for word in words:
        pattern = f"%{word}%"
        query = query.where(or_(
            FdaProduct.generic_name.ilike(pattern),
            FdaProduct.brand_name.ilike(pattern),
            FdaProduct.strength.ilike(pattern),
            FdaProduct.registration_number.ilike(pattern),
        ))
    # Generic names that start with what was typed first ("losartan" before "amlodipine + losartan").
    starts = case((FdaProduct.generic_name.ilike(f"{words[0]}%"), 0), else_=1)
    rows = db.scalars(query.order_by(starts, FdaProduct.generic_name, FdaProduct.brand_name).limit(MAX_RESULTS))
    today = date.today()
    return {
        "loaded": True,
        "results": [
            {
                "registrationNumber": p.registration_number,
                "generic": p.generic_name,
                "brand": p.brand_name,
                "strength": p.strength,
                "form": p.dosage_form,
                "classification": p.classification,
                "category": p.category,
                "manufacturer": p.manufacturer,
                "expiresOn": p.expires_on.isoformat() if p.expires_on else None,
                "expired": bool(p.expires_on and p.expires_on < today),
            }
            for p in rows
        ],
    }
