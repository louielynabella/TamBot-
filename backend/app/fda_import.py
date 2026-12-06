"""Load the Philippine FDA list of registered drug products into the local database.

    python -m app.fda_import              # download the pinned list (~23 MB, once) and load it
    python -m app.fda_import --file X.csv # load a CSV you already have (same column names)
    python -m app.fda_import --if-empty   # only if the list isn't loaded yet (used by setup-pi.sh)

The list is TEMPORARY: it comes from the open "searchmedsfda" project
(https://github.com/niccoreyes/searchmedsfda), which collected the FDA's public registration
data. It will be replaced by the partner hospital's own medicine list. Only this command needs
the internet; after it, everything stays offline in tambot.db.

Every import replaces the whole table, so everyone who runs it gets exactly the same rows.
"""

import argparse
import csv
import hashlib
import sys
import tempfile
import urllib.request
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import delete, func, select

from . import models  # noqa: F401  (registers tables)
from .database import Base, SessionLocal, engine
from .models import FdaProduct

# Pinned to one commit, and checked by its SHA-256, so every PC and the Pi load identical data
# even if the source project changes the file later. To update: change both values together.
SOURCE_COMMIT = "7dd11bf2c7faf9de2310f71ecc2140cf719292cd"  # 31 Aug 2026 data refresh
SOURCE_URL = f"https://raw.githubusercontent.com/niccoreyes/searchmedsfda/{SOURCE_COMMIT}/Combined_All_CPR.csv"
SOURCE_SHA256 = "b8a541a3f075ee229da81fd2c5197896c39a95aa146977c6c1c2a99115a977b7"

# Medical devices (gloves, syringes, test kits...) share the FDA list but aren't medicines.
SKIP_CLASSIFICATIONS = {"medical device"}


def clean(value: str | None) -> str:
    """Trim and collapse whitespace: the source has stray spaces and line breaks inside fields."""
    return " ".join((value or "").split())


def parse_date(value: str) -> date | None:
    try:
        return datetime.strptime(clean(value), "%d %B %Y").date()  # e.g. "30 July 2026"
    except ValueError:
        return None  # blank or written another way: keep the product, just without a date


def download() -> Path:
    print(f"Downloading the FDA list (~23 MB) from\n  {SOURCE_URL}")
    path = Path(tempfile.gettempdir()) / "tambot-fda-products.csv"
    urllib.request.urlretrieve(SOURCE_URL, path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        path.unlink()
        sys.exit("STOPPED: the downloaded file is not the expected one (SHA-256 differs). Nothing was changed.")
    return path


def read_products(path: Path) -> list[FdaProduct]:
    products: dict[str, FdaProduct] = {}
    with open(path, encoding="utf-8-sig", newline="") as f:  # utf-8-sig: skip Excel's BOM if present
        for row in csv.DictReader(f):
            reg = clean(row.get("Registration Number"))
            generic = clean(row.get("Generic Name"))
            if not reg or not generic or clean(row.get("Classification")).lower() in SKIP_CLASSIFICATIONS:
                continue
            products.setdefault(reg, FdaProduct(  # first row wins if a number appears twice
                registration_number=reg,
                generic_name=generic,
                brand_name=clean(row.get("Brand Name")),
                strength=clean(row.get("Dosage Strength")),
                dosage_form=clean(row.get("Dosage Form")),
                classification=clean(row.get("Classification")),
                category=clean(row.get("Pharmacologic Category")),
                manufacturer=clean(row.get("Manufacturer")),
                expires_on=parse_date(row.get("Expiry Date", "")),
            ))
    return list(products.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--file", type=Path, help="load this CSV instead of downloading")
    parser.add_argument("--if-empty", action="store_true", help="do nothing if the list is already loaded")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        loaded = db.scalar(select(func.count()).select_from(FdaProduct))
        if args.if_empty and loaded:
            print(f"FDA list already loaded ({loaded} products).")
            return

        path = args.file or download()
        products = read_products(path)
        if not products:
            sys.exit("STOPPED: no products found. Check the file has the FDA column names. Nothing was changed.")
        # One transaction: if anything fails, the old list stays as it was.
        db.execute(delete(FdaProduct))
        db.add_all(products)
        db.commit()
        if not args.file:
            path.unlink()
        print(f"Loaded {len(products)} FDA-registered products (medical devices skipped).")


if __name__ == "__main__":
    main()
