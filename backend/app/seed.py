"""Fill the database with sample medicines for development and demos.

    python -m app.seed           # only if there are no medicines yet
    python -m app.seed --reset   # wipe medicine tables and re-seed

SAMPLE DATA: short, general descriptions written for testing the kiosk. They are NOT
pharmacy-verified clinical content; Pharmacy must review real records before use.
Barcodes are made up (Philippine "480" prefix) but have valid check digits.
"""

import argparse
from datetime import date

from sqlalchemy import delete, func, select

from . import models  # noqa: F401  (registers tables)
from .catalog import gtin13_check_digit
from .database import Base, SessionLocal, engine
from .models import LookAlikeKind, LookAlikePair, Medicine, MedicineCode, MedicineStatus, MedicineText

VERIFIED_BY = "Pharmacy (sample data)"
VERIFIED_ON = date(2026, 11, 12)
STORE_DRY = "Store below 30 °C.\nKeep in the original pack, away from moisture."


def code(item: int) -> str:
    """Made-up GTIN-13: 480 (Philippines) + 1234 (fake company) + 5-digit item + check digit."""
    first12 = f"4801234{item:05d}"
    return first12 + gtin13_check_digit(first12)


# key, display, generic, strength, form, codes, verified, English text (uses, how, precautions, side effects)
MEDICINES = [
    ("losartan", "Losartan", "losartan", "50 mg", "Tablet", [code(1), code(2)], True,
     "Lowers high blood pressure.\nHelps protect the kidneys in people with diabetes.",
     "Take once a day, with or without food.\nTake at the same time each day.",
     "Not for use in pregnancy.\nBlood pressure and potassium need regular checks.\nStand up slowly if dizzy.",
     "Dizziness\nTiredness\nRaised potassium"),
    ("prednisone", "predniSONE", "prednisone", "5 mg", "Tablet", [code(3)], True,
     "Reduces inflammation and swelling.\nCalms an overactive immune system (e.g. asthma, allergies).",
     "Take in the morning with food.\nFollow the schedule exactly; the dose is often lowered step by step.",
     # These three lines come from the medicine-detail mockup (design/10).
     "Give with food.\nDo not stop suddenly after long-term use.\nMay raise blood sugar.",
     "Raised blood sugar\nTrouble sleeping\nIncreased appetite\nMood changes"),
    ("prednisolone", "prednisoLONE", "prednisolone", "5 mg", "Tablet", [code(4)], True,
     "Reduces inflammation and swelling.\nTreats flare-ups of asthma and other inflammatory conditions.",
     "Take in the morning with food.\nFollow the schedule exactly.",
     "Do not stop suddenly after long-term use.\nMay raise blood sugar.",
     "Raised blood sugar\nTrouble sleeping\nStomach upset"),
    ("hydroxyzine", "hydrOXYzine", "hydroxyzine", "25 mg", "Tablet", [code(5)], True,
     "Relieves itching caused by allergies.\nShort-term relief of anxiety.",
     "Take as prescribed, usually up to 3 to 4 times a day.",
     "Causes drowsiness; avoid alcohol.\nUse with care in older adults (risk of falls).",
     "Drowsiness\nDry mouth\nHeadache"),
    ("hydralazine", "hydrALAzine", "hydralazine", "25 mg", "Tablet", [code(6)], True,
     "Lowers high blood pressure by relaxing blood vessels.",
     "Take at regular times, with food.",
     "Blood pressure and pulse need regular checks.\nReport joint pain, fever or rash.",
     "Headache\nFast heartbeat\nFlushing"),
    ("metformin", "metFORMIN", "metformin", "500 mg", "Tablet", [code(7)], True,
     "Lowers blood sugar in type 2 diabetes.",
     "Take with or right after meals.",
     "Kidney function needs regular checks.\nMay need to be paused before surgery or scans with contrast dye.",
     "Upset stomach\nDiarrhoea\nMetallic taste"),
    ("metronidazole", "metroNIDAZOLE", "metronidazole", "500 mg", "Tablet", [code(8)], True,
     "Treats certain bacterial and parasitic infections.",
     "Take with or after food.\nFinish the full course.",
     "No alcohol during treatment and for 48 hours after.",
     "Nausea\nMetallic taste\nDark urine"),
    ("paracetamol", "Paracetamol", "paracetamol", "500 mg", "Tablet", [code(9)], True,
     "Relieves mild to moderate pain.\nLowers fever.",
     "Take every 4 to 6 hours if needed.",
     "Adults: no more than 4 g (8 tablets of 500 mg) in 24 hours.\n"
     "Check other medicines for paracetamol to avoid a double dose.\nUse with care in liver disease.",
     "Rare at normal doses"),
    ("amoxicillin", "Amoxicillin", "amoxicillin", "500 mg", "Capsule", [code(10)], True,
     "Treats bacterial infections.",
     "Take at evenly spaced times, with or without food.\nFinish the full course.",
     "Do not give if allergic to penicillin.",
     "Diarrhoea\nNausea\nSkin rash (report it)"),
    ("amlodipine", "amLODIPine", "amlodipine", "5 mg", "Tablet", [code(11)], True,
     "Lowers high blood pressure.\nPrevents chest pain (angina).",
     "Take once a day, at the same time each day.",
     "Ankle swelling can happen; report it if severe.",
     "Ankle swelling\nFlushing\nHeadache"),
    # Draft: shows in admin only, never on the kiosk, until Pharmacy verifies it.
    ("cetirizine", "Cetirizine", "cetirizine", "10 mg", "Tablet", [], False,
     "Relieves allergy symptoms such as sneezing and itchy eyes.",
     "Take once a day.",
     "May cause drowsiness in some people.",
     "Drowsiness\nDry mouth"),
]

LOOK_ALIKES = [
    ("prednisone", "prednisolone", LookAlikeKind.both),
    ("hydroxyzine", "hydralazine", LookAlikeKind.both),
    ("metformin", "metronidazole", LookAlikeKind.look),
]


def seed(reset: bool) -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.scalar(select(func.count(Medicine.id)))
        if existing and not reset:
            print(f"{existing} medicines already in the database. Use --reset to replace them.")
            return
        if reset:
            # Children first, so this also works if foreign keys are off.
            for table in (LookAlikePair, MedicineCode, MedicineText, Medicine):
                db.execute(delete(table))

        by_key = {}
        for key, display, generic, strength, form, codes, verified, uses, how, precautions, side in MEDICINES:
            m = Medicine(
                display_name=display,
                generic_name=generic,
                strength=strength,
                dosage_form=form,
                status=MedicineStatus.verified if verified else MedicineStatus.draft,
                verified_on=VERIFIED_ON if verified else None,
                verified_by=VERIFIED_BY if verified else None,
                codes=[MedicineCode(code=c) for c in codes],
                # English only: Filipino/Cebuano must come from native speakers, checked by Pharmacy.
                texts=[MedicineText(language="en", uses=uses, how_to_take=how, precautions=precautions,
                                    side_effects=side, storage=STORE_DRY)],
            )
            db.add(m)
            by_key[key] = m
        db.flush()  # assigns ids, needed for the pairs below

        for a, b, kind in LOOK_ALIKES:
            low, high = sorted((by_key[a].id, by_key[b].id))  # pairs are stored smaller id first
            db.add(LookAlikePair(medicine_a_id=low, medicine_b_id=high, kind=kind))
        db.commit()
        print(f"Seeded {len(MEDICINES)} medicines and {len(LOOK_ALIKES)} look-alike pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed TamBot with sample medicines.")
    parser.add_argument("--reset", action="store_true", help="delete existing medicines first")
    seed(parser.parse_args().reset)
