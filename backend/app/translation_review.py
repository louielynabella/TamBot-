"""A review sheet for the native speakers who check the Filipino and Cebuano medicine text.

    python -m app.translation_review                    # every verified medicine -> translation-review.csv
    python -m app.translation_review --limit 5          # the first 5 (by name)
    python -m app.translation_review --out review.csv   # another file name

Opens in Excel or Google Sheets: one row per medicine section, with the English, Filipino and
Cebuano text side by side, what the automatic checks found (names changed, word-list terms not
used), and empty columns for the reviewer's verdict and corrections. Fixes are then made in the
admin panel (Medicine records > Edit > Filipino / Cebuano tabs). Contains no patient data.
"""

import argparse
import csv
from pathlib import Path

from sqlalchemy import select

from . import catalog, glossary
from .database import SessionLocal
from .models import Medicine, MedicineStatus

SECTION_NAMES = {"uses": "Uses", "howToTake": "How to take", "precautions": "Precautions", "sideEffects": "Side effects", "storage": "Storage"}


def checks(english: str, translated: str, language: str, names: list[str]) -> str:
    """What the automatic checks found in one translated section, in plain words."""
    if not translated:
        return "Not translated yet (the kiosk shows English)" if english else ""
    found = [f"Name changed or missing: {n}" for n in glossary.missing_names(english, translated, names)]
    found += [f"Word list says {en} = {word}" for en, word in glossary.missing_terms(english, translated, language)]
    return "; ".join(found) or "OK"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("translation-review.csv"))
    parser.add_argument("--limit", type=int, help="only the first N medicines (by name)")
    args = parser.parse_args()

    with SessionLocal() as db:
        query = select(Medicine).where(Medicine.status == MedicineStatus.verified).order_by(Medicine.generic_name)
        medicines = db.scalars(query.limit(args.limit) if args.limit else query).all()
        rows = []
        for m in medicines:
            # The raw text per language (catalog.info would fill gaps with English).
            texts = {t.language: t for t in m.texts}
            d = catalog.detail(db, m, "en")
            names = glossary.names_for(d)
            for column, key in catalog.TEXT_FIELDS.items():
                en, fil, ceb = (getattr(texts[lang], column) if lang in texts else "" for lang in ("en", "fil", "ceb"))
                if not (en or fil or ceb):
                    continue
                rows.append({
                    "Medicine": f"{m.display_name} {m.strength} {m.dosage_form}",
                    "Section": SECTION_NAMES[key],
                    "English": en,
                    "Filipino": fil,
                    "Cebuano": ceb,
                    "Automatic check (Filipino)": checks(en, fil, "fil", names),
                    "Automatic check (Cebuano)": checks(en, ceb, "ceb", names),
                    "Filipino correct? (yes/no)": "",
                    "Filipino correction": "",
                    "Cebuano correct? (yes/no)": "",
                    "Cebuano correction": "",
                    "Reviewer": "",
                })

    if not rows:
        raise SystemExit("No verified medicines found. Add some in the admin panel (or run python -m app.seed).")
    # utf-8-sig: Excel then shows accented and special characters (°, ñ) correctly.
    with open(args.out, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows for {len(medicines)} medicines to {args.out.resolve()}")


if __name__ == "__main__":
    main()
