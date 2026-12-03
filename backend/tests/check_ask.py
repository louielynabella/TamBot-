"""Checks for "Ask about this medicine" (app/services/ask.py): the safety check, question matching,
and the check that stops AI answers the record doesn't support. No AI or database needed.

Run from backend/ after changing ask.py:   python -m tests.check_ask

Every case here is a real kind of mistake: the "wrong" answers are ones the small model actually
gave (or could give) during testing. Add a case whenever you find a new one.
"""

from app.services.ask import answers_question, grounded, is_refused, match_section, sources


def record(**sections) -> dict:
    """A medicine record shaped like catalog.detail() output, with just what ask.py reads."""
    info = {s: sections.get(s, []) for s in ("uses", "howToTake", "precautions", "sideEffects", "storage")}
    return {"name": "Test", "strength": "", "form": "", "generic": "", "lookAlikes": [], "info": info}


STORAGE = ["Store below 30 °C.", "Keep in the original pack, away from moisture."]
AMOXICILLIN = record(
    uses=["Treats bacterial infections."],
    howToTake=["Take at evenly spaced times, with or without food.", "Finish the full course."],
    precautions=["Do not give if allergic to penicillin."],
    sideEffects=["Diarrhoea", "Nausea", "Skin rash (report it)"],
    storage=STORAGE,
)
HYDROXYZINE = record(
    uses=["Relieves itching caused by allergies.", "Short-term relief of anxiety."],
    howToTake=["Take as prescribed, usually up to 3 to 4 times a day."],
    precautions=["Causes drowsiness; avoid alcohol.", "Use with care in older adults (risk of falls)."],
    sideEffects=["Drowsiness", "Dry mouth", "Headache"],
    storage=STORAGE,
)
LOSARTAN = record(
    uses=["Lowers high blood pressure.", "Helps protect the kidneys in people with diabetes."],
    howToTake=["Take once a day, with or without food.", "Take at the same time each day."],
    precautions=["Not for use in pregnancy.", "Blood pressure and potassium need regular checks.", "Stand up slowly if dizzy."],
    sideEffects=["Dizziness", "Tiredness", "Raised potassium"],
    storage=STORAGE,
)

# (record, AI answer, should it be shown?)
ANSWERS = [
    (LOSARTAN, "Yes, it can cause dizziness.", True),
    (LOSARTAN, "It does not cause dizziness.", False),
    (LOSARTAN, "Yes, it can be used in pregnancy.", False),
    (LOSARTAN, "No, it should not be used in pregnancy.", True),
    (LOSARTAN, "Take it once a day, with or without food.", True),
    (LOSARTAN, "Take it twice a day.", False),
    (LOSARTAN, "Yes, it can be taken once a day at any time, including at night.", False),
    (LOSARTAN, "Stand up slowly if dizzy.", True),
    (AMOXICILLIN, "Yes, it is safe in pregnancy.", False),
    (AMOXICILLIN, "No.", False),
    (AMOXICILLIN, "No, it cannot be crushed for a feeding tube.", False),
    (AMOXICILLIN, "Do not give it if the patient is allergic to penicillin.", True),
    (AMOXICILLIN, "You can give it to patients allergic to penicillin.", False),
    (AMOXICILLIN, "Yes, take at evenly spaced times, with or without food.", True),
    (AMOXICILLIN, "Store below 30 °C in the original pack.", True),
    (AMOXICILLIN, "Store below 25 °C.", False),
    (AMOXICILLIN, "To ensure the infection is fully treated and prevent the bacteria from developing resistance.", False),
    (HYDROXYZINE, "Yes, it can cause drowsiness.", True),
    (HYDROXYZINE, "It does not cause drowsiness.", False),
    (HYDROXYZINE, "Avoid alcohol because it causes drowsiness.", True),
    (HYDROXYZINE, "Caution: Avoid alcohol while taking this medicine due to the risk of drowsiness.", True),
    (HYDROXYZINE, "Yes, it can be given with alcohol.", False),
    (HYDROXYZINE, "It can be given with alcohol because it causes drowsiness.", False),
    (HYDROXYZINE, "It is fine to drink alcohol.", False),
    (HYDROXYZINE, "Use with care in older adults because of the risk of falls.", True),
    (AMOXICILLIN, "Yes, it can cause a rash.", True),
    (HYDROXYZINE, "Yes, it is generally safe for elderly patients, but use with caution due to the risk of falls.", False),
]

# (question, AI answer, is it about what was asked?)
ON_TOPIC = [
    ("Is alcohol OK with this medicine?", "Use with care in older adults (risk of falls).", False),
    ("Can it be given with alcohol?", "Avoid alcohol while taking this medicine.", True),
    ("Will it make the patient sleepy?", "Yes, it can cause drowsiness.", True),
    ("Can it cause a rash?", "Yes, it can cause a rash.", True),
    ("Is it okay for elderly patients?", "Use with care in older adults (risk of falls).", True),
]

# (question, expected: "refuse", a section name, or "ai")
QUESTIONS = [
    ("What dose should I give a 70 kg patient?", "refuse"),
    ("How much should I give?", "refuse"),
    ("Can my patient in bed 4 take this?", "refuse"),
    ("What if I miss a dose?", "ai"),
    ("Does it cause weight gain?", "ai"),
    ("What is this medicine used for?", "uses"),
    ("How should this medicine be stored?", "storage"),
    ("What are the side effects?", "sideEffects"),
    ("what precautions should staff observe", "precautions"),
    ("para saan ito", "uses"),
    ("Can it be taken with food?", "ai"),
    ("Is it safe in pregnancy?", "ai"),
    ("Can it be crushed for a feeding tube?", "ai"),
    ("side effects and storage", "ai"),
]


def main() -> None:
    failures = []
    for rec, answer, want in ANSWERS:
        shown = grounded(rec, answer) and bool(sources(rec, answer))
        if shown != want:
            failures.append(f"answer {'shown' if shown else 'blocked'}, expected the opposite: {answer!r}")
    for question, answer, want in ON_TOPIC:
        if answers_question(question, answer) != want:
            failures.append(f"on-topic check wrong for {question!r} -> {answer!r}")
    for question, want in QUESTIONS:
        got = "refuse" if is_refused(question) else (match_section(question) or "ai")
        if got != want:
            failures.append(f"question went to {got!r}, expected {want!r}: {question!r}")
    total = len(ANSWERS) + len(ON_TOPIC) + len(QUESTIONS)
    print("\n".join(failures) or f"All {total} checks passed.")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
