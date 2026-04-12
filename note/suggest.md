# De xuat cai thien `train.ipynb`

Phan nay khong doi link file, khong doi cau truc thu muc. Toan bo de xuat deu giu nguyen flow hien tai cua notebook: `train.ipynb` -> sinh `pbl5_config.py`, `pbl5_data.py`, `pbl5_train_efficient.py`, `pbl5_train_yolo.py`, `pbl5_report.py`.

## 1. Nhan dinh nhanh tu notebook hien tai

- Notebook dang train classification voi `efficientnet_b0`.
- Lich train hien tai kha ngan: `stage1 = 3`, `stage2 = 8`, `stage3 = 4` nhung `run_stage3 = False`.
- Loss hien tai la `CrossEntropyLoss(weight=class_weight_tensor)`.
- Scheduler hien tai la `CosineAnnealingLR`.
- Augmentation hien tai moi o muc vua: `RandomResizedCrop`, `HorizontalFlip`, `RandomRotation`, `ColorJitter`, `GaussianBlur`.
- Model dang duoc chon theo `best_val_acc`.
- Detection hien tai dang `run_yolo=False` va log trong notebook cho thay `DETECTION_READY=False`.

He qua:
- `efficientnet_b0` de train nhanh nhung tran do chinh xac som.
- Chon checkpoint theo `val_acc` co the bo sot truong hop macro-F1 / recall cua lop yeu van kem.
- Augmentation chua du manh neu anh webcam co thay doi anh sang, goc nhin, background, motion blur.
- Chua co co che de giam overfit theo kieu mixup/cutmix, random erasing, warmup, EMA.
- Pipeline cuoi cung tren server phu thuoc crop tu detection; neu detection khong san sang thi chat luong tong the se kem du classifier co tot hon.

## 2. Thu tu uu tien nen sua trong notebook

### Muc 1: Nang backbone classification nhung van giu flow hien tai

Nen cho phep chon them trong `pbl5_config.py`:
- `efficientnet_b2`
- `efficientnet_b3`
- neu duoc phep dung `timm`: `tf_efficientnetv2_s` hoac `convnext_tiny`

Thu tu uu tien de thu:
1. `efficientnet_b2`
2. `efficientnet_b3`
3. `tf_efficientnetv2_s` neu GPU T4 van du batch va thoi gian

Ly do:
- B2/B3 la ban nang cap it rui ro nhat tu B0.
- V2-S va ConvNeXt-Tiny thuong cho feature tot hon tren bai toan phan loai anh thuc te.

### Muc 2: Tang lich fine-tune

De xuat doi lich train:
- `stage1`: 1-2 epoch, chi train head
- `stage2`: 6-10 epoch, unfreeze block cuoi
- `stage3`: 10-15 epoch, unfreeze toan bo
- bat `run_stage3 = True`

Neu dung `efficientnet_b2/b3` tren T4:
- `batch_size`: 16 hoac 24 thay vi 32
- `patience`: 5-7

Ly do:
- Lich hien tai 3+8 va bo qua stage3 thuong chua du de backbone thich nghi voi anh rac thuc te.

### Muc 3: Chuyen tieu chi luu best model tu `val_acc` sang `macro_f1`

Can sua trong `pbl5_train_efficient.py` va `pbl5_report.py`:
- tinh them `macro_f1`, `weighted_f1`, `per_class_recall`
- luu checkpoint tot nhat theo `macro_f1` hoac theo `val_loss + macro_f1`

Ly do:
- Bai toan 3 lop rac rat de gap tinh trang 1 lop yeu bi an boi accuracy tong.
- `macro_f1` phan anh cong bang hon giua `recyclable`, `organic`, `other`.

## 3. De xuat cap nhat du lieu va augmentation

### Nen them trong `pbl5_data.py`

1. `RandomErasing`
- Sau `ToTensor()` / truoc hoac sau normalize tuy cach trien khai.
- Giup model bot phu thuoc vao mot vung texture duy nhat.

2. `RandAugment` hoac `TrivialAugmentWide`
- Neu muon giu code gon va manh hon `ColorJitter`.
- Neu su dung, giam bot `Rotation` va `ColorJitter` de tranh over-augment.

3. `RandomPerspective` nhe
- Webcam thuc te co goc dua rac vao camera khong co dinh.

4. `JPEG compression / blur / motion blur` nhe
- Vi anh webcam thuc te hay bi noise va blur.

5. `WeightedRandomSampler`
- Neu phan bo train set lech ro giua 3 lop.
- Hien tai notebook moi weight loss, chua can bang cach lay mau.

Luu y:
- Khong nen augment qua manh voi lop `organic` neu texture da rat da dang.
- Neu da them `RandAugment`, co the giam `GaussianBlur` xuong.

## 4. De xuat cap nhat loss va regularization

### Phuong an 1: an toan nhat

Giu `CrossEntropyLoss`, nhung them:
- `label_smoothing = 0.05` hoac `0.1`
- van giu `class_weight_tensor`

Phuong an nay de them nhat va thuong cho ket qua on hon khi label khong hoan toan sach.

### Phuong an 2: neu van nham nhieu giua cac lop

Them `FocalLoss` cho classification:
- `gamma = 1.5` hoac `2.0`
- co the ket hop class weight

Chi nen dung neu confusion matrix cho thay model qua thien ve lop de.

### Bo sung regularization

Nen them:
- `mixup` voi alpha nho `0.2`
- hoac `cutmix` voi alpha `0.5`
- `gradient clipping = 1.0`
- `EMA` cho model weight neu ban muon checkpoint on dinh hon

Neu muon don gian:
- uu tien `label_smoothing + RandomErasing + EMA`
- mixup/cutmix la buoc sau

## 5. De xuat cap nhat optimizer va scheduler

Hien tai:
- `AdamW`
- `CosineAnnealingLR`

De xuat tot hon:
- giu `AdamW`
- doi sang `OneCycleLR` hoac `CosineAnnealingWarmRestarts`
- them `warmup` 1 epoch dau

Ly do:
- Warmup va OneCycle thuong hop voi fine-tune backbone pretrained hon, dac biet khi unfreeze toan bo.

Neu muon sua it nhat:
- van giu `CosineAnnealingLR`
- nhung tang tong epoch va tach LR ro hon cho stage3

Vi du:
- `stage1 lr = 3e-4`
- `stage2 lr = 1e-4`
- `stage3 lr = 2e-5` hoac `1e-5`

## 6. De xuat bo sung kiem tra chat luong du lieu

Can them 1 cell hoac 1 ham trong `pbl5_data.py` de:
- hash anh train/val/test va tim duplicate leakage
- liet ke class co anh rat it
- xuat danh sach anh loi / anh mo / anh crop khong hop le
- sinh report cac anh model doan sai nhieu nhat

Day la buoc rat quan trong. Neu train acc cao nhung val/test khong len, nguyen nhan thuong nam o split leak hoac nhan khong sach.

## 7. De xuat cap nhat phan evaluate

Trong `pbl5_report.py`, nen them:
- `macro_f1`, `weighted_f1`, `balanced_accuracy`
- top confusion pairs
- export danh sach misclassified samples
- TTA nhe cho val/test

TTA de xuat:
- original
- horizontal flip
- center crop + original

Khong can qua nang. Muc tieu la xem val/test co on hon khong.

## 8. Detection la diem can uu tien neu muon cai thien chat luong end-to-end

Notebook hien tai log ra:
- `DETECTION_READY=False`
- `run_yolo=False`

Dieu nay rat quan trong, vi server cuoi cung dang dung flow:
- detect -> crop -> classify

Neu YOLO chua san sang:
- classifier se khong hoc duoc dung boi canh crop thuc te
- chat luong end-to-end se thap hon chat luong classification offline

De xuat:
1. Hoan thien detection labels truoc
2. Bat `run_yolo=True`
3. Train YOLO toi thieu `yolov8n` hoac `yolov8s`
4. Sau do danh gia lai classifier tren anh crop thuc te tu detection

Neu phan detection rat on dinh:
- chat luong toan he thong thuong tang ro hon viec chi doi backbone classifier

## 9. Goi y sua cu the theo tung file sinh ra tu notebook

### Trong cell ghi `pbl5_config.py`

Nen them cac config:
- `effi_best_metric = "macro_f1"`
- `effi_label_smoothing = 0.05`
- `effi_use_weighted_sampler = True`
- `effi_use_randaugment = True`
- `effi_use_random_erasing = True`
- `effi_use_mixup = False` de thu sau
- `effi_use_ema = True`
- `effi_grad_clip = 1.0`
- `effi_scheduler = "onecycle"` hoac `"cosine_warmup"`

### Trong cell ghi `pbl5_data.py`

Nen bo sung:
- map them backbone moi
- build `WeightedRandomSampler`
- transform train manh hon
- co co che bat/tat augment bang config

### Trong cell ghi `pbl5_train_efficient.py`

Nen bo sung:
- metric `macro_f1`
- luu best checkpoint theo metric moi
- label smoothing
- gradient clipping
- warmup / OneCycle
- EMA neu bat
- optional mixup/cutmix

### Trong cell ghi `pbl5_report.py`

Nen bo sung:
- TTA
- macro-F1, weighted-F1, balanced accuracy
- export misclassified table

## 10. Lo trinh thu nghiem thuc te de toi uu

Khuyen nghi chay theo thu tu nay:

1. Baseline moi, sua nhe
- `efficientnet_b2`
- `run_stage3=True`
- `label_smoothing=0.05`
- `RandomErasing`
- best checkpoint theo `macro_f1`

2. Baseline manh hon
- `efficientnet_b3`
- weighted sampler
- warmup + OneCycle

3. Neu van kem
- `tf_efficientnetv2_s` hoac `convnext_tiny`
- EMA
- TTA khi eval

4. Song song
- fix detection dataset de `DETECTION_READY=True`
- train YOLO va test lai pipeline crop -> classify

## 11. Cau hinh goi y de thu dau tien

Neu ban muon mot cau hinh practical de thu ngay trong notebook hien tai:

- `effi_model_name = "efficientnet_b2"`
- `effi_batch_size = 16`
- `effi_epochs_stage1 = 2`
- `effi_epochs_stage2 = 8`
- `effi_epochs_stage3 = 12`
- `run_stage3 = True`
- `effi_patience = 6`
- them `label_smoothing = 0.05`
- them `RandomErasing(p=0.2)`
- them `WeightedRandomSampler` neu class lech
- luu best theo `macro_f1`

Neu T4 van du VRAM va thoi gian:
- thu tiep `efficientnet_b3`

## Ket luan

Neu chi sua 3 diem de co tac dong ro nhat, minh uu tien:

1. Bat `run_stage3` va tang tong so epoch fine-tune.
2. Doi tieu chi best model tu `val_acc` sang `macro_f1`.
3. Nang backbone len `efficientnet_b2/b3` va them `RandomErasing + label_smoothing`.

Neu muon cai thien chat luong he thong cuoi cung, can lam song song:
- hoan thien detection dataset de train YOLO
- danh gia lai tren crop thuc te thay vi chi anh classification thuong.
