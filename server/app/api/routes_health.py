"""
API routes: /health — kiểm tra trạng thái server, camera, model.
"""
from fastapi import APIRouter

from app.core.websocket_manager import manager, video_manager
from app.services.camera_service import camera_service
from app.services.detect_service import detect_service
from app.services.classify_service import classify_service
from app.services.pipeline_service import pipeline_service

router = APIRouter()


@router.get("/health", tags=["Health"])
async def health_check():
    """Kiểm tra trạng thái toàn bộ hệ thống."""
    camera_status = camera_service.get_status()
    detection_status = detect_service.get_status()
    classification_status = classify_service.get_status()
    pipeline_status = pipeline_service.get_status()

    issues = []
    if not camera_status.get("running"):
        issues.append("camera_unavailable")
    if not detection_status.get("loaded"):
        issues.append("detection_model_unavailable")
    if not classification_status.get("loaded"):
        issues.append("classification_model_unavailable")
    if not pipeline_status.get("running"):
        issues.append("pipeline_stopped")

    ready_for_inference = (
        camera_status.get("running") is True
        and detection_status.get("loaded") is True
        and classification_status.get("loaded") is True
        and pipeline_status.get("running") is True
    )

    if ready_for_inference:
        status = "ok"
    elif (
        camera_status.get("running")
        or detection_status.get("loaded")
        or classification_status.get("loaded")
        or pipeline_status.get("running")
    ):
        status = "degraded"
    else:
        status = "error"

    return {
        "status": status,
        "ready_for_inference": ready_for_inference,
        "issues": issues,
        "components": {
            "camera": camera_status,
            "detection_model": detection_status,
            "classification_model": classification_status,
            "pipeline": pipeline_status,
        },
        "connections": {
            "realtime_websocket_clients": manager.get_connection_count(),
            "video_websocket_clients": video_manager.get_connection_count(),
        },
    }
