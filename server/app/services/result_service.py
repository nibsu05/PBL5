import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from app.core.config import SNAPSHOTS_DIR, MAX_HISTORY, LABEL_DISPLAY
from app.storage.database import get_db_connection

logger = logging.getLogger(__name__)

class ResultService:
    """Quản lý kết quả nhận diện và ảnh snapshot, lưu trữ bằng SQLite."""

    def __init__(self):
        self._sync_snapshots()

    def create_record(
        self,
        label: str,
        confidence: float,
        detect_confidence: float,
        classify_probabilities: Dict[str, float],
        detect_model: str = "unknown",
        classify_model: str = "unknown",
        snapshot_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        ts = datetime.now()
        timestamp_ms = int(ts.timestamp() * 1000)
        return {
            "id": str(timestamp_ms),
            "label": label,
            "label_display": LABEL_DISPLAY.get(label, label),
            "confidence": confidence,
            "detect_confidence": detect_confidence,
            "probabilities": json.dumps(classify_probabilities), # store as string in DB
            "detect_model": detect_model,
            "classify_model": classify_model,
            "timestamp": ts.isoformat(),
            "timestamp_ms": timestamp_ms,
            "date": ts.strftime("%Y-%m-%d"),
            "time": ts.strftime("%H:%M:%S"),
            "snapshot_url": snapshot_url,
        }

    def save_result(self, record: Dict[str, Any]):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO detections (
                    id, label, label_display, confidence, detect_confidence, 
                    probabilities, detect_model, classify_model, snapshot_url, timestamp, timestamp_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                record["id"], record["label"], record["label_display"],
                record["confidence"], record["detect_confidence"],
                record["probabilities"], record["detect_model"],
                record["classify_model"], record["snapshot_url"],
                record["timestamp"], record["timestamp_ms"]
            ))
            conn.commit()
            
            # Prune old records to keep max limit
            cursor.execute('SELECT id, snapshot_url FROM detections ORDER BY timestamp_ms DESC OFFSET ?', (MAX_HISTORY,))
            old_rows = cursor.fetchall()
            if old_rows:
                old_ids = [row['id'] for row in old_rows]
                placeholders = ','.join(['?']*len(old_ids))
                cursor.execute(f'DELETE FROM detections WHERE id IN ({placeholders})', old_ids)
                conn.commit()
                
                # delete corresponding snapshots
                for row in old_rows:
                    self._delete_snapshot_url(row['snapshot_url'])
                    
            conn.close()
            logger.debug(f"Saved result {record['label']} to DB.")
        except Exception as e:
            logger.error(f"Failed to save result to DB: {e}")

    def save_snapshot(self, crop: np.ndarray) -> Optional[str]:
        try:
            ts = int(time.time() * 1000)
            filename = f"snap_{ts}.jpg"
            filepath = Path(SNAPSHOTS_DIR) / filename
            success = cv2.imwrite(str(filepath), crop, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not success:
                raise RuntimeError(f"Could not write snapshot to {filepath}")
            return f"/snapshots/{filename}"
        except Exception as e:
            logger.error(f"Failed to save snapshot: {e}")
            return None

    def _delete_snapshot_url(self, snapshot_url: Optional[str]):
        if not snapshot_url: return
        name = Path(snapshot_url).name
        if not name: return
        snapshot_path = Path(SNAPSHOTS_DIR) / name
        try:
            if snapshot_path.exists():
                snapshot_path.unlink()
        except Exception as e:
            logger.warning(f"Snapshot delete error: {e}")

    def _sync_snapshots(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT snapshot_url FROM detections WHERE snapshot_url IS NOT NULL')
            valid_urls = [row['snapshot_url'] for row in cursor.fetchall()]
            conn.close()
            
            keep_names = {Path(url).name for url in valid_urls}
            files = Path(SNAPSHOTS_DIR).glob("snap_*.jpg")
            
            for file_path in files:
                if file_path.name not in keep_names:
                    file_path.unlink()
        except Exception as e:
            logger.warning(f"Snapshot sync error: {e}")

    def _row_to_dict(self, dict_row: Dict):
        # Convert sqlite3.Row / Dict back to expected API format
        res = dict(dict_row)
        try:
            res["probabilities"] = json.loads(res["probabilities"]) if res["probabilities"] else {}
        except:
            res["probabilities"] = {}
            
        try:
            ts = datetime.fromisoformat(res["timestamp"])
            res["date"] = ts.strftime("%Y-%m-%d")
            res["time"] = ts.strftime("%H:%M:%S")
        except:
            res["date"] = ""
            res["time"] = ""
        return res

    def get_latest(self) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM detections ORDER BY timestamp_ms DESC LIMIT 1')
        row = cursor.fetchone()
        conn.close()
        
        if row: return self._row_to_dict(dict(row))
        return None

    def get_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM detections ORDER BY timestamp_ms DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(dict(row)) for row in rows]

    def get_stats(self) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as total FROM detections')
        total = cursor.fetchone()['total'] or 0
        
        counts = {"recyclable": 0, "organic": 0, "other": 0}
        
        cursor.execute('SELECT label, COUNT(*) as count FROM detections GROUP BY label')
        for row in cursor.fetchall():
            if row['label'] in counts:
                counts[row['label']] = row['count']
                
        conn.close()
        
        return {
            "total": total,
            "counts": counts,
            "percentages": {
                k: round(v / total * 100, 1) if total > 0 else 0
                for k, v in counts.items()
            },
        }

    def clear(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM detections')
        conn.commit()
        conn.close()
        self._sync_snapshots()
        logger.info("All results cleared.")

result_service = ResultService()
