"""Barcode scanning from the kiosk camera: OpenCV gives the frame, pyzbar decodes EAN-13 codes.

Set SCANNER_FAKE=1 in backend/.env to develop without a camera: scan_frame() then returns
three fixed codes (Losartan, predniSONE and one unregistered code).
"""

import os

import cv2

from .camera import camera

# The kiosk tray fits five packages; more than that and boxes overlap in the frame.
MAX_SLOTS = 5


class ScannerUnavailable(Exception):
    """The camera or the barcode library can't be used. `code` goes to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def is_fake() -> bool:
    return os.getenv("SCANNER_FAKE") == "1"


def _decode(gray):
    # Imported here, not at the top: if the zbar library is missing (on Windows it needs the
    # VC++ 2013 runtime) the rest of the backend still starts and reports a clear error.
    try:
        from pyzbar.pyzbar import ZBarSymbol, decode
    except (ImportError, OSError) as err:
        raise ScannerUnavailable("barcode_reader_unavailable") from err
    # EAN-13 only: medicine boxes carry GTIN-13; ignoring other symbologies avoids false reads.
    return decode(gray, symbols=[ZBarSymbol.EAN13])


def scan_frame() -> dict:
    """Codes in the newest camera frame, left to right.

    Returns {"frame": {"width", "height"}, "codes": [{"slot", "code", "box"}]} where box is
    in % of the frame, so the UI can draw it over the preview at any screen size.
    """
    if is_fake():
        return _fake_frame()

    frame = camera.latest()
    if frame is None:
        raise ScannerUnavailable("camera_unavailable")
    height, width = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)  # zbar reads grayscale

    seen: dict[str, dict] = {}
    for result in _decode(gray):
        code = result.data.decode("ascii", errors="ignore")
        if code in seen:  # the same box can be read twice (e.g. two barcodes on one package)
            continue
        r = result.rect  # left, top, width, height in pixels
        seen[code] = {
            "code": code,
            "box": {
                "x": round(100 * r.left / width, 1),
                "y": round(100 * r.top / height, 1),
                "w": round(100 * r.width / width, 1),
                "h": round(100 * r.height / height, 1),
            },
        }

    codes = sorted(seen.values(), key=lambda c: c["box"]["x"])[:MAX_SLOTS]
    for slot, c in enumerate(codes, start=1):
        c["slot"] = slot
    return {"frame": {"width": width, "height": height}, "codes": codes}


def _fake_frame() -> dict:
    fake = [
        ("4801234000011", {"x": 8, "y": 14, "w": 30, "h": 30}),
        ("4801234000035", {"x": 34, "y": 44, "w": 30, "h": 32}),
        ("4809999000017", {"x": 66, "y": 10, "w": 26, "h": 30}),
    ]
    codes = [{"slot": i, "code": code, "box": box} for i, (code, box) in enumerate(fake, start=1)]
    return {"frame": {"width": 1280, "height": 720}, "codes": codes}
