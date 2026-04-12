"""
Pipeline Service: nối detect và classify, quản lý smoothing theo nhiều frame.
Đây là service trung tâm điều phối toàn bộ pipeline AI.
"""
import time
import asyncio
import logging
from collections import deque
from typing import Any, Dict, Optional

import numpy as np

from app.core.config import (
    SMOOTHING_WINDOW,
    MIN_CONSECUTIVE_FRAMES,
)
from app.services.camera_service import camera_service
from app.services.detect_service import detect_service
from app.services.classify_service import classify_service
from app.services.result_service import result_service
from app.core.websocket_manager import manager

logger = logging.getLogger(__name__)


class PipelineService:
    """
    Vòng lặp inference chính:
    Frame → YOLO detect → crop → EfficientNet classify → smooth → broadcast.
    """

    def __init__(self):
        self._running = False
        self._label_history: deque = deque(maxlen=SMOOTHING_WINDOW)
        self._consecutive_count = 0
        self._last_confirmed_label: Optional[str] = None
        self._frame_count = 0
        self._task: Optional[asyncio.Task] = None

        # Stats
        self._total_detections = 0
        self._total_classifications = 0
        self._last_issue: Optional[str] = None
        self._pipeline_fps = 0.0
        self._last_process_time = 0.0

    def start(self):
        """Khởi động pipeline loop trong asyncio background task."""
        if self._running:
            logger.warning("PipelineService already running.")
            return
        self._running = True
        self._task = asyncio.get_running_loop().create_task(self.run_loop())
        logger.info("PipelineService started.")

    def stop(self):
        """Dừng pipeline loop."""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
        logger.info("PipelineService stopped.")

    async def run_loop(self):
        """Main inference loop. Chạy liên tục trong background task."""
        logger.info("Pipeline inference loop started.")
        current_task = asyncio.current_task()
        if self._task is None:
            self._task = current_task
        try:
            while self._running:
                try:
                    await self._process_one_frame()
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    logger.error(f"Pipeline loop error: {e}")
                
                # Cập nhật thông số FPS
                now = time.time()
                if self._last_process_time > 0:
                    delay = now - self._last_process_time
                    if delay > 0:
                        self._pipeline_fps = 1.0 / delay
                self._last_process_time = now

                await asyncio.sleep(0.1)  # ~10 FPS inference
        except asyncio.CancelledError:
            logger.info("Pipeline inference loop cancelled.")
            raise
        finally:
            if self._task is current_task:
                self._task = None

    def _get_blockers(self) -> list[str]:
        blockers: list[str] = []
        if not camera_service.is_running():
            blockers.append("camera_unavailable")
        if not detect_service.is_loaded():
            blockers.append("detection_model_unavailable")
        if not classify_service.is_loaded():
            blockers.append("classification_model_unavailable")
        return blockers

    async def _process_one_frame(self):
        """Xử lý một frame: detect → classify → smooth → broadcast nếu có kết quả chốt."""
        blockers = self._get_blockers()
        if blockers:
            self._last_issue = blockers[0]
            self._label_history.clear()
            self._consecutive_count = 0
            return

        frame = camera_service.get_frame()
        if frame is None:
            self._last_issue = "waiting_for_frame"
            return

        self._last_issue = None
        self._frame_count += 1

        # Bước 1: Detection
        loop = asyncio.get_running_loop()
        detect_result = await loop.run_in_executor(None, detect_service.detect, frame)
        if detect_result is None:
            self._label_history.clear()
            self._consecutive_count = 0
            return

        self._total_detections += 1
        crop = detect_result["crop"]
        detect_conf = detect_result["confidence"]

        # Bước 2: Classification
        classify_result = await loop.run_in_executor(None, classify_service.classify, crop)
        if classify_result is None:
            # Dưới ngưỡng confidence
            self._label_history.clear()
            self._consecutive_count = 0
            return

        self._total_classifications += 1
        label = classify_result["label"]
        conf = classify_result["confidence"]

        # Bước 3: Smoothing — chốt khi MIN_CONSECUTIVE_FRAMES frame liên tiếp cùng nhãn
        self._label_history.append(label)
        if label == self._last_confirmed_label:
            return  # Tránh broadcast lại cùng kết quả liên tục

        # Đếm consecutive
        recent = list(self._label_history)[-MIN_CONSECUTIVE_FRAMES:]
        if len(recent) == MIN_CONSECUTIVE_FRAMES and all(l == label for l in recent):
            # Chốt kết quả
            self._last_confirmed_label = label
            await self._on_confirmed(frame, detect_result, classify_result)

    async def _on_confirmed(
        self,
        frame: np.ndarray,
        detect_result: Dict[str, Any],
        classify_result: Dict[str, Any],
    ):
        """Khi kết quả đã chốt: lưu snapshot, lưu DB, broadcast WebSocket."""
        label = classify_result["label"]
        confidence = classify_result["confidence"]

        # Lưu snapshot
        snapshot_url = await asyncio.get_event_loop().run_in_executor(
            None, result_service.save_snapshot, detect_result["crop"]
        )

        # Lấy model info
        detect_model = detect_result.get("model", "unknown")
        classify_model = classify_result.get("model", "unknown")

        # Tạo record kết quả
        record = result_service.create_record(
            label=label,
            confidence=confidence,
            detect_confidence=detect_result["confidence"],
            classify_probabilities=classify_result.get("probabilities", {}),
            detect_model=detect_model,
            classify_model=classify_model,
            snapshot_url=snapshot_url,
        )

        # Lưu vào storage
        result_service.save_result(record)

        # Broadcast đến tất cả WebSocket clients
        await manager.broadcast({
            "type": "new_result",
            "data": record,
        })

        logger.info(
            f"✅ CONFIRMED: {label} (conf={confidence:.2f}) | "
            f"Clients: {manager.get_connection_count()}"
        )

    def reset_last_label(self):
        """Reset để pipeline có thể chốt lại kết quả mới."""
        self._last_confirmed_label = None
        self._label_history.clear()

    def is_running(self) -> bool:
        return self._running

    def get_status(self) -> dict:
        blockers = self._get_blockers()
        return {
            "running": self._running,
            "ready_for_inference": self._running and not blockers,
            "blockers": blockers,
            "frame_count": self._frame_count,
            "total_detections": self._total_detections,
            "total_classifications": self._total_classifications,
            "last_confirmed_label": self._last_confirmed_label,
            "current_streak": len(self._label_history),
            "pipeline_fps": round(self._pipeline_fps, 2),
            "last_issue": self._last_issue,
            "smoothing_window": SMOOTHING_WINDOW,
            "min_consecutive_frames": MIN_CONSECUTIVE_FRAMES,
        }


# Singleton
pipeline_service = PipelineService()
