"""
Cấu hình trung tâm cho server PBL5 Smart Trash Bin.
"""
import os
from pathlib import Path

# Base dirs
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # server/
APP_DIR = BASE_DIR / "app"
STORAGE_DIR = APP_DIR / "storage"
SNAPSHOTS_DIR = STORAGE_DIR / "snapshots"
MODELS_DIR = APP_DIR / "models"

# Tạo thư mục nếu chưa tồn tại
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Model paths
YOLO_MODEL_PATH = str(MODELS_DIR / "yolo11m_best.pt")
EFFICIENTNET_MODEL_PATH = str(MODELS_DIR / "efficientnet_b0_best.pt")

# Camera
CAMERA_INDEX = 0  # webcam mặc định
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720

# Detection
DETECTION_CONFIDENCE_THRESHOLD = 0.35
DETECTION_IOU_THRESHOLD = 0.45
BOX_PADDING_RATIO = 0.12  # nới box thêm 12%

# Classification
CLASSIFICATION_CONFIDENCE_THRESHOLD = 0.60
CLASSIFICATION_INPUT_SIZE = 224
CLASS_NAMES = ["recyclable", "organic", "other"]

# Pipeline smoothing
SMOOTHING_WINDOW = 5  # số frame chốt kết quả
MIN_CONSECUTIVE_FRAMES = 3  # số frame cùng nhãn liên tiếp để chốt

# Server
HOST = "0.0.0.0"
PORT = 8000

# Storage
RESULTS_FILE = str(STORAGE_DIR / "results.json")
MAX_HISTORY = 100  # lưu tối đa 100 kết quả

# Snapshot
MAX_SNAPSHOTS = 50  # lưu tối đa 50 ảnh snapshot

# Labels display (Vietnamese)
LABEL_DISPLAY = {
    "recyclable": "Tái chế ♻️",
    "organic": "Hữu cơ 🌿",
    "other": "Rác khác 🗑️",
}
