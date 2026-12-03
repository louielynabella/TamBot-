"""Questions about one medicine: "Ask about this medicine" on the kiosk.

Every answer comes from the medicine's verified record. A question goes through three steps:

1. Safety check (refuse): dose, patient-specific, diagnosis and prescribing questions get a fixed
   "not available in TamBot" answer. They never reach the AI, so it can't answer them.
2. Question matching (record): a short question that clearly asks for one section ("how is it
   stored?") gets that section's exact text. Instant, and it can't be wrong.
3. Local AI (ai): anything else goes to a small model running offline in Ollama, together with
   the medicine's record and strict rules to answer only from it.
4. Check (ai): the answer is shown only if what it says can be found in the record; otherwise
   the nurse is told the record doesn't answer the question. The record lines an answer is
   based on are shown under it, so staff can always check it against the verified text.

Nothing asked is saved.
"""

import json
import os
import re
import urllib.error
import urllib.request

from rapidfuzz import fuzz

SECTIONS = ("uses", "howToTake", "precautions", "sideEffects", "storage")

# ---------- 1. Safety check ----------

# Patient-specific or prescribing questions TamBot must not answer. Kept deliberately broad:
# a wrongly refused question costs a tap ("ask Pharmacy"); a wrongly answered dose could harm.
REFUSE_PATTERNS = [
    r"\bdos(e|es|age|ing)\b",
    r"\bhow (much|many) (mg|milligram|mcg|microgram|ml|millilit|tablet|tab|capsule|cap|pill|drop|unit|puff|sachet)",
    r"\bhow much\b.*\b(give|take|administer)\b",
    r"\bmg ?/ ?kg\b|\bper (kilo|kg)\b",
    r"\b\d+(\.\d+)? ?(kg|kgs|kilo|kilos|lbs?|pounds)\b",
    r"\b\d+ ?(years?|yrs?|months?|weeks?) old\b|\b\d+ ?(yo|y/o)\b",
    r"\bshould (i|we) (give|take|use|stop|increase|decrease|double)\b",
    r"\b(increase|decrease|double|halve|adjust|titrate)\b.*\b(tablet|mg)\b",
    r"\b(prescribe|prescribing|prescription for)\b",
    r"\bdiagnos",
    # A particular patient ("my patient", "bed 4", "Mr. Santos"), not patients in general
    r"\b(my|this|our) patient\b|\bbed ?\d+\b|\b(mr|mrs)\b\.?",
    r"\boverdos",
    # Filipino / Cebuano
    r"\bilang (mg|tableta|kapsula)\b|\bpila ka (mg|tableta|kapsula)\b",
    r"\b(gaano karami|pila kadaghan)\b",
]
_refuse = [re.compile(p, re.I) for p in REFUSE_PATTERNS]
# General questions that mention "dose" without asking for one; removed before the check.
_allowed = re.compile(r"\b(miss(ed)?|forg[eo]t(ten)?|skip(ped)?|late) (a |the |one )?dose\b", re.I)


def is_refused(question: str) -> bool:
    q = _allowed.sub(" ", question)
    return any(p.search(q) for p in _refuse)


# ---------- 2. Question matching ----------

# Phrases that ask for a whole section ("what are the precautions?"). Matched fuzzily, so voice
# slips and typos still match. Deliberately general: a question about one detail ("can it be
# crushed?", "is it safe in pregnancy?") goes to the AI, which can say the record doesn't cover
# it, instead of getting a section that never mentions it. English, then Filipino / Cebuano.
SECTION_PHRASES = {
    "uses": [
        "used for", "use for", "uses", "what is it for", "what is this for", "what does it do",
        "what does this do", "indication", "indications", "what does it treat", "purpose",
        "para saan", "para asa", "unsa ni", "gamit",
    ],
    "howToTake": [
        "how to take", "how do i take", "how is it taken", "how should it be taken", "how to give",
        "how do i give", "how is it given", "how should it be given", "administration",
        "paano inumin", "unsaon pag inom",
    ],
    "precautions": [
        "precaution", "precautions", "warnings", "contraindication", "contraindications",
        "pag iingat", "pag amping",
    ],
    "sideEffects": [
        "side effect", "side effects", "adverse effect", "adverse effects", "adverse reaction",
        "adverse reactions", "epekto",
    ],
    "storage": [
        "store", "stored", "storage", "how to keep", "where to keep",
        "itago", "tipigan",
    ],
}
MATCH_SCORE = 88  # rapidfuzz partial_ratio, 0-100
MAX_MATCH_WORDS = 9  # longer questions usually ask something more specific: let the AI read them


def _normalise(text: str) -> str:
    text = re.sub(r"[^a-z0-9\s]", " ", text.lower().replace("-", " "))
    return re.sub(r"\s+", " ", text).strip()


def match_section(question: str) -> str | None:
    """The one section a short, clear question asks for, or None (ambiguous, long, or unknown)."""
    q = _normalise(question)
    if not q or len(q.split()) > MAX_MATCH_WORDS:
        return None
    scores = {}
    for section, phrases in SECTION_PHRASES.items():
        best = max(fuzz.partial_ratio(p, q) if len(p) > 4 else (100 if re.search(rf"\b{p}\b", q) else 0) for p in phrases)
        if best >= MATCH_SCORE:
            scores[section] = best
    if len(scores) != 1:  # none, or the question mixes sections ("side effects and storage")
        return None
    return next(iter(scores))


# ---------- 3. Local AI (Ollama) ----------

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = "qwen2.5:1.5b"
NOT_IN_RECORD = "NOT_IN_RECORD"

SYSTEM_PROMPT = f"""You are TamBot, a medicine-information kiosk for hospital nurses.
Answer the nurse's question using ONLY the medicine record below. Rules:
- Use only facts written in the record. Never add facts, numbers or advice from anywhere else,
  even if you know them.
- If the record does not mention the topic of the question (for example pregnancy, children,
  crushing, alcohol, another medicine), reply with exactly {NOT_IN_RECORD} and nothing else.
  Never answer yes or no about something the record does not mention.
- Never give doses, patient-specific advice, a diagnosis or a prescription.
- Answer in one to three short, plain sentences. No lists, no headings, no greetings.
- Answer in {{language}}."""

LANGUAGE_NAMES = {"en": "English", "fil": "Filipino", "ceb": "Cebuano"}
SECTION_TITLES = {
    "uses": "Uses",
    "howToTake": "How to take",
    "precautions": "Precautions",
    "sideEffects": "Side effects",
    "storage": "Storage",
}


class AiUnavailable(Exception):
    """Ollama not running, or the model not downloaded. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def model_name() -> str:
    return os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)


def record_text(d: dict) -> str:
    """The medicine record (catalog.detail output) as plain text for the prompt."""
    # The look-alike warning is left out on purpose: it is already shown on the medicine page, and
    # a small model tends to repeat it as the answer to unrelated questions.
    lines = [f"Medicine: {d['name']} {d['strength']} {d['form']} (generic: {d['generic']})"]
    for key in SECTIONS:
        if d["info"][key]:
            lines.append(f"{SECTION_TITLES[key]}:")
            lines += [f"- {line}" for line in d["info"][key]]
    return "\n".join(lines)


def stream_answer(d: dict, question: str, language: str):
    """Yield the AI's answer in pieces as Ollama writes it. Yields NOT_IN_RECORD alone if the
    record doesn't answer the question. Raises AiUnavailable if Ollama can't be used."""
    body = {
        "model": model_name(),
        "stream": True,
        "keep_alive": "30m",  # keep the model in memory between questions (loading takes seconds)
        "options": {"temperature": 0, "num_predict": 160},  # 0: same question, same answer
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(language=LANGUAGE_NAMES.get(language, "English"))},
            {"role": "user", "content": f"MEDICINE RECORD:\n{record_text(d)}\n\nQUESTION: {question}"},
        ],
    }
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    try:
        resp = urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as err:
        raise AiUnavailable("ai_model_missing" if err.code == 404 else "ai_unavailable") from err
    except (urllib.error.URLError, OSError) as err:
        raise AiUnavailable("ai_unavailable") from err

    # Hold back the start of the answer until we know it isn't the NOT_IN_RECORD marker.
    held, released = "", False
    with resp:
        for raw in resp:
            chunk = json.loads(raw)
            if chunk.get("error"):
                raise AiUnavailable("ai_unavailable")
            piece = chunk.get("message", {}).get("content", "")
            if released:
                if piece:
                    yield piece
            else:
                held += piece
                start = held.lstrip()
                if start.startswith(NOT_IN_RECORD):
                    yield NOT_IN_RECORD
                    return
                if len(start) >= len(NOT_IN_RECORD) or not NOT_IN_RECORD.startswith(start):
                    released = True  # it's a real answer: send what we held, then stream
                    yield start
            if chunk.get("done"):
                break
    if not released:  # a very short reply: the marker cut off, or nothing at all
        start = held.strip()
        yield NOT_IN_RECORD if not start or NOT_IN_RECORD.startswith(start) else start


# ---------- 4. Check the AI's answer against the record ----------
# Small models sometimes answer from their own knowledge despite the rules ("Yes, it is safe in
# pregnancy" for a record that never mentions pregnancy). So an AI answer is shown only if
# nearly all of its meaningful words, and every number in it, appear in the record.

GROUNDED_SHARE = 0.8  # share of an answer's meaningful words that must be in the record
STOPWORDS = set(
    """a about after all also an and any are as at be been before being both but by can cannot
    could did do does doesn don dont during each either for from had has have how however if in
    into is it its just may might more most must no nor not now of on only or other our out over
    own same should so some such than that the their them then there these they this those to too
    under until up very was we were what when where which while who why will with without would
    yes you your record tambot medicine pharmacy nurse nurses staff please patient patients
    cause causes caused causing use used uses using take takes taken taking give gives given
    giving make makes help helps get gets need needs because due since therefore""".split()
)
# Words that make a sentence a "don't": "Avoid alcohol" and "Do not give with alcohol" both count,
# so "Yes, it can be given with alcohol" fails against the record line "avoid alcohol".
NEGATIONS = {
    "not", "no", "never", "cannot", "cant", "dont", "doesnt", "isnt", "shouldnt", "mustnt",
    "avoid", "avoided", "avoiding", "unsafe",
}


def _words(text: str) -> list[str]:
    return [w for w in _normalise(text).split() if len(w) > 2 and w not in STOPWORDS and not w.isdigit()]


def _same_word(word: str, record_word: str) -> bool:
    # "infection"/"infections", "bacteria"/"bacterial", "treated"/"treats": same stem
    return word == record_word or (len(word) >= 5 and word[:5] == record_word[:5]) or fuzz.ratio(word, record_word) >= 88


def grounded(d: dict, answer: str) -> bool:
    """True if `answer` only says things the medicine record says (see the note above)."""
    record = _normalise(record_text(d))
    if set(re.findall(r"\d+(?:\.\d+)?", answer)) - set(re.findall(r"\d+(?:\.\d+)?", record_text(d))):
        return False  # a number the record doesn't have
    record_words = set(record.split())
    words = _words(answer)
    if not words:
        return False  # a bare "Yes." or "No." says nothing checkable
    found = sum(1 for w in words if any(_same_word(w, r) for r in record_words))
    if found / len(words) < GROUNDED_SHARE:
        return False
    return _same_polarity(d, answer)


def _negated(text: str) -> bool:
    return bool(NEGATIONS & set(_normalise(text.replace("'", "")).split()))


def _same_polarity(d: dict, answer: str) -> bool:
    """Each sentence of the answer says yes/no the same way as the record line closest to it, so
    "It does not cause dizziness" fails against "Dizziness", and "It can be used in pregnancy"
    fails against "Not for use in pregnancy"."""
    # Record lines split into clauses: "Causes drowsiness; avoid alcohol" is two separate claims.
    clauses = [c for s in SECTIONS for line in d["info"][s] for c in line.split(";") if _words(c)]
    # Answer split the same way: sentences, then the parts joined by "because", "due to", ";" ...
    parts = re.split(r"(?<=[.!?;:])\s+|;|\b(?:because|due to|since|as it|while|which)\b", answer, flags=re.I)
    for sentence in parts:
        if not sentence or not _words(sentence):
            continue  # "Yes." on its own: the next sentence carries the meaning
        content = " ".join(_words(sentence))
        scores = [(fuzz.token_set_ratio(content, " ".join(_words(c))), c) for c in clauses]
        top = max((score for score, _ in scores), default=0)
        if top < SOURCE_SCORE:
            continue  # a filler part ("Caution:") that matches nothing; the word check covers it
        # A leading "Yes,"/"No," only answers the question; the rest of the sentence is the claim.
        claim = _negated(re.sub(r"^\s*(yes|no)\b[,.]?", "", sentence, flags=re.I))
        # Must agree with every clause that matches it best (on a tie, any disagreement blocks).
        if any(_negated(c) != claim for score, c in scores if score == top):
            return False
    return True


SOURCE_SCORE = 55  # how closely a record line must match the answer to be listed as its source


def sources(d: dict, answer: str, limit: int = 2) -> list[dict]:
    """The record lines an AI answer is most likely based on: [{section, line}], best first.
    Empty if no line matches well; the answer is then not shown. Compares meaningful words only,
    so "Yes, it can cause a rash" finds "Skin rash (report it)"."""
    content = " ".join(_words(answer))
    scored = [
        (fuzz.token_set_ratio(" ".join(_words(line)), content), section, line)
        for section in SECTIONS
        for line in d["info"][section]
    ]
    scored.sort(key=lambda row: row[0], reverse=True)
    return [{"section": s, "line": line} for score, s, line in scored[:limit] if content and score >= SOURCE_SCORE]


# Everyday words in questions -> the word medicine records use. Add pairs as nurses use new ones.
EVERYDAY_WORDS = {
    "sleepy": "drowsiness", "drowsy": "drowsiness", "sleep": "drowsiness",
    "dizzy": "dizziness", "elderly": "older", "seniors": "older", "old": "older",
    "itchy": "itching", "itch": "itching", "nauseous": "nausea", "tired": "tiredness",
    "fridge": "refrigerate", "hypertension": "blood",
}


def answers_question(question: str, answer: str) -> bool:
    """The answer talks about what was asked: it shares a meaningful word with the question.
    Stops on-record but off-topic answers ("Is alcohol OK?" -> "Use with care in older adults").
    A question with no meaningful words of its own ("what about it?") can't be checked: allowed."""
    asked = [EVERYDAY_WORDS.get(w, w) for w in _words(question)]
    said = _words(answer)
    return not asked or any(_same_word(q, a) for q in asked for a in said)
