"""
WebSocket connection manager cho PBL5.
Quản lý danh sách clients đang kết nối và broadcast dữ liệu realtime.
"""
import json
import asyncio
from typing import List, Dict, Any
from fastapi import WebSocket
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Quản lý nhiều WebSocket client đồng thời."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Chấp nhận kết nối mới và thêm vào danh sách."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"Client connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Xóa client khỏi danh sách khi ngắt."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"Client disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        """Gửi message đến một client cụ thể."""
        try:
            await websocket.send_text(json.dumps(message, ensure_ascii=False))
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message đến tất cả clients đang kết nối."""
        if not self.active_connections:
            return

        disconnected = []
        text = json.dumps(message, ensure_ascii=False)

        for connection in self.active_connections:
            try:
                await connection.send_text(text)
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected.append(connection)

        # Cleanup disconnected clients
        for conn in disconnected:
            self.disconnect(conn)

    def get_connection_count(self) -> int:
        """Trả về số lượng client đang kết nối."""
        return len(self.active_connections)


# Singleton instance
manager = ConnectionManager()

class VideoConnectionManager:
    """Quản lý các kết nối WebSocket chuyên dùng để stream video nhị phân."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Chấp nhận kết nối mới và thêm vào danh sách."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"Video Client connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Xóa client khỏi danh sách khi ngắt."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"Video Client disconnected. Total: {len(self.active_connections)}")

    async def broadcast_bytes(self, data: bytes):
        """Broadcast video frame (bytes) đến tất cả clients đang kết nối."""
        if not self.active_connections:
            return

        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_bytes(data)
            except Exception as e:
                logger.warning(f"Failed to send video bytes to client: {e}")
                disconnected.append(connection)

        # Cleanup disconnected clients
        for conn in disconnected:
            self.disconnect(conn)

    def get_connection_count(self) -> int:
        """Trả về số lượng video clients đang kết nối."""
        return len(self.active_connections)

video_manager = VideoConnectionManager()
