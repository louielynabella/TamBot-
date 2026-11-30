"""Read printed label text when a package has no readable barcode.

Planned stack: pytesseract (Python wrapper) + the Tesseract engine (system install).
OCR only suggests a match; staff still confirm it, because misread drug names are dangerous.
"""


def read_label(image_bytes: bytes) -> dict:
    """Return the text found on a label image.

    TODO(phase-ocr):
      - decode bytes with cv2.imdecode, grayscale + threshold for contrast
      - pytesseract.image_to_string(img, lang="eng")
      - fuzzy-match the text against verified medicine names (never auto-accept)
    """
    return {"text": "PREDNISONE 5 mg TABLET", "confidence": 0.0, "fake": True}
