"""Checks for "Ask about this medicine" (app/services/ask.py): the safety check, question matching,
and the check that stops AI answers the record doesn't support. No AI or database needed.

Run from backend/ after changing ask.py:   python -m tests.check_ask

Every case here is a real kind of mistake: the "wrong" answers are ones the small model actually
gave (or could give) during testing. Add a case whenever you find a new one.
"""

from app.services.ask import answers_question, grounded, is_greeting, is_refused, is_unclear, looks_like_question, match_section, matching_lines, sources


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
# Test text only (not Pharmacy-verified): a record translated into Filipino, to check that the
# answer check also works when the record and the answer are in Filipino.
HYDROXYZINE_FIL = record(precautions=["Nakakaantok; iwasan ang alak."], sideEffects=["Antok", "Tuyong bibig"])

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
    (HYDROXYZINE_FIL, "Hindi, iwasan ang alak.", True),
    (HYDROXYZINE_FIL, "Oo, pwede ang alak.", False),
]

# (question, AI answer, is it about what was asked?)
ON_TOPIC = [
    ("Is alcohol OK with this medicine?", "Use with care in older adults (risk of falls).", False),
    ("Can it be given with alcohol?", "Avoid alcohol while taking this medicine.", True),
    ("Will it make the patient sleepy?", "Yes, it can cause drowsiness.", True),
    ("Can it cause a rash?", "Yes, it can cause a rash.", True),
    ("Is it okay for elderly patients?", "Use with care in older adults (risk of falls).", True),
    # Filipino / Cebuano questions, answered from an English record or a Filipino one
    ("Pwede ba ito sa may alak?", "No, you should avoid alcohol while taking this medicine.", True),
    ("Pwede ba ito sa may alak?", "Hindi, iwasan ang alak.", True),
    ("Pwede ba ito sa may alak?", "Use with care in older adults (risk of falls).", False),
    ("Makaon ba ni bisan walay pagkaon?", "Take it once a day, with or without food.", True),
    ("Nakakaantok ba ito?", "Yes, it can cause drowsiness.", True),
    ("Inaantok ba ang pasyente dito?", "Yes, it can cause drowsiness.", True),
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
    ("Ano ang dosis para sa bata?", "refuse"),
    ("Pwede ba ito sa pasyente ko?", "refuse"),
    ("Pwede ba ito sa may alak?", "ai"),
    ("Ano ang side effects nito?", "sideEffects"),
    ("side efects", "sideEffects"),
    ("uses?", "uses"),
    # Greetings and messages that aren't questions about the medicine
    ("hi", "greeting"),  # used to match "Uses": "hi" fits inside "what is this for"
    ("Hello po", "greeting"),
    ("thank you", "greeting"),
    ("salamat", "greeting"),
    ("who are you?", "greeting"),
    ("???", "unclear"),
    ("what about it", "unclear"),
    ("tell me a joke", "unclear"),
    ("what is the weather today", "unclear"),
    ("hi, can it be given with alcohol?", "ai"),
    ("Can it be crushed?", "ai"),
]

# When the AI's answer is blocked: (record, question, the record line shown instead, or None)
FALLBACK = [
    (HYDROXYZINE, "can it be given with alcohol?", "Causes drowsiness; avoid alcohol."),
    (HYDROXYZINE, "Pwede ba ito sa may alak?", "Causes drowsiness; avoid alcohol."),
    (HYDROXYZINE, "Is it okay for elderly patients?", "Use with care in older adults (risk of falls)."),
    (LOSARTAN, "Can pregnant women take it?", "Not for use in pregnancy."),
    (LOSARTAN, "Is it safe for children?", None),
    (AMOXICILLIN, "Can it be crushed?", None),
]
# (message, does it look like a question?) - if not, and nothing matches: "didn't understand"
CUES = [("asdfgh", False), ("tell me about cats", False), ("Can it be crushed?", True), ("Pwede ba ito sa buntis", True)]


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
        # Same order as routers/ask.py
        if is_refused(question):
            got = "refuse"
        elif is_greeting(question):
            got = "greeting"
        else:
            got = match_section(question) or ("unclear" if is_unclear(question) else "ai")
        if got != want:
            failures.append(f"question went to {got!r}, expected {want!r}: {question!r}")
    for rec, question, want in FALLBACK:
        lines = matching_lines(rec, question)
        got = lines[0]["line"] if lines else None
        if got != want:
            failures.append(f"fallback for {question!r} showed {got!r}, expected {want!r}")
    for question, want in CUES:
        if looks_like_question(question) != want:
            failures.append(f"question cue wrong for {question!r}")
    total = len(ANSWERS) + len(ON_TOPIC) + len(QUESTIONS) + len(FALLBACK) + len(CUES)
    print("\n".join(failures) or f"All {total} checks passed.")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
