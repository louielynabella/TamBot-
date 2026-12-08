"""Medicine queries + JSON shapes shared by the kiosk and admin routers.

The JSON uses the same camelCase field names the React screens already use,
so the frontend didn't need rewriting when it switched from mock data.
"""

import os
from datetime import timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from . import glossary
from .models import FdaSample, LookAlikePair, Medicine, MedicineCode, MedicineStatus

LANGUAGES = ("en", "fil", "ceb")
FALLBACK_LANGUAGE = "en"
TEXT_FIELDS = {  # db column -> JSON key
    "uses": "uses",
    "how_to_take": "howToTake",
    "precautions": "precautions",
    "side_effects": "sideEffects",
    "storage": "storage",
}


def _lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _base_query():
    # selectinload fetches texts/codes in one extra query instead of one per medicine.
    return select(Medicine).options(selectinload(Medicine.texts), selectinload(Medicine.codes))


def look_alike_map(db: Session) -> dict[int, list[tuple[int, str]]]:
    """medicine id -> [(other id, kind)], both directions."""
    pairs: dict[int, list[tuple[int, str]]] = {}
    for p in db.scalars(select(LookAlikePair)):
        pairs.setdefault(p.medicine_a_id, []).append((p.medicine_b_id, p.kind.value))
        pairs.setdefault(p.medicine_b_id, []).append((p.medicine_a_id, p.kind.value))
    return pairs


def iso_utc(dt) -> str | None:
    # SQLite drops the timezone on save; our timestamps are always UTC, so mark them as such.
    if dt is None:
        return None
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


def summary(m: Medicine, pairs: dict) -> dict:
    return {
        "id": m.id,
        "name": m.display_name,
        "generic": m.generic_name,
        "brand": m.brand_name,
        "strength": m.strength,
        "form": m.dosage_form,
        "status": m.status.value,
        "codes": [c.code for c in m.codes],
        "verifiedOn": m.verified_on.isoformat() if m.verified_on else None,
        "verifiedBy": m.verified_by,
        "lookAlikeIds": [other for other, _ in pairs.get(m.id, [])],
        "updatedAt": iso_utc(m.updated_at),
    }


def info(m: Medicine, language: str) -> dict:
    """Explanation in `language`, falling back to English field by field.

    Per field, not per record: a half-translated record still shows what exists.
    """
    by_lang = {t.language: t for t in m.texts}
    wanted, fallback = by_lang.get(language), by_lang.get(FALLBACK_LANGUAGE)
    out = {}
    for column, key in TEXT_FIELDS.items():
        lines = _lines(getattr(wanted, column, "")) if wanted else []
        out[key] = lines or (_lines(getattr(fallback, column, "")) if fallback else [])
    return out


def translated(m: Medicine, language: str, fields: tuple[str, ...] | None = None) -> bool:
    """True if every English section (or just `fields`, JSON keys) also has text in `language`.

    Read aloud uses it to pick a voice: a Tagalog voice must not read English fallback text.
    """
    if language == FALLBACK_LANGUAGE:
        return True
    by_lang = {t.language: t for t in m.texts}
    wanted, english = by_lang.get(language), by_lang.get(FALLBACK_LANGUAGE)
    for column, key in TEXT_FIELDS.items():
        if fields is not None and key not in fields:
            continue
        if english is not None and _lines(getattr(english, column, "")) and not (wanted and _lines(getattr(wanted, column, ""))):
            return False
    return True


def detail(db: Session, m: Medicine, language: str) -> dict:
    pairs = look_alike_map(db)
    others = pairs.get(m.id, [])
    kinds = dict(others)
    look_alikes = db.scalars(select(Medicine).where(Medicine.id.in_(kinds))).all() if others else []
    return {
        **summary(m, pairs),
        # Dosage form from the medical word list ("Tablet" -> "Tableta" in Filipino). Names and
        # strengths are never translated.
        "form": glossary.term(m.dosage_form, language),
        "info": info(m, language),
        # Only what the warning needs; the other medicine may still be a draft.
        "lookAlikes": [
            {"id": o.id, "name": o.display_name, "strength": o.strength, "form": glossary.term(o.dosage_form, language), "kind": kinds[o.id]}
            for o in look_alikes
        ],
    }


# ---------- Queries ----------


def search(db: Session, q: str = "", verified_only: bool = True) -> list[Medicine]:
    stmt = _base_query().order_by(Medicine.generic_name, Medicine.strength)
    if verified_only:
        stmt = stmt.where(Medicine.status == MedicineStatus.verified)
    return list(db.scalars(_name_filter(stmt, q)))


KIOSK_RESULTS = 50  # a nurse narrows a longer list by typing more


def samples_on_kiosk() -> bool:
    """KIOSK_SHOW_SAMPLES=1 in backend/.env: demos only. Off by default, so a kiosk in a ward never
    shows unverified text."""
    return os.getenv("KIOSK_SHOW_SAMPLES", "0") == "1"


def _on_kiosk():
    """Condition: verified, or (in a demo) an FDA sample. Other drafts stay hidden."""
    verified = Medicine.status == MedicineStatus.verified
    return or_(verified, Medicine.id.in_(select(FdaSample.medicine_id))) if samples_on_kiosk() else verified


def kiosk_search(db: Session, q: str) -> list[Medicine]:
    """For the Search screen: verified first, then names that start with `q`. Scanning, label
    reading, voice, Ask and read aloud use search() / get() instead: verified records only."""
    starts = f"{q.strip()}%"
    stmt = _name_filter(_base_query().where(_on_kiosk()), q).order_by(
        Medicine.status != MedicineStatus.verified,
        ~or_(Medicine.generic_name.ilike(starts), func.coalesce(Medicine.brand_name, "").ilike(starts)),
        Medicine.generic_name, Medicine.strength, Medicine.id,
    )
    return list(db.scalars(stmt.limit(KIOSK_RESULTS)))


def kiosk_get(db: Session, medicine_id: int) -> Medicine | None:
    return db.scalar(_base_query().where(Medicine.id == medicine_id, _on_kiosk()))


def _name_filter(stmt, q: str):
    q = q.strip()
    if not q:
        return stmt
    like = f"%{q}%"  # SQLite LIKE is case-insensitive for ASCII, so "HYDR" finds "hydrOXYzine"
    return stmt.where(
        or_(Medicine.display_name.ilike(like), Medicine.generic_name.ilike(like), Medicine.brand_name.ilike(like))
    )


def admin_page(db: Session, q: str, page: int, size: int) -> tuple[list[Medicine], int]:
    """(one page of records, drafts included; how many match in all). The admin list can hold
    thousands of records, so it is never loaded whole."""
    total = db.scalar(_name_filter(select(func.count(Medicine.id)), q))
    stmt = _name_filter(_base_query(), q).order_by(
        Medicine.status != MedicineStatus.verified,  # false sorts first: verified, then drafts
        Medicine.generic_name, Medicine.strength, Medicine.id,
    )
    return list(db.scalars(stmt.limit(size).offset((page - 1) * size))), total


def get(db: Session, medicine_id: int, verified_only: bool = True) -> Medicine | None:
    m = db.scalar(_base_query().where(Medicine.id == medicine_id))
    if m is None or (verified_only and m.status != MedicineStatus.verified):
        return None
    return m


def normalise_code(code: str) -> str:
    # Scanners and people type barcodes with spaces/dashes ("480 1234 567890"); store digits only.
    return "".join(ch for ch in code if ch.isdigit())


def by_barcode(db: Session, code: str, verified_only: bool = True) -> Medicine | None:
    row = db.scalar(select(MedicineCode).where(MedicineCode.code == normalise_code(code)))
    return get(db, row.medicine_id, verified_only) if row else None


def gtin13_check_digit(first12: str) -> str:
    """Last digit of an EAN-13/GTIN-13 barcode.

    Weights alternate 1,3,1,3... from the left; the check digit tops the sum up to a multiple of 10.
    Lets us reject mistyped codes (one wrong digit always changes the check digit).
    """
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return str((10 - total % 10) % 10)


def is_valid_gtin13(code: str) -> bool:
    return len(code) == 13 and code.isdigit() and gtin13_check_digit(code[:12]) == code[12]
