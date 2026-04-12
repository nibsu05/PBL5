import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional

# Lưu giữ token trong bộ nhớ cho mạng LAN
_active_tokens = {}

def get_password_hash(password: str) -> str:
    """Tạo mã băm MD5/SHA256 đơn giản (cho mạng local)."""
    h = hashlib.sha256()
    h.update(password.encode('utf-8'))
    return h.hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return get_password_hash(plain_password) == hashed_password

def create_access_token(username: str) -> str:
    token = secrets.token_hex(32)
    _active_tokens[token] = {
        "username": username,
        "expires": datetime.now() + timedelta(days=30)
    }
    return token

def verify_token(token: str) -> bool:
    info = _active_tokens.get(token)
    if not info:
        return False
    if datetime.now() > info["expires"]:
        del _active_tokens[token]
        return False
    return True

def get_username_from_token(token: str) -> Optional[str]:
    if verify_token(token):
        return _active_tokens[token]["username"]
    return None
