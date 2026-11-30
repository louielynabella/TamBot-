"""The kiosk camera, shared by barcode scanning and the live preview.

Only one process can hold a camera, so the backend owns it: a background thread reads frames
and keeps the newest one in memory. Callers just ask for `latest()`.
The thread stops (and the camera light goes off) after IDLE_SECONDS without any caller.
Frames are never saved to disk.
"""

import os
import threading
import time

import cv2

IDLE_SECONDS = 20
FIRST_FRAME_TIMEOUT = 5.0  # opening a webcam can take a few seconds on Windows
PREVIEW_WIDTH = 960  # preview frames are scaled down: smaller JPEGs, smoother stream
JPEG_QUALITY = 70


class Camera:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._frame = None
        self._last_used = 0.0

    def latest(self):
        """Newest frame (a numpy BGR image), or None if the camera can't be opened."""
        self._last_used = time.monotonic()
        self._start_if_stopped()
        deadline = time.monotonic() + FIRST_FRAME_TIMEOUT
        while time.monotonic() < deadline:
            with self._lock:
                if self._frame is not None:
                    return self._frame
                running = self._thread is not None and self._thread.is_alive()
            if not running:
                return None  # the reader thread gave up (no camera / unplugged)
            time.sleep(0.05)
        return None

    def jpeg(self) -> bytes | None:
        """Newest frame as a small JPEG for the kiosk preview."""
        frame = self.latest()
        if frame is None:
            return None
        h, w = frame.shape[:2]
        if w > PREVIEW_WIDTH:
            frame = cv2.resize(frame, (PREVIEW_WIDTH, round(h * PREVIEW_WIDTH / w)))
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
        return buf.tobytes() if ok else None

    def _start_if_stopped(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._frame = None
            self._thread = threading.Thread(target=self._read_loop, name="camera", daemon=True)
            self._thread.start()

    def _read_loop(self) -> None:
        index = int(os.getenv("CAMERA_INDEX", "0"))
        # DirectShow opens webcams much faster than the Windows default; elsewhere let OpenCV pick.
        backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        cap = cv2.VideoCapture(index, backend)
        try:
            if not cap.isOpened():
                return
            # Ask for 720p: barcodes need detail. The camera may silently pick something else.
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            misses = 0
            while time.monotonic() - self._last_used < IDLE_SECONDS:
                ok, frame = cap.read()  # blocks until the next frame (~30 per second)
                if not ok:
                    misses += 1
                    if misses > 50:  # camera unplugged or stopped sending
                        return
                    time.sleep(0.05)
                    continue
                misses = 0
                with self._lock:
                    self._frame = frame
        finally:
            cap.release()
            with self._lock:
                self._frame = None


camera = Camera()
