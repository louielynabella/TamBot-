"""Barcode scanning from the kiosk camera.

Planned stack: opencv-python grabs frames, pyzbar decodes EAN-13/GTIN barcodes.
Not installed yet; this returns a fake session so the frontend can be wired up.
"""

from dataclasses import asdict, dataclass

# The kiosk tray fits five packages; more than that and boxes overlap in the frame.
MAX_SLOTS = 5


@dataclass
class DetectedCode:
    slot: int
    code: str
    # Bounding box as % of the frame so the UI can draw it at any screen size.
    box: dict


def scan_frame() -> list[dict]:
    """Return codes visible in the current camera frame.

    TODO(phase-scanning):
      - cv2.VideoCapture(int(os.getenv("CAMERA_INDEX", "0"))) and read one frame
      - pyzbar.decode(frame), keep EAN-13 only, sort left-to-right, cap at MAX_SLOTS
      - convert pixel rects to % of frame width/height
    """
    # Fake frame: two seeded codes (Losartan, predniSONE) and one that isn't registered.
    fake = [
        DetectedCode(1, "4801234000011", {"x": 8, "y": 14, "w": 30, "h": 30}),
        DetectedCode(2, "4801234000035", {"x": 34, "y": 44, "w": 30, "h": 32}),
        DetectedCode(3, "4809999000017", {"x": 66, "y": 10, "w": 26, "h": 30}),
    ]
    return [asdict(d) for d in fake[:MAX_SLOTS]]
