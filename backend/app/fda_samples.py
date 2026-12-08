"""Copy products from the FDA list into Medicine records, as DRAFT samples for testing.

    python -m app.fda_samples                # top up to 10,000 sample records
    python -m app.fda_samples --count 500    # another number
    python -m app.fda_samples --remove       # delete the samples nobody has edited

Run `python -m app.seed` and `python -m app.fda_import` first. The samples stay drafts (admin
only) because the FDA list has no explanations or barcodes: Pharmacy must add those and verify.
"""

import argparse
import html
import re
from collections import defaultdict
from datetime import date

from sqlalchemy import delete, func, select

from .database import Base, SessionLocal, engine
from .models import FdaProduct, FdaSample, Medicine, MedicineStatus, utcnow

MEDICINE_CLASS = re.compile(r"prescription|\brx\b|over.the|\botc\b|remedy", re.I)  # leaves out supplements
VETERINARY = re.compile(r"\bvet\b|veterinary", re.I)
NO_BRAND = {"", "none", "unbranded", "n/a", "na", "-"}


def key(generic: str, strength: str, form: str) -> tuple[str, ...]:
    """Same product however it is spaced: "50mg" = "50 mg", "Film-Coated" = "Film Coated"."""
    return tuple(re.sub(r"[\s-]+", "", part.lower()) for part in (generic, strength, form))


def to_medicine(p: FdaProduct) -> Medicine | None:
    """A draft record, or None if the product is not a human medicine or is incomplete."""
    generic, brand, strength, form = (
        " ".join(html.unescape(v).split()) for v in (p.generic_name, p.brand_name, p.strength, p.dosage_form)
    )
    if not MEDICINE_CLASS.search(p.classification) or VETERINARY.search(f"{generic} {brand} {p.category}"):
        return None
    if not strength or not form:
        return None
    if max(len(generic), len(brand)) > 120 or max(len(strength), len(form)) > 60:  # the form's limits
        return None
    now = utcnow()
    return Medicine(
        display_name=generic, generic_name=generic.lower(), strength=strength, dosage_form=form,
        brand_name=None if brand.lower() in NO_BRAND else brand,
        status=MedicineStatus.draft,
        created_at=now, updated_at=now,  # equal until someone edits it (see remove)
    )


def add(count: int) -> None:
    with SessionLocal() as db:
        have = db.scalar(select(func.count()).select_from(FdaSample))
        taken = {key(*row) for row in db.execute(select(Medicine.generic_name, Medicine.strength, Medicine.dosage_form))}
        groups = defaultdict(list)
        for p in db.scalars(select(FdaProduct).order_by(FdaProduct.registration_number)):
            m = to_medicine(p)
            if m is not None:
                groups[key(m.generic_name, m.strength, m.dosage_form)].append((p, m))
        if not groups:
            raise SystemExit("The FDA list is not loaded. Run first: python -m app.fda_import")

        # One record per generic + strength + form (the admin form's own rule). The most widely
        # registered come first, as they are the likeliest to be used in a ward. Medicines whose
        # registrations have all lapsed come last: the list is a snapshot, so many were renewed.
        today = date.today()

        def current(p: FdaProduct) -> bool:
            return p.expires_on is not None and p.expires_on >= today

        def lapsed(k) -> bool:
            return not any(current(p) for p, _ in groups[k])

        ranked = sorted((k for k in groups if k not in taken), key=lambda k: (lapsed(k), -len(groups[k]), k))
        chosen = ranked[: max(0, count - have)]
        for k in chosen:
            # Prefer a currently registered product, then one with a brand name.
            p, m = max(groups[k], key=lambda x: (current(x[0]), bool(x[1].brand_name)))
            db.add(m)
            db.flush()  # gives the record its id
            db.add(FdaSample(medicine_id=m.id, registration_number=p.registration_number))
        db.commit()
        print(f"Added {len(chosen)} draft samples ({have + len(chosen)} in total).")


def remove() -> None:
    with SessionLocal() as db:
        # Only untouched ones: a sample Pharmacy has edited or given a barcode is real work.
        ids = (
            select(Medicine.id)
            .join(FdaSample, FdaSample.medicine_id == Medicine.id)
            .where(Medicine.status == MedicineStatus.draft, Medicine.updated_at == Medicine.created_at)
        )
        removed = db.execute(
            delete(Medicine).where(Medicine.id.in_(ids)).execution_options(synchronize_session=False)
        ).rowcount
        db.commit()
        print(f"Removed {removed} samples. Edited ones were kept.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--count", type=int, default=10_000, help="how many samples to have in total")
    parser.add_argument("--remove", action="store_true", help="delete the samples nobody has edited")
    args = parser.parse_args()
    Base.metadata.create_all(bind=engine)
    remove() if args.remove else add(args.count)
