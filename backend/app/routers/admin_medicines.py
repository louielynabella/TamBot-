"""Admin medicine routes: list, read, create, update, delete, and barcode linking.

Errors use short codes (e.g. "duplicate_code") instead of sentences, so the frontend
shows them in the admin's language from i18n/en.js.
"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from .. import catalog, glossary
from ..database import get_db
from ..models import LabelText, LookAlikePair, Medicine, MedicineCode, MedicineStatus, MedicineText, utcnow
from ..schemas import CodeIn, MedicineIn

# TODO(auth): protect every /api/admin route once sign-in exists.
router = APIRouter(prefix="/api/admin/medicines", tags=["admin"])

DEFAULT_VERIFIER = "Pharmacy"


def field_errors(fields: dict[str, str], status: int = 422):
    """Raise an error the form can show next to each field: {"fields": {"genericName": "duplicate"}}."""
    raise HTTPException(status, {"fields": fields})


def get_or_404(db: Session, medicine_id: int) -> Medicine:
    m = catalog.get(db, medicine_id, verified_only=False)
    if m is None:
        raise HTTPException(404, {"error": "not_found"})
    return m


def admin_detail(db: Session, m: Medicine) -> dict:
    """Everything the edit form needs, including raw text for every language."""
    texts = {t.language: t for t in m.texts}
    label = db.get(LabelText, m.id)
    return {
        # Set if the English text was copied from a US label (app/label_texts.py).
        "labelSource": {"name": label.label_name, "setId": label.set_id} if label else None,
        **catalog.detail(db, m, catalog.FALLBACK_LANGUAGE),
        "texts": {
            lang: {key: getattr(texts[lang], column) if lang in texts else "" for column, key in catalog.TEXT_FIELDS.items()}
            for lang in catalog.LANGUAGES
        },
    }


def validate(db: Session, body: MedicineIn, medicine_id: int | None) -> None:
    errors = {}
    # Safety rule: nothing reaches the kiosk without at least an English "Uses" text.
    english = body.texts.get("en")
    if body.status == MedicineStatus.verified and not (english and english.uses):
        errors["texts.en.uses"] = "required_for_verified"

    # Same generic + strength + form twice would show staff two records for one product.
    same = select(Medicine.id).where(
        Medicine.generic_name == body.generic_name.lower(),
        Medicine.strength == body.strength,
        Medicine.dosage_form == body.dosage_form,
    )
    if medicine_id is not None:
        same = same.where(Medicine.id != medicine_id)
    if db.scalar(same) is not None:
        errors["genericName"] = "duplicate_record"

    # Medicine names are never translated: a Filipino/Cebuano text must keep every name its
    # English text has, exactly (e.g. "Biogesic", not "Biyogesik"). See app/glossary.py.
    look_alike_names = db.scalars(select(Medicine.display_name).where(Medicine.id.in_([la.id for la in body.look_alikes]))).all()
    names = glossary.names_for({
        "name": body.display_name, "generic": body.generic_name, "brand": body.brand_name,
        "lookAlikes": [{"name": n} for n in look_alike_names],
    })
    for lang in ("fil", "ceb"):
        if english and lang in body.texts:
            for column, key in catalog.TEXT_FIELDS.items():
                translated = getattr(body.texts[lang], column)
                if translated and glossary.missing_names(getattr(english, column), translated, names):
                    errors[f"texts.{lang}.{key}"] = "name_changed"

    others = {la.id for la in body.look_alikes}
    if medicine_id in others:
        errors["lookAlikes"] = "self_look_alike"
    elif others and len(db.scalars(select(Medicine.id).where(Medicine.id.in_(others))).all()) != len(others):
        errors["lookAlikes"] = "unknown_medicine"

    if errors:
        field_errors(errors, 409 if list(errors.values()) == ["duplicate_record"] else 422)


def apply(db: Session, m: Medicine, body: MedicineIn) -> None:
    m.display_name = body.display_name
    m.generic_name = body.generic_name.lower()  # matching (search, OCR, voice) is case-insensitive
    m.brand_name = body.brand_name or None
    m.strength = body.strength
    m.dosage_form = body.dosage_form

    # Stamp the date only when a record *becomes* verified; re-saving keeps the original date.
    if body.status == MedicineStatus.verified:
        if m.status != MedicineStatus.verified or m.verified_on is None:
            m.verified_on = date.today()
        m.verified_by = body.verified_by or DEFAULT_VERIFIER
    else:
        m.verified_on = None
        m.verified_by = None
    m.status = body.status
    # Text and pair edits live in other tables, so bump the timestamp ourselves.
    m.updated_at = utcnow()

    existing = {t.language: t for t in m.texts}
    for lang, texts in body.texts.items():
        row = existing.get(lang)
        if texts.is_empty() and lang != catalog.FALLBACK_LANGUAGE:
            if row:
                m.texts.remove(row)  # empty translation: drop it so the kiosk falls back to English
            continue
        if row is None:
            row = MedicineText(language=lang)
            m.texts.append(row)
        for column in catalog.TEXT_FIELDS:
            setattr(row, column, getattr(texts, column))

    db.flush()  # a new medicine needs its id before pairs can point at it
    db.execute(delete(LookAlikePair).where(or_(LookAlikePair.medicine_a_id == m.id, LookAlikePair.medicine_b_id == m.id)))
    seen = set()
    for la in body.look_alikes:
        if la.id in seen:
            continue
        seen.add(la.id)
        low, high = sorted((m.id, la.id))  # stored smaller id first (see LookAlikePair)
        db.add(LookAlikePair(medicine_a_id=low, medicine_b_id=high, kind=la.kind))


# ---------- Routes ----------


@router.get("")
def list_records(
    q: str = Query("", max_length=100),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """One page of records matching `q`, verified ones first. `total` counts every match."""
    pairs = catalog.look_alike_map(db)
    found, total = catalog.admin_page(db, q, page, size)
    last_edited = db.scalar(select(func.max(Medicine.updated_at)))
    return {
        "records": [catalog.summary(m, pairs) for m in found],
        "total": total,
        "lastEdited": catalog.iso_utc(last_edited),
    }


@router.get("/{medicine_id}")
def read_record(medicine_id: int, db: Session = Depends(get_db)):
    return admin_detail(db, get_or_404(db, medicine_id))


@router.post("", status_code=201)
def create_record(body: MedicineIn, db: Session = Depends(get_db)):
    validate(db, body, None)
    m = Medicine()
    db.add(m)
    apply(db, m, body)
    db.commit()
    return admin_detail(db, get_or_404(db, m.id))


@router.put("/{medicine_id}")
def update_record(medicine_id: int, body: MedicineIn, db: Session = Depends(get_db)):
    m = get_or_404(db, medicine_id)
    validate(db, body, medicine_id)
    apply(db, m, body)
    db.commit()
    db.expire_all()  # reload texts/pairs so the response shows what was saved
    return admin_detail(db, get_or_404(db, medicine_id))


@router.delete("/{medicine_id}", status_code=204)
def delete_record(medicine_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, medicine_id))  # codes, texts and pairs go too (ON DELETE CASCADE)
    db.commit()
    return Response(status_code=204)


@router.post("/{medicine_id}/codes", status_code=201)
def link_code(medicine_id: int, body: CodeIn, db: Session = Depends(get_db)):
    m = get_or_404(db, medicine_id)
    code = catalog.normalise_code(body.code)
    if not catalog.is_valid_gtin13(code):
        field_errors({"code": "invalid_code"})
    owner = db.scalar(select(MedicineCode).where(MedicineCode.code == code))
    if owner is not None:
        # Say which record has it, so the admin can fix the right one.
        raise HTTPException(409, {"fields": {"code": "duplicate_code"}, "linkedTo": owner.medicine.display_name})
    m.codes.append(MedicineCode(code=code))
    m.updated_at = utcnow()
    db.commit()
    return {"codes": [c.code for c in m.codes]}


@router.delete("/{medicine_id}/codes/{code}", status_code=204)
def unlink_code(medicine_id: int, code: str, db: Session = Depends(get_db)):
    m = get_or_404(db, medicine_id)
    row = next((c for c in m.codes if c.code == catalog.normalise_code(code)), None)
    if row is None:
        raise HTTPException(404, {"error": "not_found"})
    m.codes.remove(row)
    m.updated_at = utcnow()
    db.commit()
    return Response(status_code=204)
