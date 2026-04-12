"""
Raspberry Pi main — gửi ảnh từ camera Pi lên server.
Giai đoạn hiện tại: dùng webcam laptop, để sẵn code cho Pi sau này.
"""
import asyncio
import logging
import time
from ras.app.camera import PiCamera
from ras.app.api_client import ApiClient
from ras.app.config import RasConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    logger.info("🍓 Raspberry Pi Client starting...")
    config = RasConfig()
    camera = PiCamera(config)
    client = ApiClient(config)

    # Kiểm tra server online
    if not await client.check_health():
        logger.error(f"Server not reachable at {config.server_url}")
        return

    logger.info(f"Server online at {config.server_url}")
    camera.start()

    try:
        while True:
            frame = camera.get_frame()
            if frame is not None:
                # Giai đoạn hiện tại: server tự đọc webcam
                # Giai đoạn sau: gửi frame lên server để inference
                # await client.send_frame(frame)
                pass
            await asyncio.sleep(0.1)
    except KeyboardInterrupt:
        logger.info("Stopping...")
    finally:
        camera.stop()


if __name__ == "__main__":
    asyncio.run(main())
