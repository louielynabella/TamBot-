import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, enum.Enum):
    personnel = "personnel"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.personnel)
    # Nullable: kiosk personnel don't sign in; only admins get a password later.
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ---------- Medicines ----------
# No patient data anywhere in these tables: they describe products, not people.


class MedicineStatus(str, enum.Enum):
    draft = "draft"  # admin-only, never shown on the kiosk
    verified = "verified"  # checked by Pharmacy, safe to show


class LookAlikeKind(str, enum.Enum):
    look = "look"
    sound = "sound"
    both = "both"


class Medicine(Base):
    __tablename__ = "medicines"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Tall-man lettering (e.g. "predniSONE") so look-alike names differ visibly.
    display_name: Mapped[str] = mapped_column(String(120))
    # Lower-case plain name used for search, OCR and voice matching.
    generic_name: Mapped[str] = mapped_column(String(120), index=True)
    brand_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Text, not a number: strengths like "125 mg/5 mL" don't fit a numeric column.
    strength: Mapped[str] = mapped_column(String(60))
    dosage_form: Mapped[str] = mapped_column(String(60))
    status: Mapped[MedicineStatus] = mapped_column(Enum(MedicineStatus), default=MedicineStatus.draft)
    verified_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    # A team name ("Pharmacy"), not a person.
    verified_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    texts: Mapped[list["MedicineText"]] = relationship(back_populates="medicine", cascade="all, delete-orphan")
    codes: Mapped[list["MedicineCode"]] = relationship(
        back_populates="medicine", cascade="all, delete-orphan", order_by="MedicineCode.id"
    )


class MedicineText(Base):
    """Patient-facing explanation in one language. Missing languages fall back to English."""

    __tablename__ = "medicine_texts"
    __table_args__ = (UniqueConstraint("medicine_id", "language"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"))
    language: Mapped[str] = mapped_column(String(3))  # en / fil / ceb
    # Each field holds bullet points, one per line (that's how the kiosk tabs show them).
    uses: Mapped[str] = mapped_column(Text, default="")
    how_to_take: Mapped[str] = mapped_column(Text, default="")
    precautions: Mapped[str] = mapped_column(Text, default="")  # warnings live here
    side_effects: Mapped[str] = mapped_column(Text, default="")
    storage: Mapped[str] = mapped_column(Text, default="")

    medicine: Mapped[Medicine] = relationship(back_populates="texts")


class MedicineCode(Base):
    """A barcode on one pack. One medicine can have several packs/codes."""

    __tablename__ = "medicine_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"))
    # Unique across ALL medicines: one barcode must never open two different records.
    code: Mapped[str] = mapped_column(String(13), unique=True, index=True)

    medicine: Mapped[Medicine] = relationship(back_populates="codes")


class LookAlikePair(Base):
    """Two medicines staff could confuse. Stored once per pair (smaller id first)."""

    __tablename__ = "look_alike_pairs"
    __table_args__ = (
        UniqueConstraint("medicine_a_id", "medicine_b_id"),
        # Forces a consistent order so (A,B) and (B,A) can't both exist.
        CheckConstraint("medicine_a_id < medicine_b_id", name="pair_ordered"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_a_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"))
    medicine_b_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"))
    kind: Mapped[LookAlikeKind] = mapped_column(Enum(LookAlikeKind), default=LookAlikeKind.look)


# ---------- Philippine FDA reference list ----------


class FdaProduct(Base):
    """One product registered with the Philippine FDA, loaded by `python -m app.fda_import`.

    A reference list only: it helps the admin fill in the "Add medicine" form. It has no
    explanation and no barcode, so it is never shown on the kiosk by itself. Replaced whole on
    every import (later: by the partner hospital's own formulary).
    """

    __tablename__ = "fda_products"

    registration_number: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g. DR-XY33208
    generic_name: Mapped[str] = mapped_column(Text)
    brand_name: Mapped[str] = mapped_column(Text, default="")
    strength: Mapped[str] = mapped_column(Text, default="")
    dosage_form: Mapped[str] = mapped_column(Text, default="")
    classification: Mapped[str] = mapped_column(Text, default="")  # Rx, OTC, household remedy...
    category: Mapped[str] = mapped_column(Text, default="")  # pharmacologic category
    manufacturer: Mapped[str] = mapped_column(Text, default="")
    # The registration's end date: an expired one may no longer be sold in the Philippines.
    expires_on: Mapped[date | None] = mapped_column(Date, nullable=True)


class FdaSample(Base):
    """Marks a medicine record as a test sample copied from the FDA list (app/fda_samples.py),
    so the samples can be removed again without touching real records."""

    __tablename__ = "fda_samples"

    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"), primary_key=True)
    registration_number: Mapped[str] = mapped_column(String(64))


class LabelText(Base):
    """Which US drug label a sample's draft text came from (app/label_texts.py), so the admin
    form can warn that it isn't pharmacy-checked."""

    __tablename__ = "label_texts"

    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"), primary_key=True)
    set_id: Mapped[str] = mapped_column(String(64))  # the label's id on dailymed.nlm.nih.gov
    label_name: Mapped[str] = mapped_column(String(200))
    label_date: Mapped[str] = mapped_column(String(8))  # YYYYMMDD
