%%writefile pbl5_train_efficient.py
import pandas as pd
import torch
from torch import nn

from pbl5_common import Timer, cleanup_gpu, gpu_mem_mb, save_json, write_crash, write_status

def train_efficientnet(cfg: dict, paths: dict, bundle: dict, logger):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    build_model = bundle["build_model"]

    model = build_model(weights=bundle["weights"])
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, bundle["num_classes"])
    model = model.to(device)

    criterion = nn.CrossEntropyLoss(weight=bundle["class_weight_tensor"].to(device))
    scaler = torch.amp.GradScaler("cuda", enabled=torch.cuda.is_available())

    ckpt_best = paths["models_dir"] / f"{cfg['effi_model_name']}_best.pt"
    ckpt_last = paths["models_dir"] / f"{cfg['effi_model_name']}_last.pt"
    history_csv = paths["reports_dir"] / "efficientnet_history.csv"

    history = []
    best_val_acc = -1.0
    best_epoch = 0
    done_stages = []
    optimizer = None
    scheduler = None
    resume_stage_name = None
    resume_stage_epoch = 0
    resume_optimizer_state = None
    resume_scheduler_state = None
    resume_scaler_state = None

    if cfg["resume"] and ckpt_last.exists():
        ck = torch.load(ckpt_last, map_location=device)
        model.load_state_dict(ck["state_dict"])
        history = ck.get("history", [])
        best_val_acc = ck.get("best_val_acc", -1.0)
        best_epoch = ck.get("best_epoch", 0)
        done_stages = ck.get("done_stages", [])
        resume_stage_name = ck.get("current_stage")
        resume_stage_epoch = ck.get("current_stage_epoch", 0)
        resume_optimizer_state = ck.get("optimizer_state")
        resume_scheduler_state = ck.get("scheduler_state")
        resume_scaler_state = ck.get("scaler_state")
        logger.info(
            f"Resume EfficientNet: best_val_acc={best_val_acc:.4f} "
            f"done_stages={done_stages} current_stage={resume_stage_name}:{resume_stage_epoch}"
        )

    def save_ckpt(path, current_stage=None, current_stage_epoch=0):
        payload = {
            "model_name": cfg["effi_model_name"],
            "input_size": bundle["input_size"],
            "classes": bundle["class_names"],
            "state_dict": model.state_dict(),
            "best_val_acc": best_val_acc,
            "best_epoch": best_epoch,
            "history": history,
            "done_stages": done_stages,
            "current_stage": current_stage,
            "current_stage_epoch": current_stage_epoch,
            "optimizer_state": optimizer.state_dict() if optimizer is not None else None,
            "scheduler_state": scheduler.state_dict() if scheduler is not None else None,
            "scaler_state": scaler.state_dict() if torch.cuda.is_available() else None,
        }
        torch.save(payload, path)

    def run_epoch(loader, train_mode):
        nonlocal optimizer
        model.train(train_mode)
        total_loss, total_correct, total_items = 0.0, 0, 0
        preds_all, labels_all = [], []

        for x, y in loader:
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True)

            if train_mode:
                optimizer.zero_grad(set_to_none=True)

            with torch.set_grad_enabled(train_mode):
                with torch.amp.autocast("cuda", enabled=torch.cuda.is_available()):
                    out = model(x)
                    loss = criterion(out, y)

            if train_mode:
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()

            pred = out.argmax(1)
            bs = x.size(0)
            total_loss += loss.item() * bs
            total_correct += (pred == y).sum().item()
            total_items += bs
            preds_all.extend(pred.detach().cpu().tolist())
            labels_all.extend(y.detach().cpu().tolist())

        return (
            total_loss / max(total_items, 1),
            total_correct / max(total_items, 1),
            preds_all,
            labels_all,
        )

    def train_stage(epochs, lr, stage_name, freeze_backbone=False, partial_unfreeze=False):
        nonlocal optimizer, scheduler, best_val_acc, best_epoch

        if stage_name in done_stages:
            logger.info(f"Skip {stage_name}: already done")
            return

        if freeze_backbone:
            for p in model.features.parameters():
                p.requires_grad = False
            for p in model.classifier.parameters():
                p.requires_grad = True
        elif partial_unfreeze:
            for p in model.features.parameters():
                p.requires_grad = False
            for p in model.features[-2:].parameters():
                p.requires_grad = True
            for p in model.classifier.parameters():
                p.requires_grad = True
        else:
            for p in model.parameters():
                p.requires_grad = True

        optimizer = torch.optim.AdamW(
            filter(lambda p: p.requires_grad, model.parameters()),
            lr=lr,
            weight_decay=cfg["effi_weight_decay"],
        )
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

        start_epoch = 1
        if cfg["resume"] and resume_stage_name == stage_name and resume_stage_epoch < epochs:
            if resume_optimizer_state is not None:
                optimizer.load_state_dict(resume_optimizer_state)
            if resume_scheduler_state is not None:
                scheduler.load_state_dict(resume_scheduler_state)
            if resume_scaler_state is not None and torch.cuda.is_available():
                scaler.load_state_dict(resume_scaler_state)
            start_epoch = resume_stage_epoch + 1
            logger.info(f"Resume {stage_name} from epoch {start_epoch}/{epochs}")

        stage_timer = Timer()
        patience_counter = 0
        logger.info(f"=== {stage_name} | epochs={epochs} lr={lr} gpu={gpu_mem_mb():.0f}MB ===")

        for epoch in range(start_epoch, epochs + 1):
            write_status(paths, "efficientnet_train", stage_name=stage_name, epoch=epoch, gpu_mb=round(gpu_mem_mb(), 2))
            epoch_timer = Timer()

            try:
                trl, tra, _, _ = run_epoch(bundle["train_loader"], True)
                vll, vac, _, _ = run_epoch(bundle["val_loader"], False)
                scheduler.step()
            except RuntimeError as e:
                save_ckpt(ckpt_last, current_stage=stage_name, current_stage_epoch=epoch - 1)
                write_crash(paths, f"efficientnet:{stage_name}:{epoch}", e)
                if "out of memory" in str(e).lower():
                    logger.exception("OOM while training EfficientNet")
                    cleanup_gpu()
                raise

            sec = epoch_timer.lap()
            history.append({
                "stage": stage_name,
                "stage_epoch": epoch,
                "tl": trl,
                "ta": tra,
                "vl": vll,
                "va": vac,
                "lr": optimizer.param_groups[0]["lr"],
                "t": sec,
            })
            pd.DataFrame(history).to_csv(history_csv, index=False)
            save_ckpt(ckpt_last, current_stage=stage_name, current_stage_epoch=epoch)

            improved = vac > best_val_acc
            if improved:
                best_val_acc = vac
                best_epoch = len(history)
                save_ckpt(ckpt_best, current_stage=stage_name, current_stage_epoch=epoch)
                patience_counter = 0
            else:
                patience_counter += 1

            logger.info(
                f"{stage_name} {epoch}/{epochs} | "
                f"tl={trl:.4f} ta={tra:.4f} vl={vll:.4f} va={vac:.4f} | "
                f"time={sec:.1f}s eta={stage_timer.eta(epoch, epochs)/60:.1f}m"
                + (" | best" if improved else "")
            )

            if patience_counter >= cfg["effi_patience"]:
                logger.info(f"Early stop {stage_name}: patience={cfg['effi_patience']}")
                break

        done_stages.append(stage_name)
        save_ckpt(ckpt_last, current_stage=stage_name, current_stage_epoch=epochs)

    try:
        write_status(paths, "efficientnet_init", model=cfg["effi_model_name"])
        train_stage(cfg["effi_epochs_stage1"], cfg["effi_lr_stage1"], "stage1", freeze_backbone=True)
        train_stage(cfg["effi_epochs_stage2"], cfg["effi_lr_stage2"], "stage2", partial_unfreeze=True)
        if cfg.get("run_stage3", False):
            train_stage(cfg["effi_epochs_stage3"], cfg["effi_lr_stage3"], "stage3", freeze_backbone=False)

        summary = {
            "status": "success",
            "model": cfg["effi_model_name"],
            "best_val_acc": float(best_val_acc),
            "best_epoch": int(best_epoch),
            "best_checkpoint": str(ckpt_best),
            "last_checkpoint": str(ckpt_last),
            "history_csv": str(history_csv),
            "device": str(device),
        }
        save_json(summary, paths["reports_dir"] / "efficientnet_train_summary.json")
        write_status(paths, "efficientnet_done", best_val_acc=round(best_val_acc, 6))
        return summary

    except KeyboardInterrupt as e:
        save_ckpt(ckpt_last, current_stage=resume_stage_name, current_stage_epoch=resume_stage_epoch)
        write_crash(paths, "efficientnet_keyboard_interrupt", e)
        logger.exception("Training interrupted by user/runtime")
        raise
    except Exception as e:
        save_ckpt(ckpt_last, current_stage=resume_stage_name, current_stage_epoch=resume_stage_epoch)
        write_crash(paths, "efficientnet_failed", e)
        logger.exception("EfficientNet training failed")
        raise