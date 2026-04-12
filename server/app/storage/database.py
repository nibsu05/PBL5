import sqlite3
import logging
from pathlib import Path

from app.core.config import STORAGE_DIR

logger = logging.getLogger(__name__)

DB_PATH = STORAGE_DIR / "smartbin.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Bảng Users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'teacher',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Bảng Detections
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS detections (
                id TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                label_display TEXT NOT NULL,
                confidence REAL,
                detect_confidence REAL,
                probabilities TEXT,
                detect_model TEXT,
                classify_model TEXT,
                snapshot_url TEXT,
                timestamp TEXT,
                timestamp_ms INTEGER
            )
        ''')
        
        # Tạo tài khoản giáo viên mặc định nếu trống
        cursor.execute('SELECT COUNT(*) FROM users')
        if cursor.fetchone()[0] == 0:
            from app.core.security import get_password_hash
            default_pass = get_password_hash("teacher123")
            cursor.execute(
                'INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                ("teacher", default_pass, "teacher")
            )
            logger.info("Created default account: username='teacher', password='teacher123'")
            
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
