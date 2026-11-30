"""Turn what the nurse said into one action for the kiosk.

Commands: "scan", "read again", "go back", "help". Anything else is treated as a medicine name
(e.g. "what is losartan used for"). A medicine is always confirmed on screen before it opens.
"""

import re

from rapidfuzz import fuzz

from . import name_match

# Each intent and the ways people say it. Matched as whole words, anywhere in the sentence.
COMMANDS = {
    "scan": ["scan", "scan medicine", "scan a medicine", "start scanning"],
    "readAgain": ["read again", "read it again", "read aloud", "repeat", "say again", "say it again"],
    "goBack": ["go back", "back", "previous"],
    "help": ["help", "what can i say"],
}
PHRASES = [p for phrases in COMMANDS.values() for p in phrases]  # for the command-only recogniser

# A clear medicine name wins over a command word in the same sentence:
# "what does losartan help with" should open Losartan, not the help screen.
SURE_MEDICINE = 0.8
# Weakest voice match still offered. Higher than OCR's 0.6: ordinary speech ("good morning")
# sounds a bit like some drug name more often than printed text looks like one.
MIN_VOICE_MATCH = 0.7


def _command_in(text: str) -> str | None:
    padded = f" {' '.join(re.findall(r'[a-z]+', text))} "
    for intent, phrases in COMMANDS.items():
        if any(f" {p} " in padded for p in phrases):
            return intent
    return None


def _short_command(words: list[str]) -> str | None:
    """For a 1-2 word utterance, accept a word that SOUNDS like a one-word command: a lone
    "scan" is often heard as "can" or "ken". Longer sentences need the exact words."""
    if not 1 <= len(words) <= 2:
        return None
    for intent, phrases in COMMANDS.items():
        for p in phrases:
            if " " not in p and any(fuzz.ratio(name_match.sound_key(p), name_match.sound_key(w)) >= 80 for w in words):
                return intent
    return None


def interpret(heard: dict, medicines) -> dict:
    """heard: stt.listen() result {text, command}.
    Returns {"intent": scan | readAgain | goBack | help | medicine | unknown, "matches": [...]}
    where matches are name_match results (only for intent "medicine"), best first."""
    words = re.findall(r"[a-z]+", heard["text"])
    # Speech splits unknown drug names into several words ("lows are tan"), so allow runs of 3.
    matches = name_match.match(words, medicines, max_words=3, by_sound=True, min_confidence=MIN_VOICE_MATCH)

    if matches and matches[0]["confidence"] >= SURE_MEDICINE:
        return {"intent": "medicine", "matches": matches}
    # A command in the free transcript, else the one the command-only recogniser picked.
    intent = _command_in(heard["text"]) or _command_in(heard["command"]) or _short_command(words)
    if intent:
        return {"intent": intent, "matches": []}
    if matches:  # a weaker name match is still worth offering, since the nurse confirms it
        return {"intent": "medicine", "matches": matches}
    return {"intent": "unknown", "matches": []}
