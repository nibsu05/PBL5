PHƯƠNG ÁN TRIỂN KHAI CHI TIẾT GIAI ĐOẠN HIỆN TẠI
1. Mục tiêu kỹ thuật của giai đoạn hiện tại
1.1. Mục tiêu chung

Triển khai một pipeline hoàn chỉnh có thể:

nhận ảnh từ webcam laptop,
phát hiện vật thể rác,
tách vật thể khỏi nền,
phân loại về 3 lớp cuối cùng,
hiển thị kết quả realtime trên dashboard web,
cho phép thiết bị khác trong cùng LAN truy cập bằng địa chỉ local.
1.2. Use case mục tiêu

Use case hiện tại là:

học sinh hoặc người thử nghiệm đưa một vật thể rác trước webcam,
hệ thống phát hiện vật thể,
hệ thống phân loại thành recyclable, organic hoặc other,
dashboard của giáo viên hiển thị kết quả mới nhất, lịch sử ngắn và trạng thái hệ thống.
1.3. Phạm vi hiện tại

Trong giai đoạn này:

chưa tích hợp Raspberry Pi thật,
chưa điều khiển servo thật,
chưa làm nhận diện học sinh,
chưa làm gamification,
chưa cần tối ưu cho đa camera.

Mục tiêu của giai đoạn này là độ chính xác, tính ổn định và khả năng demo.

2. Cấu hình AI chốt cho giai đoạn hiện tại
2.1. Cấu hình sử dụng

Cấu hình được chốt như sau:

Detection: YOLO11m
Classification: EfficientNet-B3

Ultralytics hiện hỗ trợ dòng YOLO11, CLI yolo, train/val/predict/export và cài trực tiếp bằng pip.

torchvision cung cấp sẵn EfficientNet B0-B7 và pretrained weights, nên phần classifier dùng trực tiếp torchvision.models.efficientnet_b3.

2.2. Cấu hình tối ưu nhất cho hiện tại

Cấu hình tối ưu hiện tại được hiểu là cấu hình ưu tiên độ chính xác nhưng vẫn phù hợp để train và chạy trên laptop hoặc PC có GPU:

dùng YOLO11m để tách vật thể,
dùng EfficientNet-B3 để phân loại crop ảnh,
detection học 1 lớp waste,
classification học 3 lớp cuối cùng.

Phương án này được chọn vì:

giảm nhiễu nền trước khi phân loại,
giảm gánh nặng annotation cho detection,
tận dụng tốt dữ liệu Kaggle cho classification,
cho độ chính xác thực tế tốt hơn khi chạy trên webcam.
2.3. Cấu hình nâng cấp sau khi ổn định

Nếu sau khi chạy ổn định vẫn cần tăng độ chính xác:

tăng detection từ YOLO11m lên YOLO11l,
tăng classifier từ EfficientNet-B3 lên EfficientNet-B4,
chỉ thực hiện sau khi đã có benchmark ổn định ở cấu hình cơ sở.
3. Tổ chức thư mục dự án
PBL5/
├── Dataset/
│   ├── classification/
│   │   ├── train/
│   │   │   ├── recyclable/
│   │   │   ├── organic/
│   │   │   └── other/
│   │   ├── val/
│   │   │   ├── recyclable/
│   │   │   ├── organic/
│   │   │   └── other/
│   │   └── test/
│   │       ├── recyclable/
│   │       ├── organic/
│   │       └── other/
│   │
│   ├── detection/
│   │   ├── train/
│   │   │   ├── images/
│   │   │   └── labels/
│   │   ├── val/
│   │   │   ├── images/
│   │   │   └── labels/
│   │   └── test/
│   │       ├── images/
│   │       └── labels/
│   │
│   └── metadata/
│       ├── label_mapping.csv
│       ├── excluded_classes.csv
│       └── notes.md
│
├── ras/
│   └── app/
│       ├── main.py
│       ├── camera.py
│       ├── api_client.py
│       └── config.py
│
├── server/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── websocket_manager.py
│   │   ├── services/
│   │   │   ├── camera_service.py
│   │   │   ├── detect_service.py
│   │   │   ├── classify_service.py
│   │   │   ├── pipeline_service.py
│   │   │   └── result_service.py
│   │   ├── api/
│   │   │   ├── routes_health.py
│   │   │   ├── routes_results.py
│   │   │   └── routes_stream.py
│   │   ├── models/
│   │   │   ├── yolo11m_best.pt
│   │   │   └── efficientnet_b3_best.pth
│   │   └── storage/
│   │       ├── snapshots/
│   │       └── results.json
│   ├── train/
│   │   ├── train_yolo.py
│   │   ├── train_efficientnet.py
│   │   └── eval.py
│   └── requirements.txt
│
└── client/
    ├── lib/
    │   ├── main.dart
    │   ├── app.dart
    │   ├── screens/
    │   │   ├── dashboard_screen.dart
    │   │   ├── live_view_screen.dart
    │   │   └── history_screen.dart
    │   ├── services/
    │   │   ├── api_client.dart
    │   │   └── websocket_service.dart
    │   ├── models/
    │   │   └── detection_result.dart
    │   └── widgets/
    │       ├── camera_card.dart
    │       ├── result_card.dart
    │       ├── stats_panel.dart
    │       └── status_badge.dart
    └── pubspec.yaml
4. Tổ chức dataset để train trực tiếp
4.1. Dataset classification

Dataset classification dùng để train EfficientNet-B3.

Cấu trúc:

Dataset/classification/
├── train/
├── val/
└── test/

Trong mỗi split có đúng 3 thư mục lớp:

recyclable
organic
other
4.2. Mapping nhãn

Ánh xạ sử dụng như sau:

recyclable

Cardboard
Glass
Metal
Paper
Plastic
Recyclable

organic

Food Organics
Vegetation
Organic

other

Miscellaneous Trash
Textile Trash
Non-Recyclable

exclude

Hazardous
4.3. Dataset detection

Dataset detection dùng để train YOLO11m.

Cấu trúc:

Dataset/detection/
├── train/
│   ├── images/
│   └── labels/
├── val/
│   ├── images/
│   └── labels/
└── test/
    ├── images/
    └── labels/

Detection chỉ dùng 1 lớp duy nhất:

waste

Mục tiêu:

tìm đúng vùng vật thể rác trong khung hình
không làm nhiệm vụ phân loại chi tiết 3 lớp
4.4. Nguồn ảnh cho detection

Ảnh detection phải ưu tiên lấy từ:

webcam laptop hiện tại,
góc chụp gần với camera thật sau này,
nền bàn học, nền lớp học, môi trường demo thực tế.

Không lấy detection dataset hoàn toàn từ ảnh Kaggle nền sạch, vì mục tiêu detection là học cách tách vật thể trong bối cảnh thật.

4.5. Tỉ lệ dữ liệu

Khuyến nghị:

train: 70%
val: 15%
test: 15%
4.6. Quy tắc bắt buộc
không đưa Hazardous vào train chính
không để ảnh lỗi, ảnh trùng
không để ảnh gần trùng lọt đồng thời vào train và test
classification và detection được quản lý riêng
5. Cài môi trường trên máy
5.1. Môi trường sử dụng

Dùng môi trường WSL đã có sẵn:

/home/ttien/ai-gpu

Kích hoạt:

source /home/ttien/ai-gpu/bin/activate
5.2. Cài PyTorch và Torchvision

PyTorch khuyến nghị lấy đúng lệnh cài từ Start Locally theo hệ điều hành, pip và CUDA của máy. Đây là bước cần làm đúng trước khi cài các gói còn lại.

Quy trình cài:

source /home/ttien/ai-gpu/bin/activate
python -m pip install --upgrade pip

Sau đó dùng đúng lệnh torch torchvision torchaudio theo cấu hình CUDA của máy.

5.3. Cài Ultralytics và các gói còn lại

Ultralytics hỗ trợ cài trực tiếp bằng pip.

pip install -U ultralytics
pip install opencv-python pillow numpy pandas matplotlib scikit-learn
pip install fastapi "uvicorn[standard]" websockets python-multipart
5.4. Kiểm tra cài đặt
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
python -c "import ultralytics; print(ultralytics.__version__)"
python -c "from torchvision.models import efficientnet_b3; print('efficientnet_b3 ok')"
6. Train detection bằng YOLO11m
6.1. Chuẩn bị file data.yaml

Tạo file:

Dataset/detection/data.yaml

Nội dung:

path: Dataset/detection
train: train/images
val: val/images
test: test/images

names:
  0: waste

YOLO custom detection dùng dataset theo định dạng YOLO, gồm ảnh và file label tương ứng; CLI yolo hỗ trợ train, val, predict và export trực tiếp.

6.2. Lệnh train
yolo detect train model=yolo11m.pt data=Dataset/detection/data.yaml imgsz=640 epochs=100 batch=16 device=0 workers=4 project=server/runs name=yolo11m_detect
6.3. Kết quả cần lấy

Sau khi train xong, lấy file:

server/runs/yolo11m_detect/weights/best.pt

Đổi tên và copy về:

server/app/models/yolo11m_best.pt
6.4. Mục tiêu đầu ra

Model detection phải:

bắt được đúng vùng rác,
bỏ bớt nhiễu nền,
ổn định với webcam và bối cảnh bàn học.
7. Train classification bằng EfficientNet-B3
7.1. Dữ liệu đầu vào

Dùng thư mục:

Dataset/classification/

Classifier học trực tiếp trên 3 lớp:

recyclable
organic
other
7.2. Cách train

Dùng torchvision.models.efficientnet_b3(weights=...) để khởi tạo pretrained model, thay fully connected head cuối thành 3 lớp. torchvision có sẵn EfficientNet và pretrained weights để fine-tune.

7.3. Cấu hình train khuyến nghị
input size: 300
optimizer: AdamW
learning rate ban đầu: 1e-4
scheduler: cosine hoặc reduce on plateau
epochs: 30-50
early stopping: có
class weights: có nếu lệch dữ liệu
augmentation: xoay nhẹ, thay đổi sáng, blur nhẹ, random crop vừa phải
7.4. Kết quả cần lấy

Lưu model tốt nhất tại:

server/app/models/efficientnet_b3_best.pth
8. Pipeline suy luận tối ưu hiện tại
8.1. Luồng suy luận

Pipeline suy luận hiện tại phải đi theo đúng thứ tự sau:

webcam lấy frame
YOLO11m detect box vật thể rác
chọn box có confidence cao nhất
crop ảnh theo box
nới box thêm 10% đến 15% để không cắt cụt vật thể
resize crop theo input của EfficientNet-B3
EfficientNet-B3 dự đoán 3 lớp
nếu confidence dưới ngưỡng thì giữ trạng thái chờ
nếu nhiều frame liên tiếp cùng nhãn thì mới chốt kết quả
lưu snapshot và đẩy kết quả lên dashboard
8.2. Quy tắc chốt kết quả

Để tăng độ ổn định:

detection confidence threshold: 0.35 - 0.50
classification confidence threshold: 0.60 - 0.75
chốt nhãn nếu cùng một kết quả xuất hiện liên tiếp trong 3-5 frame
nếu nhiều box, ưu tiên box lớn nhất hoặc confidence cao nhất
8.3. Mục tiêu của quy tắc này

Mục tiêu là giảm:

rung nhãn theo từng frame,
nhận diện nhầm do nền,
nhận diện nhầm do vật thể chỉ xuất hiện thoáng qua.
9. Triển khai server hiện tại
9.1. Công nghệ
Python
FastAPI
OpenCV
PyTorch
Ultralytics
WebSocket
JSON hoặc SQLite
9.2. Chức năng bắt buộc

Server phải có các service sau:

camera_service.py
mở webcam
đọc frame liên tục
resize nếu cần
detect_service.py
load yolo11m_best.pt
detect vật thể rác
trả box tốt nhất
classify_service.py
load efficientnet_b3_best.pth
classify crop ảnh
trả nhãn 3 lớp và confidence
pipeline_service.py
nối detection và classification
chốt kết quả cuối
quản lý smoothing theo nhiều frame
result_service.py
lưu lịch sử
lưu snapshot
sinh dữ liệu cho client
9.3. API bắt buộc
GET /health
GET /results/latest
GET /results/history
WS /stream
9.4. Dữ liệu trả về

Ví dụ:

{
  "label": "recyclable",
  "confidence": 0.91,
  "timestamp": "2026-04-06T10:15:32",
  "image_url": "/snapshots/frame_001.jpg"
}
10. Triển khai client hiện tại
10.1. Hình thức

Client hiện tại ưu tiên web dashboard.

10.2. Màn hình cần có
dashboard_screen.dart
live_view_screen.dart
history_screen.dart
10.3. Thành phần giao diện bắt buộc
khung realtime
kết quả mới nhất
lịch sử ngắn
thống kê nhanh
trạng thái server/camera/model
10.4. Cách hoạt động
khi mở trang, client gọi GET /results/latest
gọi GET /results/history
giữ kết nối WS /stream
khi có dữ liệu mới thì cập nhật giao diện ngay
11. Triển khai LAN
11.1. Mục tiêu

Các máy trong cùng mạng nội bộ phải truy cập được một địa chỉ local chung.

11.2. Cách chạy

Server bind ra:

0.0.0.0

Ví dụ chạy:

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
11.3. Cách truy cập

Dùng IP local của máy chủ, ví dụ:

http://192.168.1.10:8000
11.4. Quy tắc hiện tại
train trong WSL /home/ttien/ai-gpu
chạy server và dashboard sao cho LAN truy cập ổn định
ưu tiên demo ổn định trước, tối ưu hạ tầng sau
12. Trình tự thực hiện cho nhóm
12.1. Nhóm dữ liệu

Làm theo thứ tự:

gom toàn bộ ảnh về đúng 3 lớp classification
loại Hazardous
loại ảnh lỗi và ảnh trùng
chia train/val/test cho classification
thu thêm ảnh webcam thực tế
annotate detection 1 lớp waste
chia train/val/test cho detection
12.2. Nhóm AI

Làm theo thứ tự:

cài môi trường WSL
train YOLO11m detection
train EfficientNet-B3 classification
đánh giá riêng từng model
ghép pipeline detect → crop → classify
tinh chỉnh threshold và smoothing
12.3. Nhóm backend

Làm theo thứ tự:

tạo FastAPI
viết camera service
viết detect service
viết classify service
viết pipeline service
viết API và WebSocket
test bằng webcam
12.4. Nhóm frontend

Làm theo thứ tự:

tạo dashboard web
kết nối REST API
kết nối WebSocket
hiển thị realtime
hiển thị lịch sử và trạng thái hệ thống
12.5. Nhóm tích hợp

Làm theo thứ tự:

ghép model vào server
ghép server với client
chạy thử trong LAN
đo độ ổn định
ghi lỗi và chỉnh lại threshold
13. Checklist hoàn thành giai đoạn hiện tại
 Dataset classification đã đủ 3 lớp chuẩn
 Hazardous đã bị loại
 Dataset detection đã có box YOLO
 YOLO11m train xong và detect được vật thể
 EfficientNet-B3 train xong và classify được 3 lớp
 Pipeline detect → crop → classify chạy được trên webcam
 Server trả API và WebSocket ổn định
 Client web xem được realtime
 Thiết bị khác trong LAN truy cập được bằng IP local
 Có demo hoàn chỉnh từ camera đến dashboard