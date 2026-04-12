%%writefile pbl5_train_yolo.py
from pathlib import Path
import shutil

import torch
from ultralytics import YOLO

from pbl5_common import cleanup_gpu, save_json, write_crash, write_status

def train_yolo(cfg: dict, paths: dict, info: dict, logger):
    if not info["det_ready"]:
        raise RuntimeError("Detection data is not ready for YOLO")

    cleanup_gpu()
    device = 0 if torch.cuda.is_available() else "cpu"
    run_name = f"yolo_{Path(cfg['yolo_model_name']).stem}_{cfg['yolo_image_size']}"
    yolo = YOLO(cfg["yolo_model_name"])
    local_last = paths["yolo_runs_dir"] / run_name / "weights" / "last.pt"
    resume_flag = bool(cfg["resume"] and local_last.exists())

    try:
        write_status(paths, "yolo_train", model=cfg["yolo_model_name"], resume=resume_flag)
        yolo.train(
            data=str(paths["yolo_data_yaml"]),
            epochs=cfg["yolo_epochs"],
            imgsz=cfg["yolo_image_size"],
            batch=cfg["yolo_batch_size"],
            workers=cfg["yolo_workers"],
            patience=cfg["yolo_patience"],
            project=str(paths["yolo_runs_dir"]),
            name=run_name,
            device=device,
            exist_ok=True,
            plots=True,
            resume=resume_flag,
            verbose=True,
        )

        run_root = paths["yolo_runs_dir"] / run_name
        best_src = run_root / "weights" / "best.pt"
        last_src = run_root / "weights" / "last.pt"
        best_dst = paths["models_dir"] / f"{Path(cfg['yolo_model_name']).stem}_best.pt"
        last_dst = paths["models_dir"] / f"{Path(cfg['yolo_model_name']).stem}_last.pt"

        if best_src.exists():
            shutil.copy2(best_src, best_dst)
        if last_src.exists():
            shutil.copy2(last_src, last_dst)

        summary = {
            "status": "success",
            "model": cfg["yolo_model_name"],
            "run_name": run_name,
            "best_checkpoint": str(best_dst) if best_dst.exists() else None,
            "last_checkpoint": str(last_dst) if last_dst.exists() else None,
        }
        save_json(summary, paths["reports_dir"] / "yolo_train_summary.json")
        write_status(paths, "yolo_done", run_name=run_name)
        return summary

    except Exception as e:
        write_crash(paths, "yolo_failed", e)
        logger.exception("YOLO training failed")
        raise
    finally:
        try:
            del yolo
        except Exception:
            pass
        cleanup_gpu()