"""Checks for app/glossary.py: medicine names never change, and the word list is applied.
No database or AI needed.

Run from backend/ after changing glossary.py:   python -m tests.check_glossary
"""

from app.glossary import changed_names, missing_names, missing_terms, names_for, term

RECORD = {"name": "predniSONE", "generic": "prednisone", "brand": None, "lookAlikes": [{"name": "prednisoLONE"}]}
NAMES = names_for(RECORD)

failures = []


def check(label: str, got, expected) -> None:
    if got != expected:
        failures.append(f"{label}\n    expected {expected!r}\n    got      {got!r}")


# 1. A translation that drops or translates a name is caught (admin form, on save).
EN = "Do not take with Ibuprofen or Biogesic."
check("names kept", missing_names(EN, "Huwag inumin kasabay ng Ibuprofen o Biogesic.", NAMES), [])
check("name translated", missing_names(EN, "Huwag inumin kasabay ng Ibuprofeno o Biogesic.", NAMES), ["Ibuprofen"])
check("name dropped", missing_names(EN, "Huwag inumin kasabay ng ibang gamot.", NAMES), ["Ibuprofen", "Biogesic"])
check("record's own name", missing_names("predniSONE lowers swelling.", "Binabawasan nito ang pamamaga.", NAMES), ["predniSONE"])
check("other case is the same name", missing_names("Take Paracetamol.", "Inumin ang PARACETAMOL.", NAMES), [])
check("whole words only", missing_names("Paracetamolic acid", "x", NAMES), [])

# 2. An AI answer that respells a name is caught (Ask, before it is shown).
check("respelled generic", changed_names("Huwag inumin kasabay ng Parasetamol.", NAMES), ["Parasetamol"])
check("respelled brand", changed_names("Huwag inumin kasabay ng Biyogesic.", NAMES), ["Biyogesic"])
check("correct names pass", changed_names("Do not take with Paracetamol or Biogesic.", NAMES), [])
# Look-alikes have close names on purpose: the other one, spelled right, is not a mistake.
check("look-alike name passes", changed_names("Do not confuse predniSONE with prednisoLONE.", NAMES), [])
check("ordinary words pass", changed_names("Take after meals with water; may cause dizziness.", NAMES), [])

# 3. Word list: dosage forms on the kiosk, hints for translators.
check("Tablet in Filipino", term("Tablet", "fil"), "Tableta")
check("capsule in Cebuano", term("capsule", "ceb"), "kapsula")
check("English unchanged", term("Tablet", "en"), "Tablet")
check("not in the list", term("Film-coated tablet", "fil"), "Film-coated tablet")
check("term missing", missing_terms("Take after meals.", "Inumin pagkatapos ng hapunan.", "fil"), [("after meals", "pagkatapos kumain")])
check("term used", missing_terms("Take after meals.", "Inumin pagkatapos kumain.", "fil"), [])
check("plural matches", missing_terms("Side effects", "Mga side effect", "fil"), [])

if failures:
    print(f"{len(failures)} check(s) FAILED:\n")
    print("\n".join(failures))
    raise SystemExit(1)
print("All glossary checks passed.")
