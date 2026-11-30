"""Fuzzy matching of read or heard text against medicine names. Shared by OCR and voice.

Both give imperfect text: OCR misreads letters ("PREDNIS0NE"), speech recognition splits
unknown drug names into ordinary words ("losartan" -> "lows are tan"). So every run of 1 to
`max_words` neighbouring words is joined WITHOUT spaces and compared with each name (also
without spaces) using fuzz.ratio. The result is only a suggestion; staff always confirm.
"""

import re

from rapidfuzz import fuzz

MIN_CONFIDENCE = 0.6  # below this a "match" is mostly noise
MAX_MATCHES = 3
STRENGTH_BONUS = 0.05  # small tie-breaker when the strength (e.g. "5 mg") also appears


def compact(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


# Letters that sound alike become one letter, a simplified "Metaphone". Speech recognition
# writes a drug name it doesn't know as words that SOUND the same ("i'm exelon" for amoxicillin),
# so for voice we also compare these sound keys, not just the spelling.
SOUND_RULES = [
    (r"ph", "f"), (r"ck", "k"), (r"c(?=[eiy])", "s"), (r"c", "k"), (r"q", "k"), (r"x", "ks"),
    (r"z", "s"), (r"d", "t"), (r"b", "p"), (r"g", "k"), (r"j", "k"), (r"v", "f"), (r"[hwy]", ""),
]


def sound_key(s: str) -> str:
    """'amoxicillin' -> 'amksln', "imexelon" -> 'amksln': consonants that are heard, in order."""
    s = re.sub(r"[^a-z]", "", s.lower())
    if not s:
        return ""
    first = "a" if s[0] in "aeiou" else ""  # keep that the word STARTS with a vowel sound
    for pattern, sound in SOUND_RULES:
        s = re.sub(pattern, sound, s)
    s = re.sub(r"[aeiou]", "", s)
    return first + re.sub(r"(.)\1+", r"\1", s)  # double letters sound single


def _score(name: str, joined: str, by_sound: bool) -> float:
    spelling = fuzz.ratio(name, joined) / 100
    if not by_sound or spelling >= 0.95:  # spelled (almost) right: nothing to add
        return spelling
    sound = fuzz.ratio(sound_key(name), sound_key(joined)) / 100
    return (spelling + sound) / 2  # both count, so a sound-alike alone can't win too easily


def _windows(words: list[str], max_words: int) -> list[tuple[str, str]]:
    """(compacted, as written) for every run of 1..max_words neighbouring words."""
    out = []
    for size in range(1, max_words + 1):
        for i in range(len(words) - size + 1):
            run = words[i : i + size]
            out.append(("".join(run), " ".join(run)))
    return out


def match(
    words: list[str], medicines, max_words: int = 2, full_text: str = "", by_sound: bool = False, min_confidence: float = MIN_CONFIDENCE
) -> list[dict]:
    """Best-matching medicines: [{medicine, confidence 0-1, matchedText}], best first.

    words: lowercased words from OCR / speech. full_text: if given, a medicine whose strength
    appears in it gets STRENGTH_BONUS (labels print "5 mg"; speech says "five", so voice skips it).
    by_sound: also compare how the words sound (for speech).
    Look-alike names (prednisone / prednisolone) both score high on purpose: staff must choose.
    """
    windows = _windows(words, max_words)
    if not windows:
        return []
    label = compact(full_text)
    results = []
    for m in medicines:
        names = {compact(n) for n in (m.display_name, m.generic_name, m.brand_name) if n}
        best, matched = 0.0, ""
        for name in names:
            for joined, written in windows:
                score = _score(name, joined, by_sound)
                if score > best:
                    best, matched = score, written
        if best < min_confidence:
            continue
        if label and compact(m.strength) in label:
            best = min(1.0, best + STRENGTH_BONUS)
        results.append({"medicine": m, "confidence": round(best, 2), "matchedText": matched})
    results.sort(key=lambda r: r["confidence"], reverse=True)
    return results[:MAX_MATCHES]
