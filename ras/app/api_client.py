"""
API Client cho Raspberry Pi — gửi dữ liệu lên server.
"""
import aiohttp
import logging
import numpy as np
import cv2

logger = logging.getLogger(__name__)


class ApiClient:
    """HTTP client để Pi giao tiếp với server FastAPI."""

    def __init__(self, config):
        self._config = config

    async def check_health(self) -> bool:
        """Kiểm tra server có online không."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self._config.server_url}/health",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    async def send_frame(self, frame: np.ndarray) -> bool:
        """
        (Giai đoạn sau) Gửi frame JPEG lên server để inference.
        Hiện tại server tự đọc webcam, chức năng này chờ tích hợp Pi thật.
        """
        try:
            _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            data = aiohttp.FormData()
            data.add_field(
                "file",
                buf.tobytes(),
                content_type="image/jpeg",
                filename="frame.jpg",
            )
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self._config.server_url}/infer",
                    data=data,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        return True
                    logger.warning(f"Server returned {resp.status}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send frame: {e}")
            return False
