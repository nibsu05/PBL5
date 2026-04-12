"""
Detect Service: load YOLO11m, detect vật thể rác trong frame.
"""
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from app.core.config import (
    YOLO_MODEL_PATH,
    DETECTION_CONFIDENCE_THRESHOLD,
    DETECTION_IOU_THRESHOLD,
    BOX_PADDING_RATIO,
)

logger = logging.getLogger(__name__)


class DetectService:
    """
    Wrapper quanh YOLO11m để detect và crop vùng rác tốt nhất.
    """

    def __init__(self):
        self._model = None
        self._loaded = False
        self._status_message = "not_loaded"

    def load(self):
        """Load YOLO model. Gọi 1 lần khi server khởi động."""
        try:
            from ultralytics import YOLO

            if not Path(YOLO_MODEL_PATH).exists():
                logger.warning(
                    f"YOLO model not found at {YOLO_MODEL_PATH}. "
                    "Detection is unavailable until the weights are provided."
                )
                self._loaded = False
                self._status_message = "missing_weights"
                return

            self._model = YOLO(YOLO_MODEL_PATH)
            self._loaded = True
            self._status_message = "ready"
            logger.info(f"YOLO model loaded from {YOLO_MODEL_PATH}")

        except ImportError:
            logger.error("ultralytics not installed. Run: pip install ultralytics")
            self._loaded = False
            self._status_message = "missing_dependency"
        except Exception as e:
            logger.error(f"Failed to load YOLO: {e}")
            self._loaded = False
            self._status_message = "load_failed"

    def detect(self, frame: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Chạy YOLO detection trên frame.
        Trả về box tốt nhất (confidence cao nhất) với crop đã nới rộng.
        Nếu không detect được, trả về None.
        """
        if not self._loaded or self._model is None:
            return None

        try:
            results = self._model(
                frame,
                conf=DETECTION_CONFIDENCE_THRESHOLD,
                iou=DETECTION_IOU_THRESHOLD,
                verbose=False,
            )

            best_box = self._get_best_box(results, frame.shape)
            if best_box is None:
                return None

            # Crop với padding
            crop = self._crop_with_padding(frame, best_box)
            return {
                "box": best_box,
                "crop": crop,
                "confidence": best_box["confidence"],
                "model": "yolo11m",
            }

        except Exception as e:
            logger.error(f"Detection error: {e}")
            return None

    def _get_best_box(self, results, shape) -> Optional[Dict]:
        """Chọn box có confidence cao nhất từ kết quả YOLO."""
        h, w = shape[:2]
        best = None
        best_conf = 0.0

        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf > best_conf:
                    xyxy = box.xyxy[0].tolist()
                    best_conf = conf
                    best = {
                        "x1": int(xyxy[0]),
                        "y1": int(xyxy[1]),
                        "x2": int(xyxy[2]),
                        "y2": int(xyxy[3]),
                        "confidence": conf,
                        "class_id": int(box.cls[0]),
                    }

        return best

    def _crop_with_padding(self, frame: np.ndarray, box: Dict) -> np.ndarray:
        """Crop vùng box có nới thêm padding để không bị cắt cụt vật thể."""
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = box["x1"], box["y1"], box["x2"], box["y2"]
        bw = x2 - x1
        bh = y2 - y1
        pad_x = int(bw * BOX_PADDING_RATIO)
        pad_y = int(bh * BOX_PADDING_RATIO)

        x1 = max(0, x1 - pad_x)
        y1 = max(0, y1 - pad_y)
        x2 = min(w, x2 + pad_x)
        y2 = min(h, y2 + pad_y)

        return frame[y1:y2, x1:x2].copy()

    def is_loaded(self) -> bool:
        return self._loaded

    def get_status(self) -> dict:
        device = "cpu"
        try:
            import torch
            if torch.cuda.is_available():
                device = "cuda"
        except ImportError:
            pass

        return {
            "loaded": self._loaded,
            "model_path": YOLO_MODEL_PATH,
            "model_exists": Path(YOLO_MODEL_PATH).exists(),
            "message": self._status_message,
            "device": device,
        }


# Singleton
detect_service = DetectService()
