"""Read printed label text (when a package has no readable barcode) and suggest matching medicines.

Pipeline: OpenCV cleans up the photo -> Tesseract reads the words -> name_match compares the
words with the names of verified medicines. OCR only SUGGESTS matches with a confidence score; staff
always confirm, because a misread drug name is dangerous. Images are never saved.
"""

import os
import re
import shutil
from pathlib import Path

import cv2
import numpy as np

from . import name_match

WINDOWS_DEFAULT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


class OcrUnavailable(Exception):
    """Tesseract is not installed / not found. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _tesseract():
    """pytesseract, pointed at the Tesseract program (TESSERACT_CMD, PATH, or the Windows default)."""
    import pytesseract

    cmd = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
    if not cmd and WINDOWS_DEFAULT.exists():
        cmd = str(WINDOWS_DEFAULT)
    if not cmd:
        raise OcrUnavailable("ocr_engine_unavailable")
    pytesseract.pytesseract.tesseract_cmd = cmd
    return pytesseract


def decode_image(data: bytes):
    """Uploaded file bytes -> BGR image, or None if it isn't a readable image."""
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


def preprocess(image):
    """Make label text easier for Tesseract: grayscale, big enough, even contrast, black on white."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # Tesseract reads best when letters are ~30 px tall; small photos are enlarged.
    if gray.shape[1] < 1600:
        scale = 1600 / gray.shape[1]
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    # CLAHE evens out glare and shadows on shiny boxes better than one global contrast change.
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    # Otsu picks the black/white cut-off automatically for each photo.
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Mostly black means light text on a dark label: flip it, Tesseract wants dark text.
    if np.mean(bw) < 127:
        bw = cv2.bitwise_not(bw)
    return bw


def read_text(image) -> str:
    """All text Tesseract finds on the label, as one string."""
    tess = _tesseract()
    # --psm 11 = "sparse text": labels have words scattered around, not paragraphs.
    try:
        return tess.image_to_string(preprocess(image), lang="eng", config="--psm 11")
    except tess.TesseractNotFoundError as err:
        raise OcrUnavailable("ocr_engine_unavailable") from err


# Digits Tesseract often reads in place of letters. Only fixed when the digit sits between
# letters ("PREDNIS0NE"), so real numbers like "500 mg" are left alone.
DIGIT_AS_LETTER = str.maketrans({"0": "o", "1": "l", "5": "s", "8": "b"})


def match(text: str, medicines) -> list[dict]:
    """Medicines whose name is on the label: [{medicine, confidence, matchedText}], best first."""
    fixed = re.sub(r"(?<=[a-z])[0158](?=[a-z])", lambda d: d.group().translate(DIGIT_AS_LETTER), text.lower())
    words = re.findall(r"[a-z]{3,}", fixed)
    return name_match.match(words, medicines, max_words=2, full_text=text)
