"""Words TamBot keeps the same across English, Filipino and Cebuano.

TamBot never machine-translates medicine text: each language's text is written by a person in
the admin panel, checked by a native speaker and Pharmacy, and stored in the database. This
module helps keep that text consistent:

1. Medicine names (generic and brand) are NEVER translated: "Paracetamol" stays "Paracetamol" in
   every language. The admin form refuses a Filipino/Cebuano text that drops or changes a name
   its English text has, and an Ask AI answer that misspells or translates a name is never
   shown. (Hiding names behind placeholders before the AI was tried and rejected: the small
   model mixed the placeholders up. See ai_answer in services/ask.py.)
2. A word list of common medical terms (tablet, after meals, side effects...) in all three
   languages, so every record says "pagkatapos kumain" for "after meals", not five variants.
   The admin form suggests it, the kiosk uses it for the dosage form ("Tableta"), and the AI is
   told it.

TODO(i18n): the Filipino and Cebuano words are drafts. A native speaker (and Pharmacy) must check
every line before real use; see "Rules for contributors" in the README.
"""

import re

from rapidfuzz import fuzz

# Common medicines in Philippine wards, generic and brand. Never translated. Each record's own
# names (and its look-alikes') are added to these automatically; add more as wards need them.
NEVER_TRANSLATE = (
    # generic
    "Paracetamol", "Ibuprofen", "Mefenamic Acid", "Aspirin", "Amoxicillin", "Co-Amoxiclav",
    "Cefalexin", "Cefuroxime", "Ceftriaxone", "Azithromycin", "Clarithromycin", "Ciprofloxacin",
    "Metronidazole", "Cotrimoxazole", "Losartan", "Amlodipine", "Metoprolol", "Captopril",
    "Hydralazine", "Furosemide", "Metformin", "Gliclazide", "Insulin", "Atorvastatin",
    "Simvastatin", "Clopidogrel", "Omeprazole", "Pantoprazole", "Ranitidine", "Loperamide",
    "Salbutamol", "Prednisone", "Prednisolone", "Hydrocortisone", "Dexamethasone", "Cetirizine",
    "Loratadine", "Diphenhydramine", "Hydroxyzine", "Ambroxol", "Carbocisteine", "Ascorbic Acid",
    "Ferrous Sulfate", "Folic Acid", "Oral Rehydration Salts", "Tramadol", "Morphine", "Heparin",
    "Penicillin", "Warfarin",
    # brand
    "Biogesic", "Calpol", "Tempra", "Alaxan", "Medicol", "Advil", "Dolfenal", "Ponstan",
    "Amoxil", "Augmentin", "Neozep", "Bioflu", "Decolgen", "Solmux", "Mucosolvan", "Ventolin",
    "Kremil-S", "Diatabs", "Imodium", "Cozaar", "Norvasc", "Glucophage", "Lipitor", "Plavix",
    "Losec", "Zyrtec", "Claritin", "Benadryl", "Ceelin", "Enervon", "Myra", "Flagyl",
)

# (English, Filipino, Cebuano). Longer phrases first is not needed: matching is per phrase.
MEDICAL_TERMS = (
    # dosage forms (also shown on the kiosk's dose chip, e.g. "500 mg · Tableta")
    ("tablet", "tableta", "tableta"),
    ("capsule", "kapsula", "kapsula"),
    ("syrup", "syrup", "syrup"),
    ("suspension", "suspensyon", "suspensyon"),
    ("injection", "iniksyon", "indyeksyon"),
    ("drops", "patak", "tulo"),
    ("cream", "cream", "cream"),
    ("ointment", "pamahid", "pahid"),
    ("inhaler", "inhaler", "inhaler"),
    # when and how to take
    ("after meals", "pagkatapos kumain", "human sa pagkaon"),
    ("before meals", "bago kumain", "sa dili pa mokaon"),
    ("with food", "kasabay ng pagkain", "uban sa pagkaon"),
    ("without food", "walang kasabay na pagkain", "walay uban nga pagkaon"),
    ("on an empty stomach", "nang walang laman ang tiyan", "nga walay sulod ang tiyan"),
    ("once a day", "isang beses sa isang araw", "kausa sa usa ka adlaw"),
    ("twice a day", "dalawang beses sa isang araw", "kaduha sa usa ka adlaw"),
    ("three times a day", "tatlong beses sa isang araw", "katulo sa usa ka adlaw"),
    ("at bedtime", "bago matulog", "sa dili pa matulog"),
    ("in the morning", "sa umaga", "sa buntag"),
    ("with water", "may kasamang tubig", "uban sa tubig"),
    # record words
    ("side effects", "mga side effect", "mga side effect"),
    ("precautions", "mga pag-iingat", "mga pag-amping"),
    ("dosage", "dosis", "dosis"),
    ("dose", "dosis", "dosis"),
    ("doctor", "doktor", "doktor"),
    ("pharmacy", "parmasya", "parmasya"),
    ("prescription", "reseta", "reseta"),
    # body and symptoms (kept in step with LOCAL_WORDS in services/ask.py)
    ("blood pressure", "presyon ng dugo", "presyon sa dugo"),
    ("blood sugar", "asukal sa dugo", "asukal sa dugo"),
    ("dizziness", "pagkahilo", "pagkalipong"),
    ("drowsiness", "pagkaantok", "pagkakatulogon"),
    ("headache", "sakit ng ulo", "sakit sa ulo"),
    ("nausea", "pagduduwal", "kasukaon"),
    ("vomiting", "pagsusuka", "pagsuka"),
    ("diarrhea", "pagtatae", "kalibanga"),
    ("itching", "pangangati", "katol"),
    ("pregnancy", "pagbubuntis", "pagmabdos"),
    ("breastfeeding", "pagpapasuso", "pagpasuso"),
)

LANG_COLUMN = {"en": 0, "fil": 1, "ceb": 2}


def _words(phrase: str) -> str:
    """Regex for a phrase: spaces flexible, plural "s" allowed ("tablets", "Side  Effects")."""
    return r"\s+".join(re.escape(w) for w in phrase.split()) + "s?"


def _whole(inner: str) -> re.Pattern:
    """Whole words only (not "Paracetamol" inside "Paracetamolic"), any case."""
    return re.compile(rf"(?<![\w-])(?:{inner})(?![\w-])", re.IGNORECASE)


def _pattern(phrase: str) -> re.Pattern:
    return _whole(_words(phrase))


# ---------- 1. Names ----------


def names_for(d: dict) -> list[str]:
    """Names to keep for one medicine (catalog.detail output): its own, its look-alikes', and the
    fixed list. Longest first, so "Mefenamic Acid" is protected before a shorter name inside it."""
    own = [d.get("name"), d.get("generic"), d.get("brand")] + [o["name"] for o in d.get("lookAlikes", [])]
    unique = {n.strip().lower(): n.strip() for n in (*NEVER_TRANSLATE, *own) if n and n.strip()}
    return sorted(unique.values(), key=len, reverse=True)


def names_in(text: str, names: list[str]) -> list[str]:
    """The names that appear in `text`, written as `text` writes them."""
    found = []
    for name in names:
        m = _pattern(name).search(text)
        if m and m.group(0).lower() not in (f.lower() for f in found):
            found.append(m.group(0))
    return found


def missing_names(english: str, translated: str, names: list[str]) -> list[str]:
    """Names the English text has that the translation lacks (dropped or translated)."""
    return [n for n in names_in(english, names) if not _pattern(n).search(translated)]


# A word this close to a name but not the same is a misspelled or translated name.
NAME_LOOKALIKE = 85  # rapidfuzz ratio, 0-100


def changed_names(text: str, names: list[str]) -> list[str]:
    """Words in `text` that are almost a medicine name but not spelled exactly like it:
    "Parasetamol" or "Biyogesik" (returned), while "Paracetamol" or "PARACETAMOL" are fine."""
    words = re.findall(r"[\w-]+", text)
    # Look-alike medicines have close names on purpose (predniSONE / prednisoLONE): a word that
    # IS one of the names, spelled right, is never "changed".
    exact = {n.lower() for n in names}
    changed = []
    for name in names:
        size = len(name.split())
        for i in range(len(words) - size + 1):
            said = " ".join(words[i:i + size])
            if said.lower() not in exact and len(said) >= 5 and fuzz.ratio(said.lower(), name.lower()) >= NAME_LOOKALIKE:
                changed.append(said)
    return changed


# ---------- 2. Medical word list ----------


def term(value: str, language: str) -> str:
    """A whole value from the word list in `language`: term("Tablet", "fil") -> "Tableta".
    Anything not in the list (e.g. "Film-coated tablet") is returned unchanged."""
    if language == "en" or language not in LANG_COLUMN:
        return value
    for row in MEDICAL_TERMS:
        if value.strip().lower() == row[0]:
            word = row[LANG_COLUMN[language]]
            return word[:1].upper() + word[1:] if value[:1].isupper() else word
    return value


def terms_in(english: str) -> list[tuple[str, str, str]]:
    """Word-list rows whose English term appears in `english`."""
    return [row for row in MEDICAL_TERMS if _pattern(row[0]).search(english)]


def missing_terms(english: str, translated: str, language: str) -> list[tuple[str, str]]:
    """(English term, word-list translation) pairs the English text uses but the translation
    doesn't: a hint to use the agreed word, not an error (the sentence may say it another way)."""
    col = LANG_COLUMN[language]
    return [(row[0], row[col]) for row in terms_in(english) if not _pattern(row[col]).search(translated)]


def term_hint(texts: list[str], language: str) -> str:
    """The word-list entries found in `texts`, for the AI prompt: "tablet = tableta; ..." """
    if language == "en":
        return ""
    col = LANG_COLUMN[language]
    found = {row for text in texts for row in MEDICAL_TERMS if _pattern(row[0]).search(text) or _pattern(row[col]).search(text)}
    return "; ".join(f"{row[0]} = {row[col]}" for row in MEDICAL_TERMS if row in found)
