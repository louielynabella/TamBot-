"""Draft explanations for the FDA sample records, taken from official US drug labels (openFDA).

    python -m app.label_texts            # fill in the samples that have no text yet (offline)
    python -m app.label_texts --build    # download the labels again into data/us_labels.json.gz

The Philippine FDA list has no uses, dosage or side effects. openFDA (https://open.fda.gov, public
domain) publishes US labels. A label is used only if it has exactly the same active ingredients,
the same route (oral, injection...) and the same kind of release as the sample.

NOT pharmacy-verified: US uses, strengths and doses can differ from the Philippine product's. So
the records stay drafts, and the admin form says where the text came from. Dosage text is used
whole or left out (see dosage()): half a section, or another strength's tablet count, could harm.
"""

import argparse
import gzip
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import FdaProduct, FdaSample, LabelText, Medicine, MedicineStatus, MedicineText

DATA = Path(__file__).resolve().parent / "data" / "us_labels.json.gz"
API = "https://api.fda.gov/drug/label.json"
MAX_REQUESTS = 900  # openFDA allows 1,000 a day without a key
FULL = 4000  # the admin form's limit for one section
SHORT = 700  # uses and side effects are cut here, at the end of a sentence
SHORTENED = "(Shortened. Read the full label.)"

# ---------- Matching ----------

SALTS = re.compile(
    r"\b(hydrochloride|hcl|dihydrochloride|sodium|disodium|potassium|calcium|magnesium|besilate|besylate|maleate|"
    r"sulfate|sulphate|bisulfate|phosphate|acetate|tartrate|bitartrate|succinate|fumarate|mesilate|mesylate|citrate|"
    r"bromide|hydrobromide|nitrate|mononitrate|axetil|medoxomil|cilexetil|proxetil|trihydrate|monohydrate|dihydrate|"
    r"hemihydrate|sesquihydrate|anhydrous|hydrate|trometamol|tromethamine|lysine|arginine|erbumine|propionate|furoate|"
    r"valerate|dipropionate|acetonide|decanoate|disoproxil|alafenamide|pivoxil|as|base|micronized|usp|bp)\b"
)
# Names that differ between the Philippines and the US.
US_NAMES = {
    "paracetamol": "acetaminophen", "salbutamol": "albuterol", "cefalexin": "cephalexin", "frusemide": "furosemide",
    "glibenclamide": "glyburide", "rifampicin": "rifampin", "aciclovir": "acyclovir", "ciclosporin": "cyclosporine",
    "pethidine": "meperidine", "lignocaine": "lidocaine", "adrenaline": "epinephrine", "noradrenaline": "norepinephrine",
    "norepinephrine bitartrate": "norepinephrine", "acetylsalicylic acid": "aspirin", "beclometasone": "beclomethasone",
    "amoxycillin": "amoxicillin", "clavulanic acid": "clavulanate", "co-amoxiclav": "amoxicillin+clavulanate",
    "cotrimoxazole": "sulfamethoxazole+trimethoprim", "co-trimoxazole": "sulfamethoxazole+trimethoprim",
    "dextrometorphan": "dextromethorphan", "phenobarbitone": "phenobarbital", "glyceryl trinitrate": "nitroglycerin",
    "valproate": "valproic acid", "ceftazidime pentahydrate": "ceftazidime", "oestradiol": "estradiol",
    "isoprenaline": "isoproterenol", "suxamethonium": "succinylcholine", "ipratropium": "ipratropium",
    "carbamazepin": "carbamazepine", "cefradine": "cephradine", "ferrous": "iron", "iron": "iron",
}
# An ingredient that is only a salt ("Sodium Chloride") must keep its name.
WHOLE = re.compile(r"^(sodium|potassium|calcium|magnesium|ferrous|zinc|ammonium|lithium|barium|silver|aluminum|aluminium)\b")


def ingredients(text: str) -> frozenset[str]:
    """Active ingredients without their salts: "Losartan Potassium + HCTZ" -> {"losartan", "hctz"}."""
    text = re.sub(r"\([^)]*\)|\(.*$|\[[^\]]*\]", " ", text.lower())
    names = set()
    for part in re.split(r"\+|/|;|,|&|\band\b|\bwith\b", text):
        part = " ".join(part.split())
        if not part:
            continue
        bare = part if WHOLE.match(part) else " ".join(SALTS.sub(" ", part).split())
        names.update(US_NAMES.get(bare or part, bare or part).split("+"))
    return frozenset(names)


ROUTES = (  # first match wins; a form that matches none ("Solution") is not guessed
    ("inhalation", r"inhal|nebuli|aerosol|respirator"),
    ("ophthalmic", r"ophthal|\beye"),
    ("otic", r"\botic|\bear\b"),
    ("nasal", r"nasal"),
    ("vaginal", r"vagin|pessar"),
    ("rectal", r"rectal|supposit|enema"),
    ("injection", r"inject|infus|\bi\.?v\b|\bi\.?m\b|\bs\.?c\b|intraven|intramus|subcut|parenteral"),
    ("oral", r"tablet|capsule|caplet|syrup|oral|chewable|softgel|lozenge"),
    ("topical", r"cream|ointment|lotion|topical|shampoo|\bgel\b|liniment"),
)
US_ROUTES = {
    "injection": {"INTRAVENOUS", "INTRAMUSCULAR", "SUBCUTANEOUS", "PARENTERAL", "INTRAVENTRICULAR", "INTRACAVERNOUS"},
    "topical": {"TOPICAL", "CUTANEOUS"}, "oral": {"ORAL"}, "ophthalmic": {"OPHTHALMIC"}, "otic": {"OTIC", "AURICULAR (OTIC)"},
    "inhalation": {"RESPIRATORY (INHALATION)"}, "nasal": {"NASAL"}, "vaginal": {"VAGINAL"}, "rectal": {"RECTAL"},
}
SLOW = re.compile(r"(extended|sustained|modified|prolonged|controlled|slow)[\s-]*release|\b(er|xr|sr|mr|cr)\b", re.I)
SPECIAL = re.compile(r"liposom|pegylated|protein[\s-]bound|albumin[\s-]bound|depot", re.I)


def kind(text: str) -> str:
    """Products whose doses differ from the ordinary one's even with the same ingredient."""
    return "special" if SPECIAL.search(text) else "slow" if SLOW.search(text) else "plain"


def match_key(generic: str, form: str) -> str | None:
    route = next((name for name, pattern in ROUTES if re.search(pattern, form, re.I)), None)
    names = ingredients(generic)
    if route is None or not names or any(len(n) < 4 or len(n) > 50 for n in names):
        return None
    return f"{'+'.join(sorted(names))}|{route}|{kind(f'{generic} {form}')}"


def label_fits(label: dict, key: str) -> bool:
    names, route, want = key.split("|")
    info = label.get("openfda", {})
    if "homeopath" in json.dumps(label).lower() or "HPUS" in json.dumps(label):
        return False
    routes = set(info.get("route", []))
    found = frozenset(n for s in info.get("substance_name", []) for n in ingredients(s))
    if found != frozenset(names.split("+")) or not routes or not routes <= US_ROUTES[route]:
        return False
    about = " ".join(" ".join(label.get(k, [])) for k in ("package_label_principal_display_panel", "dosage_forms_and_strengths"))
    return kind(about + " " + " ".join(info.get("generic_name", []) + info.get("brand_name", []))) == want


# ---------- Label text -> bullet points ----------


def bullets(sections: list[str], keep_numbers: bool = False) -> list[str]:
    """Sentences and list items, without the label's headings and section numbers."""
    out = []
    for text in sections:
        text = " ".join(text.split())
        # "1 INDICATIONS AND USAGE", "Uses" and similar headings at the start
        text = re.sub(
            r"^(\d+\s+)?(BOXED WARNING|WARNINGS?( AND (CAUTIONS|PRECAUTIONS))?|INDICATIONS (AND|&) USAGE|DOSAGE (AND|&) ADMINISTRATION|"
            r"CONTRAINDICATIONS|ADVERSE REACTIONS|STORAGE AND HANDLING|Uses?|Directions|Other information)\b:?\s*",
            "", text, flags=re.I if text[:1].isdigit() else 0)
        text = re.sub(r"\s*[\[(]\s*see\s[^\])]*[\])]", "", text, flags=re.I)
        if not keep_numbers:  # "(5.1, 14.2)" are section numbers, but in dosage text could be doses
            text = re.sub(r"\s*\(\s*\d+(\.\d+)?(\s*,\s*\d+(\.\d+)?)*\s*\)", "", text)
        # Sentence ends (not decimals or "e.g."), and the label's own bullets
        for line in re.split(r"\s*[•●■▪]\s*|(?<=[a-z)\]%])\.\s+(?=[A-Z])", text):
            line = line.strip(" .;-")
            if len(line) > 3 and "SUSPECTED ADVERSE" not in line and not line.startswith("Distributed by"):
                out.append(line + ("" if line[-1] in ":!?" else "."))
    return list(dict.fromkeys(out))


# Doses counted in units ("2 tablets", "10 mL") are right for one strength only.
UNITS = re.compile(r"\b(\d+|one|two|three|four|half)\s+(\w+-?\w*\s+)?(tablets?|capsules?|caplets?|softgels?|teaspoon\w*|tsp|ml|vials?|drops?|sprays?|puffs?)\b", re.I)


def dosage(label: dict) -> str:
    """The complete dosage section, or nothing: not over-the-counter, not if it has a table (the
    columns come out jumbled), not if doses are counted in units, not if it is too long."""
    text = "\n".join(bullets(label.get("dosage_and_administration", []), keep_numbers=True))
    if not prescription(label) or "dosage_and_administration_table" in label or UNITS.search(text):
        return ""
    text = f"From the US label; check the dose against the prescription:\n{text}" if text else ""
    return text if len(text) <= FULL else ""


def prescription(label: dict) -> bool:
    return "PRESCRIPTION" in str(label.get("openfda", {}).get("product_type"))


def precautions(label: dict) -> str:
    """Each kind of warning under its own words, most serious first."""
    out = []
    for field, intro in (("boxed_warning", "Boxed warning:"), ("contraindications", "Do not use (contraindications):"), ("do_not_use", "Do not use:")):
        text = shorten(label.get(field, []), 1400)
        if text and text.lower().strip(" .") not in ("none", "none known"):
            out.append(f"{intro}\n{re.sub(r'^do not use:?$', '', text, flags=re.I | re.M)}")
    text = shorten([t for k in ("warnings_and_cautions", "warnings") for t in label.get(k, [])], 900)
    if text:
        out.append(f"Warnings:\n{text}")
    text = "\n".join(out)
    return text if len(text) <= FULL else ""


def shorten(sections: list[str], limit: int) -> str:
    """Complete lines up to `limit` characters, saying so if any were left out."""
    lines, size = bullets(sections), 0
    kept = []
    for line in lines:
        # The first line is always kept, however long, unless it can't fit the form.
        if size + len(line) + 1 > (limit if kept else max(limit, 1200)):
            break
        kept.append(line)
        size += len(line) + 1
    if not kept:
        return ""
    return "\n".join(kept if len(kept) == len(lines) else [*kept, SHORTENED])


def to_text(label: dict) -> dict:
    get = lambda *keys: [t for k in keys for t in label.get(k, [])]  # noqa: E731
    storage = get("storage_and_handling")
    if not storage:  # often one sentence inside "How supplied"
        storage = re.findall(r"(?:Store|Keep|Protect|Refrigerate)\b[^.]*(?:\.\d[^.]*)*\.", " ".join(get("how_supplied")))
    return {
        "uses": shorten(get("indications_and_usage"), SHORT),
        "how_to_take": dosage(label),
        "precautions": precautions(label),
        "side_effects": shorten(get("adverse_reactions", "stop_use"), SHORT),
        "storage": shorten(storage, 400),
    }


# ---------- Build (online, once) ----------


def fetch(key: str) -> dict | None:
    names, route, _ = key.split("|")
    terms = [f'openfda.substance_name:"{n}"' for n in names.split("+")]
    terms.append("(" + " ".join(f'openfda.route:"{r}"' for r in sorted(US_ROUTES[route])) + ")")
    query = urllib.parse.urlencode({"search": " AND ".join(terms), "limit": 5})
    req = urllib.request.Request(f"{API}?{query}", headers={"Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None  # no US label for it
        raise
    fits = [x for x in json.loads(raw)["results"] if label_fits(x, key) and x.get("indications_and_usage")]
    if not fits:
        return None
    # Prescription labels are the most complete; then the newest.
    best = max(fits, key=lambda x: (prescription(x), x.get("effective_time", "")))
    text = to_text(best)
    # No uses or no warnings: leave it out, as it would look safer than it is. "Uses" that repeat
    # the directions are a badly filed label.
    if not text["uses"] or not text["precautions"] or best.get("dosage_and_administration") == best["indications_and_usage"]:
        return None
    return {"setId": best["set_id"], "name": ", ".join(best["openfda"].get("generic_name", []))[:200], "date": best.get("effective_time", ""), **text}


def sample_keys(db) -> dict[int, str]:
    """medicine id -> match key, for samples nobody has edited and that have no text yet."""
    rows = db.execute(
        select(Medicine.id, Medicine.generic_name, Medicine.brand_name, Medicine.dosage_form)
        .join(FdaSample, FdaSample.medicine_id == Medicine.id)
        .where(Medicine.status == MedicineStatus.draft, Medicine.updated_at == Medicine.created_at, ~Medicine.texts.any())
    )
    keys = {mid: match_key(f"{generic}", f"{form}") for mid, generic, _, form in rows}
    return {mid: k for mid, k in keys.items() if k}


def build(limit: int, out: Path) -> None:
    with SessionLocal() as db:
        wanted = Counter(sample_keys(db).values()).most_common(limit)
    part = out.with_suffix(".part.json")  # progress, so an interrupted build continues
    done = json.loads(part.read_text("utf-8")) if part.exists() else {}
    todo = [k for k, _ in wanted if k not in done]
    print(f"{len(todo)} labels to look up...")

    def look_up(k: str):
        for attempt in range(3):
            try:
                return k, fetch(k), None
            except (OSError, EOFError, ValueError, http.client.HTTPException) as err:  # network trouble, cut-off reply
                problem = err
                if getattr(err, "code", None) == 429:
                    break  # the daily limit: trying again only uses more of it
                time.sleep(5 * (attempt + 1))
        return k, None, problem

    with ThreadPoolExecutor(4) as pool:  # four at a time stays under openFDA's 240 a minute
        for i, (k, label, problem) in enumerate(pool.map(look_up, todo), 1):
            if problem is None:
                done[k] = label  # failures are not saved, so running this again retries them
            else:
                print("failed:", k, problem)
            if i % 50 == 0:
                part.write_text(json.dumps(done), "utf-8")
                print(f"  {i}/{len(todo)}", flush=True)
    part.write_text(json.dumps(done), "utf-8")
    found = {k: v for k, v in sorted(done.items()) if v}
    # mtime=0: the same data always gives the same file, so git sees no false change
    out.write_bytes(gzip.compress(json.dumps(found, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0))
    covered = sum(n for k, n in wanted if k in found)
    print(f"{len(found)} labels saved, covering {covered} of {sum(n for _, n in wanted)} samples looked up.")


# ---------- Load (offline) ----------


def load() -> None:
    labels = json.loads(gzip.decompress(DATA.read_bytes()))
    with SessionLocal() as db:
        count = 0
        for mid, k in sample_keys(db).items():
            label = labels.get(k)
            if label:
                db.add(MedicineText(medicine_id=mid, language="en", **{c: label[c] for c in ("uses", "how_to_take", "precautions", "side_effects", "storage")}))
                db.add(LabelText(medicine_id=mid, set_id=label["setId"], label_name=label["name"], label_date=label["date"]))
                count += 1
        db.commit()
        print(f"Added draft explanations to {count} samples. Pharmacy must check them before verifying.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build", action="store_true", help="download the labels again (needs internet)")
    parser.add_argument("--limit", type=int, default=MAX_REQUESTS, help="with --build: how many to look up")
    parser.add_argument("--out", type=Path, default=DATA)
    args = parser.parse_args()
    Base.metadata.create_all(bind=engine)
    if args.build:
        args.out.parent.mkdir(exist_ok=True)
        build(args.limit, args.out)
    else:
        load()
