"""The never-translate names and the medical word list (app/glossary.py), for the admin form's
hints while someone writes the Filipino and Cebuano text."""

from fastapi import APIRouter

from .. import glossary

# TODO(auth): protect with the other /api/admin routes once sign-in exists.
router = APIRouter(prefix="/api/admin/glossary", tags=["admin"])


@router.get("")
def get_glossary():
    return {
        "names": list(glossary.NEVER_TRANSLATE),
        "terms": [{"en": en, "fil": fil, "ceb": ceb} for en, fil, ceb in glossary.MEDICAL_TERMS],
    }
