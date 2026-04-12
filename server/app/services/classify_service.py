"""
Classify Service: load EfficientNet-B0, phân loại crop ảnh thành 3 lớp.
"""
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from app.core.config import (
    EFFICIENTNET_MODEL_PATH,
    CLASSIFICATION_CONFIDENCE_THRESHOLD,
    CLASSIFICATION_INPUT_SIZE,
    CLASS_NAMES,
)

logger = logging.getLogger(__name__)


class ClassifyService:
    """
    Wrapper quanh EfficientNet-B0 để phân loại ảnh crop thành 3 lớp:
    recyclable, organic, other.
    """

    def __init__(self):
        self._model = None
        self._transform = None
        self._device = None
        self._loaded = False
        self._status_message = "not_loaded"

    def load(self):
        """Load EfficientNet-B0. Gọi 1 lần khi server khởi động."""
        try:
            import torch
            import torch.nn as nn
            from torchvision import models, transforms

            self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            logger.info(f"Classify device: {self._device}")

            if not Path(EFFICIENTNET_MODEL_PATH).exists():
                logger.warning(
                    f"EfficientNet model not found at {EFFICIENTNET_MODEL_PATH}. "
                    "Classification is unavailable until the weights are provided."
                )
                self._loaded = False
                self._status_message = "missing_weights"
                return

            # Khởi tạo kiến trúc
            model = models.efficientnet_b0(weights=None)
            in_features = model.classifier[1].in_features
            model.classifier[1] = nn.Linear(in_features, len(CLASS_NAMES))

            # Load weights đã train
            state_dict = torch.load(EFFICIENTNET_MODEL_PATH, map_location=self._device)
            model.load_state_dict(state_dict)
            model.eval()
            self._model = model.to(self._device)

            # Transform giống lúc train
            self._transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((CLASSIFICATION_INPUT_SIZE, CLASSIFICATION_INPUT_SIZE)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225],
                ),
            ])

            self._loaded = True
            self._status_message = "ready"
            logger.info(f"EfficientNet-B0 loaded from {EFFICIENTNET_MODEL_PATH}")

        except ImportError:
            logger.error("torch/torchvision not installed.")
            self._loaded = False
            self._status_message = "missing_dependency"
        except Exception as e:
            logger.error(f"Failed to load EfficientNet: {e}")
            self._loaded = False
            self._status_message = "load_failed"

    def classify(self, crop: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Phân loại ảnh crop.
        Returns: dict với label, confidence, probabilities.
        None nếu confidence dưới ngưỡng hoặc lỗi.
        """
        if not self._loaded or self._model is None:
            return None

        try:
            import torch

            # Chuẩn bị input
            img_rgb = crop[:, :, ::-1].copy()  # BGR to RGB
            tensor = self._transform(img_rgb).unsqueeze(0).to(self._device)

            with torch.no_grad():
                outputs = self._model(tensor)
                probs = torch.softmax(outputs, dim=1)[0]

            probs_list = probs.cpu().numpy().tolist()
            class_idx = int(np.argmax(probs_list))
            confidence = float(probs_list[class_idx])
            label = CLASS_NAMES[class_idx]

            if confidence < CLASSIFICATION_CONFIDENCE_THRESHOLD:
                return None  # Dưới ngưỡng → chưa chốt

            return {
                "label": label,
                "confidence": round(confidence, 4),
                "probabilities": {
                    cls: round(p, 4)
                    for cls, p in zip(CLASS_NAMES, probs_list)
                },
                "model": "efficientnet_b0",
            }

        except Exception as e:
            logger.error(f"Classification error: {e}")
            return None

    def is_loaded(self) -> bool:
        return self._loaded

    def get_status(self) -> dict:
        device_str = str(self._device) if self._device else "unknown"
        torch_available = False
        try:
            import torch

            torch_available = True
            if self._device is None:
                device_str = str(torch.device("cuda" if torch.cuda.is_available() else "cpu"))
        except ImportError:
            torch_available = False

        return {
            "loaded": self._loaded,
            "model_path": EFFICIENTNET_MODEL_PATH,
            "model_exists": Path(EFFICIENTNET_MODEL_PATH).exists(),
            "device": device_str,
            "classes": CLASS_NAMES,
            "torch_available": torch_available,
            "message": self._status_message,
        }


# Singleton
classify_service = ClassifyService()
