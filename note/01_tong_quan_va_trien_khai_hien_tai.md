BÁO CÁO TỔNG QUAN DỰ ÁN VÀ TRIỂN KHAI HIỆN TẠI
1. Tổng quan dự án
1.1. Tên và định hướng đề tài

Dự án xây dựng một hệ thống thùng rác thông minh phục vụ trong môi trường trường tiểu học, với mục tiêu hỗ trợ học sinh hình thành thói quen phân loại rác ngay từ sớm. Hệ thống được định hướng như một mô hình kết hợp giữa phần cứng nhúng, trí tuệ nhân tạo, xử lý dữ liệu và giao diện theo dõi trên mạng nội bộ.

1.2. Mục tiêu chính

Mục tiêu chính của dự án là nhận diện rác và phân loại về 3 nhóm cuối cùng:

recyclable — tái chế
organic — hữu cơ
other — khác

Kết quả nhận diện sẽ được hiển thị theo thời gian thực trên dashboard để giáo viên quan sát trong giờ sinh hoạt, hoạt động môi trường hoặc các chương trình thu gom rác tái chế.

1.3. Use case mục tiêu

Hệ thống hướng đến use case chính như sau:

Học sinh đưa rác đến vị trí camera của thùng rác.
Hệ thống nhận diện vật thể rác.
Hệ thống xác định rác thuộc nhóm tái chế, hữu cơ hoặc khác.
Kết quả được gửi lên dashboard trong mạng LAN để giáo viên theo dõi.
Dữ liệu được lưu lại để tổng hợp số lượng đóng góp theo buổi học hoặc theo lớp.

Trong giai đoạn đầu, hệ thống tập trung vào việc nhận diện và hiển thị kết quả. Các chức năng mở rộng như nhận diện theo từng học sinh, RFID, QR, gamification, điều khiển servo tự động hoặc tổng hợp thi đua sẽ để ở giai đoạn sau.

1.4. Kiến trúc tổng thể của hệ thống

Kiến trúc tổng thể của hệ thống gồm 3 phần:

ras/: phần dành cho Raspberry Pi trong giai đoạn sau
server/: backend xử lý AI, API, lưu dữ liệu và phát realtime
client/: dashboard hiển thị kết quả cho giáo viên

Định hướng hoàn chỉnh của hệ thống là Raspberry Pi đóng vai trò thiết bị ngoài hiện trường, server đóng vai trò xử lý trung tâm, còn client là giao diện theo dõi. Trong giai đoạn hiện tại, Raspberry Pi chưa chạy thật mà webcam laptop được dùng làm nguồn ảnh đầu vào tạm thời.

2. Triển khai hiện tại
2.1. Mục tiêu của giai đoạn hiện tại

Giai đoạn hiện tại cần chứng minh được toàn bộ pipeline cơ bản hoạt động ổn định, gồm:

tổ chức dữ liệu để train trực tiếp,
huấn luyện mô hình AI,
nhận ảnh từ webcam laptop,
nhận diện rác,
đưa kết quả lên dashboard web trong mạng LAN.

Mục tiêu không phải là triển khai đầy đủ phần cứng ngay, mà là xây dựng nền tảng AI + server + web để sau này thay webcam laptop bằng Raspberry Pi mà không phải làm lại toàn bộ kiến trúc.

2.2. Phương án AI hiện tại

Phương án triển khai hiện tại chọn mô hình hai bước:

YOLO11m dùng để phát hiện vật thể rác trong khung hình và tách vùng vật thể khỏi nền.
EfficientNet-B3 dùng để phân loại phần ảnh đã crop về 3 lớp recyclable, organic, other.

YOLO thuộc nhóm mô hình detection, đầu ra là bounding box và nhãn/điểm tin cậy cho vật thể; Ultralytics hiện hỗ trợ dòng YOLO11 và cung cấp cài đặt trực tiếp bằng pip install -U ultralytics.

Phần classifier chọn EfficientNet-B3 thông qua torchvision, vì torchvision cung cấp sẵn các biến thể EfficientNet từ B0 đến B7 cùng pretrained weights; đây là lựa chọn ổn định và phù hợp để fine-tune cho bài toán phân loại 3 lớp hiện tại.

2.3. Vì sao chọn pipeline hai bước

Phương án hai bước được chọn để tối ưu độ chính xác ở giai đoạn hiện tại:

YOLO giúp tách vật thể rác ra khỏi nền và giảm nhiễu từ khung cảnh.
EfficientNet tập trung phân loại trên ảnh crop nên dễ học đặc trưng vật liệu và loại rác hơn.
Kết quả cuối cùng ổn định hơn so với việc chỉ dùng một model phân loại trực tiếp trên toàn khung hình webcam.

Phương án mặc định hiện tại là:

YOLO11m cho bước detect
EfficientNet-B3 cho bước classify

Đây là cấu hình ưu tiên độ chính xác nhưng vẫn còn khả thi để train và chạy trên máy có GPU ở giai đoạn đồ án. Nếu sau này GPU đủ mạnh và thời gian cho phép, có thể thử tăng detection lên YOLO11l để tiếp tục tối ưu.

2.4. Tổ chức dữ liệu để train trực tiếp

Do đã có thư mục backup riêng, phần dữ liệu làm việc hiện tại không cần giữ raw/. Dataset được tổ chức luôn theo dạng train-ready để huấn luyện trực tiếp.

Cấu trúc đề xuất: 
Dataset/
├── classification/
│   ├── train/
│   │   ├── recyclable/
│   │   ├── organic/
│   │   └── other/
│   ├── val/
│   │   ├── recyclable/
│   │   ├── organic/
│   │   └── other/
│   └── test/
│       ├── recyclable/
│       ├── organic/
│       └── other/
│
├── detection/
│   ├── train/
│   │   ├── images/
│   │   └── labels/
│   ├── val/
│   │   ├── images/
│   │   └── labels/
│   └── test/
│       ├── images/
│       └── labels/
│
└── metadata/
    ├── label_mapping.csv
    ├── excluded_classes.csv
    └── notes.md
Trong đó:

classification/ dùng để train EfficientNet-B3
detection/ dùng để train YOLO11m
metadata/ dùng để quản lý ánh xạ nhãn và các lớp bị loại
2.5. Chuẩn nhãn chính thức

Toàn bộ dữ liệu sau chuẩn hóa phải quy về đúng 3 lớp:

recyclable
organic
other

Ánh xạ nhãn ban đầu như sau:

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

loại khỏi tập train chính

Hazardous

Lớp Hazardous bị loại khỏi tập train chính của giai đoạn hiện tại.

2.6. Cách triển khai dữ liệu

Dữ liệu hiện tại được tách thành hai hướng huấn luyện:

Hướng 1: Dữ liệu classification

dùng toàn bộ ảnh đã chuẩn hóa về 3 lớp
ảnh được đặt trực tiếp vào classification/train|val|test/<class_name>/

Hướng 2: Dữ liệu detection

dùng tập ảnh thực tế thu từ webcam hoặc camera gần giống bối cảnh triển khai
ảnh được gán box thủ công theo định dạng YOLO
detection chỉ cần 1 lớp là waste
mục tiêu của detection là tìm đúng vùng vật thể để crop cho classifier

Phần detection không cần cố gắng học phân loại 3 lớp chi tiết. Nhiệm vụ chính của nó là tách đúng vật thể khỏi nền để bước classifier xử lý tốt hơn.

2.7. Môi trường triển khai hiện tại

Môi trường train và backend AI hiện tại sử dụng venv trong WSL tại: /home/ttien/ai-gpu
PyTorch khuyến nghị cài đặt theo đúng lệnh sinh ra từ trang Start Locally, chọn theo hệ điều hành, pip và CUDA phù hợp với máy; còn Ultralytics cài trực tiếp bằng pip.

2.8. Kiến trúc chạy hiện tại

Kiến trúc chạy hiện tại như sau:

camera đầu vào: webcam laptop
server AI: Python backend chạy trong máy có GPU
client: dashboard web
mạng truy cập: các thiết bị trong cùng LAN mở cùng một địa chỉ local

Luồng xử lý:

webcam lấy frame
YOLO11m detect vật thể rác
crop vùng vật thể
EfficientNet-B3 classify crop ảnh thành 3 lớp
server trả kết quả mới nhất
dashboard cập nhật realtime
2.9. Truy cập trong mạng LAN

Hệ thống hiện tại được triển khai theo hướng:

server chạy trên một máy chủ trong mạng nội bộ
dashboard web được truy cập qua IP local của máy chủ
giáo viên mở trình duyệt từ laptop, máy tính bảng hoặc điện thoại trong cùng mạng để xem realtime

Ví dụ:

http://192.168.1.10:8000
2.10. Phạm vi hoàn thành của giai đoạn hiện tại

Giai đoạn hiện tại được xem là hoàn thành khi đạt đủ các điều kiện sau:

Dataset được tổ chức trực tiếp để train
Hazardous đã bị loại khỏi train chính
Detection dataset đã có box YOLO cho lớp waste
EfficientNet-B3 train được trên 3 lớp
YOLO11m detect được vật thể rác trong webcam
Server chạy được pipeline detect → crop → classify
Dashboard xem được kết quả realtime trong LAN