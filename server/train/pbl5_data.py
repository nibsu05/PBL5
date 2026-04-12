%%writefile pbl5_data.py
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import yaml
from torchvision import datasets, models, transforms
from torchvision.transforms import InterpolationMode

from pbl5_common import cleanup_gpu, list_images, pil_rgb_loader, save_json, save_plot

def _safe_read_yaml(path):
    path = Path(path)
    if not path.exists():
        return {}
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}

def _normalize_names(raw_names):
    if isinstance(raw_names, list):
        return {i: v for i, v in enumerate(raw_names)}
    if isinstance(raw_names, dict):
        try:
            return {int(k): v for k, v in raw_names.items()}
        except Exception:
            return raw_names
    return {0: "waste"}

def _to_abs_path(p, base):
    if p is None:
        return None
    p = Path(str(p))
    if p.is_absolute():
        return p
    return Path(base) / p

def resolve_detection_layout(detection_root):
    detection_root = Path(detection_root)
    info = {
        "mode": "missing",
        "source_yaml": detection_root / "data.yaml",
        "names": {0: "waste"},
        "nc": 1,
        "splits": {
            "train": {"images": detection_root / "train" / "images", "labels": detection_root / "train" / "labels"},
            "val":   {"images": detection_root / "val" / "images",   "labels": detection_root / "val" / "labels"},
            "test":  {"images": detection_root / "test" / "images",  "labels": detection_root / "test" / "labels"},
        },
    }

    direct_ok = any(
        info["splits"][sp]["images"].exists() or info["splits"][sp]["labels"].exists()
        for sp in ["train", "val", "test"]
    )
    if direct_ok:
        raw = _safe_read_yaml(info["source_yaml"])
        info["mode"] = "direct"
        info["names"] = _normalize_names(raw.get("names", {0: "waste"}))
        info["nc"] = int(raw.get("nc", len(info["names"])))
        return info

    raw = _safe_read_yaml(info["source_yaml"])
    if raw:
        info["mode"] = "yaml"
        base = info["source_yaml"].parent
        info["names"] = _normalize_names(raw.get("names", {0: "waste"}))
        info["nc"] = int(raw.get("nc", len(info["names"])))
        for sp in ["train", "val", "test"]:
            img_dir = _to_abs_path(raw.get(sp), base)
            info["splits"][sp]["images"] = img_dir
            info["splits"][sp]["labels"] = None if img_dir is None else (
                Path(str(img_dir).replace("/images/", "/labels/"))
                if "/images/" in str(img_dir).replace("\\", "/")
                else img_dir.parent / "labels"
            )
        return info

    return info

def discover_dataset(cfg: dict, paths: dict, logger):
    data_dir = Path(cfg["dataset_input_path"])
    if not data_dir.exists():
        raise FileNotFoundError(f"Dataset input path not found: {data_dir}")
    if not data_dir.is_dir():
        raise NotADirectoryError(f"Expected dataset directory, got: {data_dir}")

    cls_name = cfg["classification_dirname"]
    dataset_root = None
    for p in sorted(data_dir.rglob(cls_name)):
        if p.is_dir():
            dataset_root = p.parent
            break
    if dataset_root is None:
        raise FileNotFoundError(f"{cls_name} not found under {data_dir}")

    classification_root = dataset_root / cfg["classification_dirname"]
    detection_root = dataset_root / cfg["detection_dirname"]
    detection_info = resolve_detection_layout(detection_root)

    logger.info(f"DATASET_ROOT={dataset_root}")
    logger.info(f"CLASSIFICATION_ROOT={classification_root}")
    logger.info(f"DETECTION_ROOT={detection_root}")
    logger.info(f"DETECTION_MODE={detection_info['mode']}")

    # classification validation
    cls_rows = []
    if classification_root.exists():
        for split_dir in sorted(p for p in classification_root.iterdir() if p.is_dir()):
            for class_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
                cls_rows.append({
                    "split": split_dir.name,
                    "class": class_dir.name,
                    "images": len(list_images(class_dir)),
                })

    cls_df = pd.DataFrame(cls_rows)
    cls_ready = bool((not cls_df.empty) and cls_df["images"].sum() > 0)

    if cls_ready:
        cls_df.to_csv(paths["reports_dir"] / "classification_summary.csv", index=False)
        train_df = cls_df[cls_df["split"] == "train"].sort_values("class")
        if not train_df.empty:
            fig, ax = plt.subplots(figsize=(6, 3))
            ax.bar(train_df["class"], train_df["images"])
            ax.set_title("Train class distribution")
            ax.set_ylabel("Images")
            save_plot(fig, paths["previews_dir"] / "class_distribution.png", dpi=160)

    # detection validation
    det_rows, label_errors = [], []
    expected_nc = detection_info.get("nc")
    for split in ["train", "val", "test"]:
        sp = detection_info["splits"].get(split, {})
        idir = sp.get("images")
        ldir = sp.get("labels")
        ni = len(list_images(idir)) if idir and Path(idir).exists() else 0
        nl = len(list(Path(ldir).glob("*.txt"))) if ldir and Path(ldir).exists() else 0
        det_rows.append({
            "split": split,
            "images": ni,
            "labels": nl,
            "images_dir": str(idir) if idir else None,
            "labels_dir": str(ldir) if ldir else None,
        })

        if ldir and Path(ldir).exists():
            for lf in Path(ldir).glob("*.txt"):
                text = lf.read_text(encoding="utf-8", errors="ignore").strip()
                if not text:
                    continue
                for line_no, line in enumerate(text.splitlines(), 1):
                    parts = line.split()
                    if len(parts) != 5:
                        label_errors.append({"file": lf.name, "line": line_no, "error": f"expected 5 fields, got {len(parts)}"})
                        continue
                    try:
                        cid = int(parts[0])
                        cx, cy, bw, bh = map(float, parts[1:])
                    except Exception:
                        label_errors.append({"file": lf.name, "line": line_no, "error": "parse error"})
                        continue

                    if cid < 0:
                        label_errors.append({"file": lf.name, "line": line_no, "error": f"negative class_id={cid}"})
                    if expected_nc is not None and cid >= expected_nc:
                        label_errors.append({"file": lf.name, "line": line_no, "error": f"class_id={cid} >= nc={expected_nc}"})
                    if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < bw <= 1 and 0 < bh <= 1):
                        label_errors.append({"file": lf.name, "line": line_no, "error": "bbox values out of range"})

                    x1, y1, x2, y2 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
                    if x1 < 0 or y1 < 0 or x2 > 1 or y2 > 1:
                        label_errors.append({"file": lf.name, "line": line_no, "error": "bbox exceeds bounds"})

    det_df = pd.DataFrame(det_rows)
    det_df.to_csv(paths["reports_dir"] / "detection_summary.csv", index=False)
    if label_errors:
        pd.DataFrame(label_errors).to_csv(paths["reports_dir"] / "detection_label_errors.csv", index=False)

    has_train = det_df.loc[det_df["split"] == "train", "images"].sum() > 0 and det_df.loc[det_df["split"] == "train", "labels"].sum() > 0
    has_val = det_df.loc[det_df["split"] == "val", "images"].sum() > 0 and det_df.loc[det_df["split"] == "val", "labels"].sum() > 0
    det_ready = bool(has_train and has_val and len(label_errors) == 0)

    manifest = {
        "dataset_root": str(dataset_root),
        "classification_root": str(classification_root),
        "detection_root": str(detection_root),
        "classification_ready": cls_ready,
        "detection_ready": det_ready,
        "detection_mode": detection_info["mode"],
        "detection_names": detection_info["names"],
    }
    save_json(manifest, paths["reports_dir"] / "dataset_manifest.json")

    logger.info(f"CLASSIFICATION_READY={cls_ready}")
    logger.info(f"DETECTION_READY={det_ready}")
    if label_errors:
        logger.warning(f"Detection label errors: {len(label_errors)}")

    return {
        "dataset_root": dataset_root,
        "classification_root": classification_root,
        "detection_root": detection_root,
        "detection_info": detection_info,
        "cls_df": cls_df,
        "det_df": det_df,
        "cls_ready": cls_ready,
        "det_ready": det_ready,
    }

def build_classification_bundle(cfg: dict, info: dict, logger):
    if not info["cls_ready"]:
        raise RuntimeError("Classification data is not ready")

    cleanup_gpu()

    specs = {
        "efficientnet_b0": (models.efficientnet_b0, models.EfficientNet_B0_Weights.DEFAULT),
        "efficientnet_b1": (models.efficientnet_b1, models.EfficientNet_B1_Weights.DEFAULT),
        "efficientnet_b2": (models.efficientnet_b2, models.EfficientNet_B2_Weights.DEFAULT),
        "efficientnet_b3": (models.efficientnet_b3, models.EfficientNet_B3_Weights.DEFAULT),
    }
    if cfg["effi_model_name"] not in specs:
        raise ValueError(f"Unsupported model: {cfg['effi_model_name']}")

    build_model, weights = specs[cfg["effi_model_name"]]
    pre = weights.transforms()
    input_size = cfg["effi_input_size"] or pre.crop_size[0]
    resize_size = pre.resize_size[0] if isinstance(pre.resize_size, (tuple, list)) else pre.resize_size
    mean, std = pre.mean, pre.std

    train_tf_list = [
        transforms.RandomResizedCrop(input_size, scale=cfg["aug_crop_scale"], ratio=cfg["aug_crop_ratio"], interpolation=InterpolationMode.BILINEAR),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=cfg["aug_rotation_deg"], interpolation=InterpolationMode.BILINEAR),
        transforms.ColorJitter(
            brightness=cfg["aug_brightness"],
            contrast=cfg["aug_contrast"],
            saturation=cfg["aug_saturation"],
            hue=cfg["aug_hue"],
        ),
    ]

    if cfg["aug_enable_blur"]:
        train_tf_list.append(
            transforms.RandomApply(
                [transforms.GaussianBlur(kernel_size=cfg["aug_blur_kernel"], sigma=cfg["aug_blur_sigma"])],
                p=cfg["aug_blur_p"],
            )
        )

    train_tf_list.extend([transforms.ToTensor(), transforms.Normalize(mean, std)])

    train_tf = transforms.Compose(train_tf_list)
    eval_tf = transforms.Compose([
        transforms.Resize(resize_size),
        transforms.CenterCrop(input_size),
        transforms.ToTensor(),
        transforms.Normalize(mean, std),
    ])

    train_ds = datasets.ImageFolder(str(info["classification_root"] / "train"), transform=train_tf, loader=pil_rgb_loader)
    val_ds = datasets.ImageFolder(str(info["classification_root"] / "val"), transform=eval_tf, loader=pil_rgb_loader)
    test_ds = datasets.ImageFolder(str(info["classification_root"] / "test"), transform=eval_tf, loader=pil_rgb_loader) if (info["classification_root"] / "test").exists() else None

    if cfg["quick_mode"]:
        from torch.utils.data import Subset
        import random

        train_idx = random.sample(range(len(train_ds)), min(500, len(train_ds)))
        val_idx = random.sample(range(len(val_ds)), min(200, len(val_ds)))
        train_ds = Subset(train_ds, train_idx)
        val_ds = Subset(val_ds, val_idx)

    def _labels_from_dataset(ds):
        if hasattr(ds, "dataset") and hasattr(ds, "indices"):
            base = ds.dataset
            return [base.samples[i][1] for i in ds.indices]
        return [label for _, label in ds.samples]

    base_train = train_ds.dataset if hasattr(train_ds, "dataset") and hasattr(train_ds, "indices") else train_ds
    class_names = base_train.classes
    num_classes = len(class_names)
    train_labels = _labels_from_dataset(train_ds)

    counts = np.array([train_labels.count(i) for i in range(num_classes)], dtype=np.float32)
    counts = np.where(counts > 0, counts, 1.0)
    weights_arr = counts.sum() / counts
    weights_arr = weights_arr / weights_arr.mean()
    class_weight_tensor = torch.tensor(weights_arr, dtype=torch.float32)

    pin = torch.cuda.is_available()
    loader_common = {"num_workers": cfg["effi_num_workers"], "pin_memory": pin}
    if cfg["effi_num_workers"] > 0:
        loader_common["persistent_workers"] = True
        loader_common["prefetch_factor"] = 2

    from torch.utils.data import DataLoader
    train_loader = DataLoader(train_ds, batch_size=cfg["effi_batch_size"], shuffle=True, **loader_common)
    val_loader = DataLoader(val_ds, batch_size=cfg["effi_batch_size"], shuffle=False, **loader_common)
    test_loader = DataLoader(test_ds, batch_size=cfg["effi_batch_size"], shuffle=False, **loader_common) if test_ds is not None else None

    logger.info(f"EfficientNet pipeline ready: classes={num_classes} train_batches={len(train_loader)} val_batches={len(val_loader)}")

    return {
        "build_model": build_model,
        "weights": weights,
        "input_size": input_size,
        "resize_size": resize_size,
        "mean": mean,
        "std": std,
        "num_classes": num_classes,
        "class_names": class_names,
        "class_weight_tensor": class_weight_tensor,
        "train_loader": train_loader,
        "val_loader": val_loader,
        "test_loader": test_loader,
    }

def build_yolo_yaml(cfg: dict, paths: dict, info: dict, logger):
    if not info["det_ready"]:
        raise RuntimeError("Detection data is not ready for YOLO")

    det = info["detection_info"]
    names = det.get("names", {0: "waste"})
    train_img = det["splits"]["train"]["images"]
    val_img = det["splits"]["val"]["images"]
    test_img = det["splits"]["test"]["images"]

    payload = {
        "train": str(train_img),
        "val": str(val_img),
        "test": str(test_img) if test_img and Path(test_img).exists() else str(val_img),
        "nc": len(names),
        "names": names,
    }

    with open(paths["yolo_data_yaml"], "w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False, allow_unicode=True)

    logger.info(f"YOLO yaml saved: {paths['yolo_data_yaml']}")
    return payload