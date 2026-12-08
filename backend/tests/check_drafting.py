"""Checks for "Draft with AI" (app/services/drafting.py). Gemini is faked: no key or internet needed.

Run from backend/:   python -m tests.check_drafting
"""

import io
import json
import os
import urllib.error

from app.schemas import DraftIn
from app.services import drafting

os.environ["GEMINI_MODEL"] = ""  # ignore this computer's .env
failures = []
busy = {}  # model -> HTTP error it answers with


def check(label: str, got, expected) -> None:
    if got != expected:
        failures.append(f"{label}\n    expected {expected!r}\n    got      {got!r}")


def section(uses=(), how=(), storage=()):
    return {"uses": list(uses), "howToTake": list(how), "precautions": [], "sideEffects": [], "storage": list(storage)}


def gemini(reply, status="completed"):
    """Make the fake Gemini answer with `reply` (a dict -> JSON, an exception -> raised)."""
    def fake(request, timeout):
        fake.sent = json.loads(request.data)
        if fake.sent["model"] in busy:
            raise http(busy[fake.sent["model"]])
        if isinstance(reply, Exception):
            raise reply
        text = reply if isinstance(reply, str) else json.dumps(reply)
        steps = [{"type": "thought"}, {"type": "model_output", "content": [{"type": "text", "text": text}]}]
        return io.BytesIO(json.dumps({"status": status, "steps": steps}).encode())

    drafting.urllib.request.urlopen = fake
    return fake


def http(code: int, text: str = "") -> urllib.error.HTTPError:
    return urllib.error.HTTPError("x", code, "x", {}, io.BytesIO(text.encode()))


def draft(**extra):
    body = DraftIn(genericName="paracetamol", brandName="Biogesic", strength="500 mg", dosageForm="Tablet", **extra)
    try:
        return drafting.write_draft(body)
    except drafting.DraftUnavailable as err:
        return str(err)


os.environ["GEMINI_API_KEY"] = "test"
GOOD = {
    "en": section(["- Paracetamol lowers fever.", " "], storage=["Store below 30 °C."]),
    "fil": section(["Pinapababa ng Paracetamol ang lagnat."], storage=["Itago sa ibaba ng 30 °C."]),
    "ceb": section(["Ang Paracetamol mopaubos sa hilanat."], storage=["Tipigi ubos sa 30 °C."]),
}

# 1. A good draft: bullets and blank lines removed, the leaflet sent, nothing flagged.
fake = gemini(GOOD)
d = draft(leaflet="Store at temperatures not exceeding 30°C.")
check("cleaned", d["texts"]["en"]["uses"], "Paracetamol lowers fever.")
check("no warnings", d["warnings"], {})
check("leaflet sent", "not exceeding 30" in fake.sent["input"], True)
check("not stored at Google", fake.sent["store"], False)
check("number not in the leaflet", draft()["warnings"], {"texts.en.storage": "check_numbers"})

# 2. English the admin wrote is kept, even if the AI changes it.
check("English kept", draft(english={"uses": "Paracetamol eases pain."})["texts"]["en"]["uses"], "Paracetamol eases pain.")

# 3. Mistakes in the translations are flagged.
gemini({**GOOD, "fil": section(["Pinapababa ng Parasetamol ang lagnat."], storage=["Itago sa ibaba ng 80 °C."])})
check("flagged", draft(leaflet="30")["warnings"], {"texts.fil.uses": "name_changed", "texts.fil.storage": "check_numbers"})
gemini({**GOOD, "en": section(["Paracetamol lowers fever."])})
check("no translation without English", draft()["texts"]["ceb"]["storage"], "")

# A busy model is skipped for the next one; a wrong key is not retried.
gemini(GOOD)
check("first model", draft()["model"], drafting.DEFAULT_MODEL)
busy.update({drafting.DEFAULT_MODEL: 503, drafting.BACKUP_MODELS[0]: 429})
check("backup model", draft()["model"], drafting.BACKUP_MODELS[1])
busy.clear()
busy[drafting.DEFAULT_MODEL] = 403
check("wrong key: no backup", draft(), "ai_key_invalid")
busy.clear()

# 4. Every failure becomes a short code.
gemini({lang: section() for lang in ("en", "fil", "ceb")})
check("AI unsure", draft(), "ai_unsure")
for label, reply, code in [
    ("not JSON", "sorry", "ai_failed"),
    ("wrong shape", {"en": []}, "ai_failed"),
    ("wrong key", http(400, "API_KEY_INVALID"), "ai_key_invalid"),
    ("forbidden", http(403), "ai_key_invalid"),
    ("unknown model", http(404), "ai_model_missing"),
    ("limit reached", http(429), "ai_limit"),
    ("overloaded", http(503), "ai_busy"),
    ("other error", http(500), "ai_failed"),
    ("no internet", urllib.error.URLError("no network"), "ai_offline"),
    ("too slow", TimeoutError(), "ai_busy"),
]:
    gemini(reply)
    check(label, draft(), code)
gemini(GOOD, status="incomplete")
check("cut off", draft(), "ai_failed")
os.environ["GEMINI_API_KEY"] = ""
check("no key", draft(), "ai_key_missing")

if failures:
    print(f"{len(failures)} check(s) FAILED:\n")
    print("\n".join(failures))
    raise SystemExit(1)
print("All drafting checks passed.")
