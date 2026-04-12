"""
Cấu hình cho Raspberry Pi client.
"""


class RasConfig:
    # Server
    server_ip: str = "192.168.1.10"  # Sửa theo IP thực của server trong LAN
    server_port: int = 8000
    server_url: str = f"http://{server_ip}:{server_port}"

    # Camera
    camera_index: int = 0
    width: int = 640
    height: int = 480
    fps: int = 10

    # Gửi frame interval (giây)
    send_interval: float = 0.1
