%%writefile pbl5_common.py
import gc
import json
import logging
import os
import random
import shutil
import sys
import time
import traceback
import warnings
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageFile

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ImageFile.LOAD_TRUNCATED_IMAGES = True
warnings.filterwarnings("once", message=".*Truncated File Read.*")

def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.benchmark = True

def ensure_run_dirs(cfg: dict) -> dict:
    output_root = Path(cfg["output_root"])
    workdir = Path(cfg["workdir"])

    if cfg["resume"] and cfg["resume_run_dir"]:
        run_root = Path(cfg["resume_run_dir"])
        run_id = run_root.name.replace("run_", "")
    else:
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_root = output_root / f"run_{run_id}"

    paths = {
        "run_id": run_id,
        "run_root": run_root,
        "models_dir": run_root / "models",
        "reports_dir": run_root / "reports",
        "previews_dir": run_root / "previews",
        "logs_dir": run_root / "logs",
        "temp_dir": run_root / "temp",
        "yolo_runs_dir": run_root / "yolo_runs",
        "workdir": workdir,
        "yolo_data_yaml": workdir / "detection_colab.yaml",
        "status_json": run_root / "logs" / "status.json",
        "crash_json": run_root / "logs" / "crash.json",
    }

    for p in paths.values():
        if isinstance(p, Path) and p.suffix == "":
            p.mkdir(parents=True, exist_ok=True)

    return paths

def build_logger(log_path: Path, name: str = "pbl5") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)

    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)

    logger.addHandler(sh)
    logger.addHandler(fh)
    logger.propagate = False
    return logger

def save_json(obj, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def _convert(x):
        if isinstance(x, dict):
            return {str(k): _convert(v) for k, v in x.items()}
        if isinstance(x, list):
            return [_convert(v) for v in x]
        if isinstance(x, tuple):
            return [_convert(v) for v in x]
        if isinstance(x, np.bool_):
            return bool(x)
        if isinstance(x, np.integer):
            return int(x)
        if isinstance(x, np.floating):
            return float(x)
        if isinstance(x, Path):
            return str(x)
        return x

    with open(path, "w", encoding="utf-8") as f:
        json.dump(_convert(obj), f, indent=2, ensure_ascii=False)

def load_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return {} if default is None else default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def write_status(paths: dict, stage: str, **extra) -> None:
    payload = {
        "stage": stage,
        "time": datetime.now().isoformat(timespec="seconds"),
        **extra,
    }
    save_json(payload, paths["status_json"])

def write_crash(paths: dict, where: str, err: BaseException) -> None:
    payload = {
        "where": where,
        "type": type(err).__name__,
        "message": str(err),
        "traceback": traceback.format_exc(),
        "time": datetime.now().isoformat(timespec="seconds"),
    }
    save_json(payload, paths["crash_json"])

def list_images(folder) -> list:
    folder = Path(folder)
    if not folder.exists():
        return []
    files = []
    for ext in IMAGE_EXTS:
        files.extend(folder.rglob(f"*{ext}"))
        files.extend(folder.rglob(f"*{ext.upper()}"))
    return sorted(set(files))

def safe_open_rgb(path):
    path = Path(path)
    with Image.open(path) as img:
        img.load()
        if img.mode == "P" and "transparency" in img.info:
            return img.convert("RGBA").convert("RGB")
        return img.convert("RGB")

def pil_rgb_loader(path):
    return safe_open_rgb(path)

def show_image(path, title=None, figsize=(8, 6)):
    path = Path(path)
    if not path.exists():
        return
    plt.figure(figsize=figsize)
    plt.imshow(safe_open_rgb(path))
    if title:
        plt.title(title)
    plt.axis("off")
    plt.tight_layout()
    plt.show()
    plt.close()

class Timer:
    def __init__(self):
        self.last = time.time()
        self.laps = []

    def lap(self):
        now = time.time()
        dt = now - self.last
        self.laps.append(dt)
        self.last = now
        return dt

    def avg(self):
        return sum(self.laps) / max(len(self.laps), 1)

    def eta(self, done, total):
        return self.avg() * max(total - done, 0)

def cleanup_gpu():
    gc.collect()
    if torch.cuda.is_available():
        try:
            torch.cuda.synchronize()
        except Exception:
            pass
        torch.cuda.empty_cache()
        try:
            torch.cuda.ipc_collect()
        except Exception:
            pass

def gpu_mem_mb() -> float:
    if torch.cuda.is_available():
        return torch.cuda.memory_allocated(0) / 1024**2
    return 0.0

def save_plot(fig, path: Path, dpi=180):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)

def package_run(paths: dict, cfg: dict):
    if not cfg.get("zip_output", False):
        return None
    archive = shutil.make_archive(
        str(Path(cfg["output_root"]) / f"pbl5_run_{paths['run_id']}"),
        "zip",
        root_dir=str(paths["run_root"]),
    )
    return Path(archive)