"""
API routes: /stream — WebSocket endpoint cho realtime updates.
"""
import asyncio
import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.websocket_manager import manager
from app.services.result_service import result_service
from app.services.pipeline_service import pipeline_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/stream")
async def websocket_stream(websocket: WebSocket):
    """
    WebSocket endpoint cho realtime updates.
    Client kết nối → nhận ngay kết quả mới nhất → tiếp tục nhận broadcast khi có kết quả mới.
    """
    await manager.connect(websocket)
    try:
        # Gửi kết quả mới nhất ngay khi client kết nối
        latest = result_service.get_latest()
        if latest:
            await manager.send_personal_message(
                {"type": "initial", "data": latest}, websocket
            )

        # Gửi trạng thái pipeline
        await manager.send_personal_message(
            {"type": "status", "data": pipeline_service.get_status()}, websocket
        )

        # Giữ kết nối; client có thể gửi ping
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                msg = json.loads(data)

                if msg.get("type") == "ping":
                    await manager.send_personal_message(
                        {"type": "pong", "timestamp": msg.get("timestamp")}, websocket
                    )
                elif msg.get("type") == "reset":
                    pipeline_service.reset_last_label()
                    await manager.send_personal_message(
                        {"type": "reset_ack"}, websocket
                    )
                    await manager.send_personal_message(
                        {"type": "status", "data": pipeline_service.get_status()}, websocket
                    )

            except asyncio.TimeoutError:
                # Gửi heartbeat
                await manager.send_personal_message(
                    {"type": "heartbeat"}, websocket
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket client disconnected.")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

@router.websocket("/video_stream")
async def video_stream(websocket: WebSocket):
    """
    WebSocket endpoint chuyên dụng cho live video feed.
    Client kết nối để nhận các frame JPEG nhị phân (binary bytes) liên tục.
    """
    from app.core.websocket_manager import video_manager
    await video_manager.connect(websocket)
    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break

            text = message.get("text")
            if not text:
                continue

            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                continue

            if payload.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        video_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"Video WebSocket error: {e}")
        video_manager.disconnect(websocket)
    else:
        video_manager.disconnect(websocket)
