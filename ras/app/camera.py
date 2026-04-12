"""
Camera wrapper cho Raspberry Pi (hoặc webcam laptop làm PI giả).
"""
import cv2
import threading
import logging
from typing import Optional
import numpy as np

logger = logging.getLogger(__name__)


class PiCamera:
    """
    Camera service cho Raspberry Pi.
    Giai đoạn hiện tại: dùng cv2 với webcam thường.
    Giai đoạn sau: thay bằng picamera2 cho Pi Camera Module.
    """

    def __init__(self, config):
        self._config = config
        self._cap: Optional[cv2.VideoCapture] = None
        self._frame: Optional[np.ndarray] = None
        self._lock = threading.Lock()
        self._running = False

    def start(self):
        self._cap = cv2.VideoCapture(self._config.camera_index)
        if not self._cap.isOpened():
            raise RuntimeError("Cannot open camera")
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._config.width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config.height)
        self._running = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()
        logger.info("PiCamera started.")

    def _loop(self):
        while self._running:
            ret, frame = self._cap.read()
            if ret:
                with self._lock:
                    self._frame = frame

    def get_frame(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._frame.copy() if self._frame is not None else None

    def stop(self):
        self._running = False
        if self._cap:
            self._cap.release()
        logger.info("PiCamera stopped.")
