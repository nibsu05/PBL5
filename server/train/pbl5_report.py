%%writefile pbl5_report.py
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import torch
from sklearn.metrics import classification_report, confusion_matrix
from torch import nn
from ultralytics import YOLO

from pbl5_common import cleanup_gpu, gpu_mem_mb, list_images, save_json, save_plot, write_crash

def _load_efficientnet_model(cfg: dict, bundle: dict, ckpt_path: Path, device):
    model = bundle["build_model"](weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, bundle["num_classes"])
    ck = torch.load(ckpt_path, map_location=device)
    model.load_state_dict(ck["state_dict"])
    model = model.to(device)
    model.eval()
    return model, ck

def evaluate_efficientnet(cfg: dict, paths: dict, bundle: dict, logger):
    ckpt_best = paths["models_dir"] / f"{cfg['effi_model_name']}_best.pt"
    if not ckpt_best.exists():
        raise FileNotFoundError(f"Best checkpoint not found: {ckpt_best}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, ck = _load_efficientnet_model(cfg, bundle, ckpt_best, device)

    history = ck.get("history", [])
    history_df = pd.DataFrame(history)
    if not history_df.empty:
        history_df.to_csv(paths["reports_dir"] / "efficientnet_history.csv", index=False)

        fig, axes = plt.subplots(1, 2, figsize=(12, 4))
        axes[0].plot(history_df.index, history_df["tl"], label="train")
        axes[0].plot(history_df.index, history_df["vl"], label="val")
        axes[0].set_title("Loss")
        axes[0].legend()

        axes[1].plot(history_df.index, history_df["ta"], label="train")
        axes[1].plot(history_df.index, history_df["va"], label="val")
        axes[1].set_title("Accuracy")
        axes[1].legend()

        save_plot(fig, paths["previews_dir"] / "efficientnet_curves.png")

    def run_eval(loader, split_name):
        if loader is None:
            return None

        total_loss, total_correct, total_items = 0.0, 0, 0
        preds, labels = [], []
        criterion = nn.CrossEntropyLoss()

        with torch.no_grad():
            for x, y in loader:
                x = x.to(device, non_blocking=True)
                y = y.to(device, non_blocking=True)

                with torch.amp.autocast("cuda", enabled=torch.cuda.is_available()):
                    out = model(x)
                    loss = criterion(out, y)

                pred = out.argmax(1)
                bs = x.size(0)
                total_loss += loss.item() * bs
                total_correct += (pred == y).sum().item()
                total_items += bs
                preds.extend(pred.cpu().tolist())
                labels.extend(y.cpu().tolist())

        report = classification_report(labels, preds, target_names=bundle["class_names"], output_dict=True, zero_division=0)
        cm = confusion_matrix(labels, preds)

        save_json(report, paths["reports_dir"] / f"effi_{split_name}_report.json")
        cmdf = pd.DataFrame(cm, index=bundle["class_names"], columns=bundle["class_names"])
        cmdf.to_csv(paths["reports_dir"] / f"effi_{split_name}_cm.csv")

        fig, ax = plt.subplots(figsize=(6, 5))
        sns.heatmap(cmdf, annot=True, fmt="d", cmap="Blues", ax=ax)
        ax.set_title(f"{split_name} Confusion Matrix")
        save_plot(fig, paths["previews_dir"] / f"effi_{split_name}_cm.png")

        acc = total_correct / max(total_items, 1)
        loss = total_loss / max(total_items, 1)
        logger.info(f"{split_name}: acc={acc:.4f} loss={loss:.4f}")
        return {"acc": float(acc), "loss": float(loss)}

    val_metrics = run_eval(bundle["val_loader"], "val")
    test_metrics = run_eval(bundle["test_loader"], "test") if bundle["test_loader"] is not None else None

    preview_loader = bundle["test_loader"] if bundle["test_loader"] is not None else bundle["val_loader"]
    preview_items = []
    mean = torch.tensor(bundle["mean"]).view(3, 1, 1)
    std = torch.tensor(bundle["std"]).view(3, 1, 1)

    with torch.no_grad():
        for x, y in preview_loader:
            pred = model(x.to(device)).argmax(1).cpu().tolist()
            for it, pi, ti in zip(x.cpu(), pred, y.tolist()):
                preview_items.append((it, pi, ti))
                if len(preview_items) >= min(12, cfg["sample_preview_count"]):
                    break
            if len(preview_items) >= min(12, cfg["sample_preview_count"]):
                break

    if preview_items:
        cols = min(4, len(preview_items))
        rows = math.ceil(len(preview_items) / cols)
        fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 4 * rows))
        axes = np.atleast_1d(axes).reshape(rows, cols)

        for ax in axes.flat:
            ax.axis("off")

        for ax, (it, pi, ti) in zip(axes.flat, preview_items):
            img = torch.clamp(it * std + mean, 0, 1).permute(1, 2, 0).numpy()
            ax.imshow(img)
            ax.set_title(
                f"T:{bundle['class_names'][ti]} | P:{bundle['class_names'][pi]}",
                color="green" if pi == ti else "red",
            )

        save_plot(fig, paths["previews_dir"] / "effi_predictions.png")

    summary = {
        "status": "success",
        "model": cfg["effi_model_name"],
        "best_val_acc": float(ck.get("best_val_acc", -1.0)),
        "val_acc": None if val_metrics is None else val_metrics["acc"],
        "test_acc": None if test_metrics is None else test_metrics["acc"],
        "checkpoint": str(ckpt_best),
        "gpu_mem_after_eval_mb": round(gpu_mem_mb(), 2),
    }
    save_json(summary, paths["reports_dir"] / "efficientnet_summary.json")
    cleanup_gpu()
    return summary

def evaluate_yolo(cfg: dict, paths: dict, info: dict, logger):
    best_pt = paths["models_dir"] / f"{Path(cfg['yolo_model_name']).stem}_best.pt"
    if not best_pt.exists():
        raise FileNotFoundError(f"YOLO best checkpoint not found: {best_pt}")

    device = 0 if torch.cuda.is_available() else "cpu"
    eval_split = "test" if len(list_images(info["detection_root"] / "test" / "images")) > 0 else "val"
    run_name = f"yolo_{Path(cfg['yolo_model_name']).stem}_{cfg['yolo_image_size']}"
    model = YOLO(str(best_pt))

    try:
        metrics = model.val(
            data=str(paths["yolo_data_yaml"]),
            split=eval_split,
            project=str(paths["yolo_runs_dir"]),
            name=f"{run_name}_{eval_split}",
            device=device,
            exist_ok=True,
            plots=True,
        )

        summary = {
            "status": "success",
            "model": cfg["yolo_model_name"],
            "eval_split": eval_split,
            "map50": float(metrics.box.map50),
            "map50_95": float(metrics.box.map),
            "precision": float(metrics.box.mp),
            "recall": float(metrics.box.mr),
            "weights": str(best_pt),
        }
        save_json(summary, paths["reports_dir"] / "yolo_summary.json")
        logger.info(json.dumps(summary, indent=2))

        sample_images = [str(p) for p in list_images(info["detection_root"] / eval_split / "images")[: min(8, cfg["sample_preview_count"])]]
        if sample_images:
            model.predict(
                source=sample_images,
                conf=cfg["yolo_conf"],
                save=True,
                project=str(paths["yolo_runs_dir"]),
                name=f"{run_name}_{eval_split}_pred",
                device=device,
                exist_ok=True,
                verbose=False,
            )

        return summary

    except Exception as e:
        write_crash(paths, "yolo_eval_failed", e)
        logger.exception("YOLO evaluation failed")
        raise
    finally:
        try:
            del model
        except Exception:
            pass
        cleanup_gpu()

def build_artifact_manifest(paths: dict, cls_result: dict, det_result: dict):
    manifest = {
        "run_id": paths["run_id"],
        "cls": cls_result,
        "det": det_result,
        "models": [str(p) for p in sorted(paths["models_dir"].glob("*")) if p.is_file()],
        "reports": [str(p) for p in sorted(paths["reports_dir"].rglob("*")) if p.is_file()],
        "previews": [str(p) for p in sorted(paths["previews_dir"].rglob("*")) if p.is_file()],
    }
    save_json(manifest, paths["run_root"] / "manifest.json")
    return manifest