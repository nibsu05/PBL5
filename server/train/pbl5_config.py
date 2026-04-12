%%writefile pbl5_config.py
from pathlib import Path
import torch

def get_config():
    cfg = {
        # runtime
        "seed": 42,
        "quick_mode": False,
        "run_efficientnet": True,
        "run_yolo": True,
        "resume": False,
        "resume_run_dir": "",

        # dataset
        "dataset_input_path": "/kaggle/input/datasets/tientran1106/smart-trash/Dataset",
        "classification_dirname": "dataset_final",
        "detection_dirname": "detection",

        # paths
        "workdir": Path("/kaggle/working/pbl5_workspace"),
        "output_root": Path("/kaggle/working/colab_outputs"),

        # export
        "zip_output": True,
        "sample_preview_count": 12,

        # efficientnet
        "effi_model_name": "efficientnet_b0",
        "effi_input_size": None,
        "effi_batch_size": 32,
        "effi_epochs_stage1": 3,
        "effi_epochs_stage2": 8,
        "effi_epochs_stage3": 4,
        "effi_lr_stage1": 3e-4,
        "effi_lr_stage2": 1e-4,
        "effi_lr_stage3": 5e-5,
        "effi_weight_decay": 1e-4,
        "effi_num_workers": 4,
        "effi_patience": 4,
        "run_stage3": False,

        # augmentation
        "aug_enable_blur": True,
        "aug_blur_p": 0.12,
        "aug_blur_kernel": 3,
        "aug_blur_sigma": (0.1, 0.8),
        "aug_rotation_deg": 8,
        "aug_crop_scale": (0.92, 1.00),
        "aug_crop_ratio": (0.95, 1.05),
        "aug_brightness": 0.08,
        "aug_contrast": 0.08,
        "aug_saturation": 0.05,
        "aug_hue": 0.01,

        # yolo
        "yolo_model_name": "yolov8n.pt",
        "yolo_image_size": 640,
        "yolo_epochs": 60,
        "yolo_batch_size": 16,
        "yolo_workers": 4,
        "yolo_patience": 15,
        "yolo_conf": 0.25,
    }

    if cfg["quick_mode"]:
        cfg["effi_epochs_stage1"] = 1
        cfg["effi_epochs_stage2"] = 1
        cfg["effi_epochs_stage3"] = 1
        cfg["yolo_epochs"] = 2
        cfg["yolo_image_size"] = 320
        cfg["effi_batch_size"] = min(cfg["effi_batch_size"], 16)
        cfg["zip_output"] = False
        cfg["sample_preview_count"] = 4

    if not torch.cuda.is_available():
        cfg["effi_batch_size"] = min(cfg["effi_batch_size"], 8)
        cfg["yolo_batch_size"] = min(cfg["yolo_batch_size"], 8)
        cfg["effi_num_workers"] = min(cfg["effi_num_workers"], 2)
        cfg["yolo_workers"] = min(cfg["yolo_workers"], 2)

    return cfg