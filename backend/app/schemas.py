"""Request bodies for the admin routes (Pydantic validates them before our code runs).

Fields are camelCase in JSON to match the React code; Python sees snake_case.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from .models import LookAlikeKind, MedicineStatus

Language = Literal["en", "fil", "ceb"]
# Generous but bounded, so one bad paste can't fill the Pi's storage.
LONG_TEXT = 4000


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        # "   " becomes "" and then fails min_length, so blank-but-spaces is caught as empty.
        str_strip_whitespace=True,
    )


class TextsIn(CamelModel):
    uses: str = Field("", max_length=LONG_TEXT)
    how_to_take: str = Field("", max_length=LONG_TEXT)
    precautions: str = Field("", max_length=LONG_TEXT)
    side_effects: str = Field("", max_length=LONG_TEXT)
    storage: str = Field("", max_length=LONG_TEXT)

    def is_empty(self) -> bool:
        return not any(self.model_dump().values())


class LookAlikeIn(CamelModel):
    id: int
    kind: LookAlikeKind = LookAlikeKind.look


class MedicineIn(CamelModel):
    display_name: str = Field(min_length=1, max_length=120)
    generic_name: str = Field(min_length=1, max_length=120)
    brand_name: str | None = Field(None, max_length=120)
    strength: str = Field(min_length=1, max_length=60)
    dosage_form: str = Field(min_length=1, max_length=60)
    status: MedicineStatus = MedicineStatus.draft
    verified_by: str | None = Field(None, max_length=120)
    texts: dict[Language, TextsIn] = {}
    look_alikes: list[LookAlikeIn] = []


class DraftIn(CamelModel):
    """What the admin's "Draft with AI" sends: the medicine, and the text to work from."""

    display_name: str = Field("", max_length=120)
    generic_name: str = Field(min_length=1, max_length=120)
    brand_name: str | None = Field(None, max_length=120)
    strength: str = Field(min_length=1, max_length=60)
    dosage_form: str = Field(min_length=1, max_length=60)
    english: TextsIn = TextsIn()  # sections already written: translated, never rewritten
    leaflet: str = Field("", max_length=60_000)  # a full package insert fits


class CodeIn(CamelModel):
    code: str = Field(min_length=1, max_length=40)
