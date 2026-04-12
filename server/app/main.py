"""
PBL5 Smart Trash Bin — FastAPI Main Application.

Khởi động:
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

Truy cập LAN:
    http://<IP_may_chu>:8000
    ws://<IP_may_chu>:8000/stream
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
import socket

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import SNAPSHOTS_DIR, HOST, PORT
from app.api.routes_health import router as health_router
from app.api.routes_results import router as results_router
from app.api.routes_stream import router as stream_router
from app.api.routes_auth import router as auth_router
from app.api.routes_users import router as users_router
from app.storage.database import init_db
from app.services.camera_service import camera_service
from app.services.detect_service import detect_service
from app.services.classify_service import classify_service
from app.services.pipeline_service import pipeline_service

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

class DiscoveryProtocol(asyncio.DatagramProtocol):
    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        message = data.decode('utf-8', errors='ignore').strip()
        if message == "DISCOVER_PBL5_SERVER":
            logger.info(f"Received discovery request from {addr}")
            self.transport.sendto(b"PBL5_SERVER_HERE", addr)

async def video_stream_loop():
    """Liên tục lấy frame từ camera, nén JPEG và broadcast qua WebSocket."""
    import cv2
    from app.core.websocket_manager import video_manager
    logger.info("Video stream loop started (24fps).")
    while True:
        try:
            await asyncio.sleep(1 / 24.0)  # ~24 fps
            
            if not video_manager.active_connections:
                continue
                
            frame = camera_service.get_frame()
            if frame is None:
                continue

            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 85]  # Chất lượng tốt, cân bằng dung lượng
            success, buffer = cv2.imencode('.jpg', frame, encode_param)
            
            if success:
                await video_manager.broadcast_bytes(buffer.tobytes())
                
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in video stream loop: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle: khởi động và dọn dẹp tài nguyên."""
    # === STARTUP ===
    logger.info("🚀 PBL5 Server starting...")

    # Start UDP Discovery Server
    loop = asyncio.get_running_loop()
    try:
        transport, protocol = await loop.create_datagram_endpoint(
            lambda: DiscoveryProtocol(),
            local_addr=("0.0.0.0", 8888),
            allow_broadcast=True
        )
        logger.info("UDP Discovery server listening on port 8888")
    except Exception as e:
        logger.error(f"Failed to start UDP Discovery server: {e}")
        transport = None

    # Init database
    init_db()

    # Load models
    logger.info("Loading AI models...")
    detect_service.load()
    classify_service.load()

    # Khởi động camera
    logger.info("Starting camera...")
    try:
        camera_service.start()
    except RuntimeError as e:
        logger.warning(f"Camera could not start: {e}. Pipeline will run without real camera.")

    # Khởi động pipeline
    pipeline_service.start()

    # Chạy video loop trong background
    loop = asyncio.get_event_loop()
    video_task = loop.create_task(video_stream_loop())

    logger.info("✅ PBL5 Server ready!")
    logger.info(f"   → API docs: http://localhost:{PORT}/docs")
    logger.info(f"   → WebSocket: ws://localhost:{PORT}/stream")

    yield

    # === SHUTDOWN ===
    logger.info("Shutting down PBL5 Server...")
    pipeline_service.stop()
    video_task.cancel()
    camera_service.stop()
    if transport:
        transport.close()
    logger.info("Server stopped cleanly.")


# Tạo ứng dụng FastAPI
app = FastAPI(
    title="PBL5 Smart Trash Bin API",
    description=(
        "Backend AI cho hệ thống thùng rác thông minh trường tiểu học. "
        "Nhận diện và phân loại rác theo 3 lớp: recyclable, organic, other."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — cho phép client Flutter Web hoặc browser khác trong LAN truy cập
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong LAN, mở hoàn toàn; production cần giới hạn
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (snapshot images)
Path(SNAPSHOTS_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/snapshots", StaticFiles(directory=str(SNAPSHOTS_DIR)), name="snapshots")

# Đăng ký các router
app.include_router(health_router)
app.include_router(results_router)
app.include_router(stream_router)
app.include_router(auth_router)
app.include_router(users_router)


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint — thông tin hệ thống."""
    return {
        "system": "PBL5 Smart Trash Bin",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "latest_result": "/results/latest",
            "history": "/results/history",
            "stats": "/results/stats",
            "websocket": "/stream",
            "docs": "/docs",
            "snapshots": "/snapshots/<filename>",
        },
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
