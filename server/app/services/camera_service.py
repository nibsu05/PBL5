"""
Camera Service: mở webcam, đọc frame liên tục cho pipeline.
"""
import cv2
import threading
import logging
from typing import Optional
import numpy as np
from app.core.config import CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT

logger = logging.getLogger(__name__)


class CameraService:
    """
    Quản lý vòng đời webcam: mở, đọc frame liên tục, đóng.
    Thread-safe: frame mới nhất luôn sẵn sàng để pipeline lấy.
    """

    def __init__(self):
        self._cap: Optional[cv2.VideoCapture] = None
        self._frame: Optional[np.ndarray] = None
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def start(self):
        """Khởi động camera và vòng đọc frame trong background thread."""
        if self._running:
            logger.warning("CameraService already running.")
            return

        self._cap = cv2.VideoCapture(CAMERA_INDEX)
        if not self._cap.isOpened():
            raise RuntimeError(f"Cannot open camera index {CAMERA_INDEX}")

        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info(f"CameraService started: index={CAMERA_INDEX}, {CAMERA_WIDTH}x{CAMERA_HEIGHT}")

    def _loop(self):
        """Vòng đọc frame từ webcam liên tục."""
        while self._running:
            if self._cap and self._cap.isOpened():
                ret, frame = self._cap.read()
                if ret:
                    with self._lock:
                        self._frame = frame
                else:
                    logger.warning("Failed to read frame from camera.")

    def get_frame(self) -> Optional[np.ndarray]:
        """Trả về frame mới nhất (thread-safe). None nếu chưa có frame."""
        with self._lock:
            if self._frame is None:
                return None
            return self._frame.copy()

    def stop(self):
        """Dừng camera và giải phóng tài nguyên."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self._cap:
            self._cap.release()
            self._cap = None
        logger.info("CameraService stopped.")

    def is_running(self) -> bool:
        return self._running

    def get_status(self) -> dict:
        return {
            "running": self._running,
            "has_frame": self._frame is not None,
            "camera_index": CAMERA_INDEX,
            "resolution": f"{CAMERA_WIDTH}x{CAMERA_HEIGHT}",
        }


# Singleton
camera_service = CameraService()
