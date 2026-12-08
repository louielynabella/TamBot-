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

from .. import glossary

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
    r"\bdosis\b",
    r"\b(pasyente ko|aking pasyente|akong pasyente|pasyente nako|pasyente namo)\b",
]
_refuse = [re.compile(p, re.I) for p in REFUSE_PATTERNS]
# General questions that mention "dose" without asking for one; removed before the check.
_allowed = re.compile(r"\b(miss(ed)?|forg[eo]t(ten)?|skip(ped)?|late) (a |the |one )?dose\b", re.I)


def is_refused(question: str) -> bool:
    q = _allowed.sub(" ", question)
    return any(p.search(q) for p in _refuse)


# ---------- 1b. Greetings and messages that aren't questions ----------

# A whole message that is only a greeting, thanks or goodbye (English, Filipino, Cebuano).
_greeting = re.compile(
    r"^(hi+|hello+|hey+|helo|yo|good (morning|afternoon|evening|day)|kumusta|kamusta|musta|"
    r"magandang (umaga|tanghali|hapon|gabi)|maayong (buntag|udto|hapon|gabii)|"
    r"thanks?( you)?|thank you( very much)?|ty|salamat|daghang salamat|maraming salamat|"
    r"ok(ay)?|okie|sige|bye|goodbye|paalam|test(ing)?)"
    r"( (po|tambot|bot|there|everyone|again|so much|kaayo|lang))*$"
)


# Questions about TamBot itself get the same "hello, ask me about this medicine" reply.
_about_tambot = re.compile(
    r"^(who are you|what are you|what can you do|what is your name|whats your name|help|"
    r"sino ka|ano ka|ano ang kaya mo|kinsa ka|unsa ka|unsa imong ngalan)\b"
)
# Subjects that are clearly not about a medicine. The small model sometimes answers these anyway
# (it told a joke), so they never reach it. Kept short and obvious: anything else goes to the AI.
_off_topic = re.compile(
    r"\b(jokes?|weather|president|news|songs?|sing|movies?|games?|basketball|football|lotto|"
    r"what time is it|date today|recipes?|biro|panahon|kanta|balita)\b"
)


def is_greeting(question: str) -> bool:
    q = _normalise(question)
    return bool(_greeting.match(q) or _about_tambot.match(q))


def is_unclear(question: str) -> bool:
    """Not a question about the medicine: no letters ("???"), no meaningful word ("what about it"),
    or an obviously different subject ("tell me a joke")."""
    q = _normalise(question)
    return not re.search(r"[a-z]{2}", q) or not _words(question) or bool(_off_topic.search(q))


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


def _phrase_score(phrase: str, q: str) -> float:
    """How well `phrase` appears in the question `q`, 0-100. Short phrases must be whole words, and
    a question shorter than the phrase can't contain it ("hi" is not "what is this for")."""
    if len(phrase) <= 4:
        return 100 if re.search(rf"\b{phrase}\b", q) else 0
    if len(q) < len(phrase) - 2:  # allows a typo or two ("side efects")
        return 0
    return fuzz.partial_ratio(phrase, q)


def match_section(question: str) -> str | None:
    """The one section a short, clear question asks for, or None (ambiguous, long, or unknown)."""
    q = _normalise(question)
    if not q or len(q.split()) > MAX_MATCH_WORDS:
        return None
    scores = {}
    for section, phrases in SECTION_PHRASES.items():
        best = max(_phrase_score(p, q) for p in phrases)
        if best >= MATCH_SCORE:
            scores[section] = best
    if len(scores) != 1:  # none, or the question mixes sections ("side effects and storage")
        return None
    return next(iter(scores))


# ---------- 3. Local AI (Ollama) ----------

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = "qwen2.5:1.5b"
NOT_IN_RECORD = "NOT_IN_RECORD"
OFF_TOPIC = "OFF_TOPIC"  # not a question about this medicine: another subject, or makes no sense
MARKERS = (NOT_IN_RECORD, OFF_TOPIC)

SYSTEM_PROMPT = f"""You are TamBot, a medicine-information kiosk for hospital nurses.
Answer the nurse's question using ONLY the medicine record below. Rules:
- Use only facts written in the record. Never add facts, numbers or advice from anywhere else,
  even if you know them.
- If the record does not mention the topic of the question (for example pregnancy, children,
  crushing, alcohol, another medicine), reply with exactly {NOT_IN_RECORD} and nothing else.
  Never answer yes or no about something the record does not mention.
- If the message is not a question about this medicine (small talk, another subject, or words
  that make no sense), reply with exactly {OFF_TOPIC} and nothing else.
- Never give doses, patient-specific advice, a diagnosis or a prescription.
- Answer in one to three short, plain sentences. No lists, no headings, no greetings.
- Never reply with only "Yes" or "No": after it, repeat the words of the record line that
  answers the question.
- The question may be in English, Filipino or Cebuano. Always answer in {{language}}, the language
  of the record.
- Never translate or respell medicine names: copy them exactly as the record writes them."""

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


def _glossary(question: str) -> str:
    """Meanings of the Filipino / Cebuano words in a question, added for the small model:
    "Nakakaantok ba ito?" -> " (nakakaantok means drowsiness)". Empty for English questions."""
    meanings = dict.fromkeys(f"{w} means {LOCAL_WORDS[w]}" for w in _words(question) if w in LOCAL_WORDS)
    return f" ({'; '.join(meanings)})" if meanings else ""


def ai_answer(d: dict, question: str, language: str) -> str:
    """The AI's whole answer, told the word list's term for each medical word it may need.
    Raises AiUnavailable. Medicine names are checked afterwards (names_kept), not hidden: tested
    with placeholders ([M1], [M2]) instead of names, the small model mixed them up and wrote
    "do not take with medicines that contain Biogesic" for a Paracetamol line."""
    record = record_text(d)
    terms = glossary.term_hint([record, question], language)
    return "".join(stream_answer(record, question, language, terms)).strip()


def names_kept(d: dict, answer: str) -> bool:
    """No medicine name in the answer is misspelled or translated ("Parasetamol", "Biyogesik")."""
    return not glossary.changed_names(answer, glossary.names_for(d))


def stream_answer(record: str, question: str, language: str, terms: str = ""):
    """Yield the AI's answer in pieces as Ollama writes it. `record` is record_text() output and
    `terms` the word-list entries to use (glossary.term_hint). Yields NOT_IN_RECORD alone if the
    record doesn't answer the question, OFF_TOPIC alone if it isn't a question about the medicine. Raises AiUnavailable if Ollama can't be used."""
    body = {
        "model": model_name(),
        "stream": True,
        "keep_alive": "30m",  # keep the model in memory between questions (loading takes seconds)
        "options": {"temperature": 0, "num_predict": 160},  # 0: same question, same answer
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(language=LANGUAGE_NAMES.get(language, "English"))},
            {"role": "user", "content": f"MEDICINE RECORD:\n{record}\n\nQUESTION: {question}{_glossary(question)}"
             # The agreed word for each medical term, so answers match the records' wording.
             + (f"\nUSE THESE WORDS: {terms}" if terms else "")},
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

    # Hold back the start of the answer until we know it isn't one of the MARKERS.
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
                marker = next((mk for mk in MARKERS if start.startswith(mk)), None)
                if marker:
                    yield marker
                    return
                if not any(mk.startswith(start) for mk in MARKERS):
                    released = True  # it's a real answer: send what we held, then stream
                    yield start
            if chunk.get("done"):
                break
    if not released:  # a very short reply: a marker cut off, or nothing at all
        start = held.strip()
        yield next((mk for mk in MARKERS if start and mk.startswith(start)), NOT_IN_RECORD if not start else start)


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
    giving make makes help helps get gets need needs because due since therefore
    says said say states stated mention mentions mentioned line lines"""
    # Filipino / Cebuano question and function words ("Pwede ba ito sa may alak?")
    """ ang ng mga sa na ay at ito iyan yan iyon ba po ho ko mo niya siya kami tayo ako ikaw ka
    kung kapag para pwede puwede pede maaari dapat lang din rin naman mayroon meron ano paano
    saan kailan bakit gamot hindi wala nga kini kana kadto ug og nimo nako mahimo pud usab naa
    unsa unsaon asa kanus ngano tambal dili""".split()
)
# Words that make a sentence a "don't": "Avoid alcohol" and "Do not give with alcohol" both count,
# so "Yes, it can be given with alcohol" fails against the record line "avoid alcohol".
NEGATIONS = {
    "not", "no", "never", "cannot", "cant", "dont", "doesnt", "isnt", "shouldnt", "mustnt",
    "avoid", "avoided", "avoiding", "unsafe",
    # Filipino / Cebuano
    "hindi", "huwag", "wag", "iwasan", "iwasang", "bawal", "dili", "ayaw", "ayawg", "likayi", "likayan",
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
# Filipino / Cebuano question words -> the English record word, for records not yet translated.
# Also told to the AI with the question, as it understands these languages poorly.
# TODO(i18n): have a native speaker add the words nurses really use.
LOCAL_WORDS = {
    "alak": "alcohol", "makahubog": "alcohol", "buntis": "pregnancy", "nagbubuntis": "pregnancy", "mabdos": "pregnancy",
    "nagpapasuso": "breastfeeding", "pasuso": "breastfeeding", "nagpasuso": "breastfeeding",
    "bata": "children", "matanda": "older", "tigulang": "older",
    "pagkain": "food", "kumain": "food", "pagkaon": "food", "kaon": "food", "busog": "food",
    "tubig": "water", "gatas": "milk",
    "antok": "drowsiness", "inaantok": "drowsiness", "antukin": "drowsiness", "nakakaantok": "drowsiness",
    "katulogon": "drowsiness", "makatulog": "drowsiness",
    "hilo": "dizziness", "nahihilo": "dizziness", "lipong": "dizziness", "nalipong": "dizziness",
    "pantal": "rash", "kati": "itching", "makati": "itching", "katol": "itching",
    "ulo": "headache", "labad": "headache",
    "pagsusuka": "vomiting", "nagsusuka": "vomiting", "pagsuka": "vomiting", "nagsuka": "vomiting",
    "pagtatae": "diarrhea", "kalibanga": "diarrhea",
    "durugin": "crush", "durog": "crush", "dinurog": "crush", "dugmok": "crush", "dugmokon": "crush",
    "nguyain": "chew", "usapon": "chew", "hatiin": "split", "tungaon": "split",
    "init": "heat", "liwanag": "light", "kahayag": "light",
    "bato": "kidney", "atay": "liver", "puso": "heart", "kasingkasing": "heart",
    "presyon": "blood", "altapresyon": "blood", "dugo": "blood", "tiyan": "stomach", "sikmura": "stomach",
}
EVERYDAY_WORDS |= LOCAL_WORDS


def answers_question(question: str, answer: str) -> bool:
    """The answer talks about what was asked: it shares a meaningful word with the question.
    Stops on-record but off-topic answers ("Is alcohol OK?" -> "Use with care in older adults").
    A question with no meaningful words of its own ("what about it?") can't be checked: allowed."""
    # Each question word as asked and as the record would say it: the answer may be in either
    # language ("alak" matches "alak" in a Filipino record, or "alcohol" in an English one).
    asked = [{w, EVERYDAY_WORDS.get(w, w)} for w in _words(question)]
    said = _words(answer)
    return not asked or any(_same_word(q, a) for forms in asked for q in forms for a in said)


# ---------- 5. When the AI's answer can't be shown ----------
# The small model is uneven: for the same kind of question it may give a good answer, or a bare
# "No." that can't be checked. Then the exact record lines that mention what was asked are shown
# instead (verified text, so always safe), or, if none do, "not in record" / "didn't understand".

# Words that mark a message as a question (English, Filipino, Cebuano).
_question_cue = re.compile(
    r"\?|^(what|how|why|when|where|which|who|can|could|does|do|is|are|will|would|should|may|might|"
    r"any|pwede|puwede|pede|ano|paano|bakit|kailan|saan|sino|ilan|unsa|unsaon|ngano|kanus|asa|"
    r"kinsa|mahimo|okay|ok|safe)\b|\b(ba|ok|okay|safe)\b"
)


def looks_like_question(question: str) -> bool:
    return bool(_question_cue.search(question.lower().strip()))


def matching_lines(d: dict, question: str, limit: int = 3) -> list[dict]:
    """Record lines that mention a meaningful word of the question ("pregnant" -> "Not for use in
    pregnancy"), as [{section, line}], most matching words first. Empty if none."""
    asked = [{w, EVERYDAY_WORDS.get(w, w)} for w in _words(question)]
    scored = []
    for section in SECTIONS:
        for line in d["info"][section]:
            words = _words(line)
            hits = sum(1 for forms in asked if any(_same_word(q, w) for q in forms for w in words))
            if hits:
                scored.append((hits, section, line))
    scored.sort(key=lambda row: row[0], reverse=True)
    return [{"section": s, "line": line} for _, s, line in scored[:limit]]
