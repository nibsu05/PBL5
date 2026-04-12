# Use Case Người Dùng

## 1. Mục đích

Tài liệu này mô tả các use case ở góc nhìn người dùng cho giai đoạn hiện tại của dự án thùng rác thông minh trong trường tiểu học. Nội dung bám theo phạm vi đã triển khai: nhận diện rác qua camera, phân loại thành 3 nhóm, hiển thị kết quả realtime trên dashboard trong mạng LAN, lưu lịch sử và thống kê cơ bản.

## 2. Phạm vi áp dụng

- Áp dụng cho giai đoạn hiện tại của đồ án.
- Hệ thống phân loại rác thành 3 nhóm: `recyclable`, `organic`, `other`.
- Kết quả được hiển thị trên dashboard cho giáo viên theo dõi.
- Dữ liệu nhận diện được lưu lại để xem lịch sử và thống kê.
- Chưa bao gồm các chức năng mở rộng như RFID, QR, nhận diện từng học sinh, gamification, mở nắp tự động bằng servo.

## 3. Tác nhân chính

| Tác nhân | Vai trò |
| --- | --- |
| Học sinh tiểu học | Người trực tiếp mang rác đến thùng để được hỗ trợ phân loại và hình thành thói quen bỏ rác đúng nhóm. |
| Giáo viên | Người theo dõi kết quả phân loại theo thời gian thực, xem lịch sử, xem thống kê và kiểm tra trạng thái hệ thống. |

## 4. Danh sách use case

| Mã | Tên use case | Tác nhân chính | Mức ưu tiên |
| --- | --- | --- | --- |
| UC-01 | Học sinh đưa rác để hệ thống phân loại | Học sinh | Rất cao |
| UC-02 | Giáo viên theo dõi kết quả realtime | Giáo viên | Rất cao |
| UC-03 | Giáo viên xem lịch sử nhận diện | Giáo viên | Cao |
| UC-04 | Giáo viên xem thống kê theo nhóm rác | Giáo viên | Cao |
| UC-05 | Giáo viên kiểm tra trạng thái sẵn sàng của hệ thống | Giáo viên | Trung bình |
| UC-06 | Giáo viên reset phiên nhận diện mới | Giáo viên | Trung bình |

## 5. Đặc tả use case

### UC-01. Học sinh đưa rác để hệ thống phân loại

- Tác nhân chính: Học sinh
- Mục tiêu: Học sinh biết món rác đang cầm thuộc nhóm nào để bỏ đúng loại.
- Tiền điều kiện:
  - Hệ thống đã khởi động.
  - Camera đang hoạt động.
  - Server AI và dashboard ở trạng thái sẵn sàng.
- Luồng chính:
  1. Học sinh cầm một món rác đến trước vùng camera của thùng rác.
  2. Camera ghi nhận khung hình chứa vật thể rác.
  3. Hệ thống phát hiện vùng chứa rác trong khung hình.
  4. Hệ thống phân loại món rác thành một trong ba nhóm `recyclable`, `organic`, `other`.
  5. Khi kết quả ổn định qua nhiều frame liên tiếp, hệ thống chốt kết quả.
  6. Kết quả mới được gửi lên dashboard để giáo viên và lớp quan sát.
  7. Học sinh bỏ rác vào đúng nhóm theo kết quả được hiển thị hoặc hướng dẫn của giáo viên.
- Luồng thay thế/ngoại lệ:
  1. Nếu hệ thống chưa phát hiện được vật thể, học sinh đưa rác gần hơn hoặc giữ ổn định hơn.
  2. Nếu kết quả chưa đủ chắc chắn, hệ thống tiếp tục quan sát thêm frame và chưa ghi nhận kết quả.
  3. Nếu có nhiều món rác cùng xuất hiện trong khung hình, giáo viên yêu cầu học sinh đưa từng món một.
  4. Nếu camera hoặc mô hình chưa sẵn sàng, giáo viên tạm dừng hoạt động và kiểm tra hệ thống.
- Hậu điều kiện:
  - Nếu nhận diện thành công, hệ thống lưu một bản ghi mới gồm nhãn, độ tin cậy, thời gian và ảnh snapshot.

### UC-02. Giáo viên theo dõi kết quả realtime

- Tác nhân chính: Giáo viên
- Mục tiêu: Quan sát nhanh món rác vừa được hệ thống nhận diện trong giờ học hoặc hoạt động môi trường.
- Tiền điều kiện:
  - Thiết bị của giáo viên nằm trong cùng mạng LAN với server.
  - Dashboard truy cập được.
- Luồng chính:
  1. Giáo viên mở dashboard trên laptop, máy tính bảng hoặc điện thoại.
  2. Hệ thống kết nối tới server và WebSocket realtime.
  3. Dashboard hiển thị trạng thái kết nối, ảnh snapshot mới nhất và nhãn rác vừa được nhận diện.
  4. Khi có kết quả mới, dashboard tự cập nhật mà không cần tải lại trang.
  5. Giáo viên dựa trên kết quả để hướng dẫn học sinh bỏ rác đúng nhóm.
- Luồng thay thế/ngoại lệ:
  1. Nếu mất kết nối mạng nội bộ, dashboard không nhận được dữ liệu mới.
  2. Nếu chưa có kết quả nào, dashboard chỉ hiển thị trạng thái chờ.
- Hậu điều kiện:
  - Giáo viên nắm được kết quả nhận diện mới nhất theo thời gian thực.

### UC-03. Giáo viên xem lịch sử nhận diện

- Tác nhân chính: Giáo viên
- Mục tiêu: Xem lại các lần nhận diện trước đó để theo dõi hoạt động của lớp hoặc buổi học.
- Tiền điều kiện:
  - Hệ thống đã có dữ liệu nhận diện được lưu.
- Luồng chính:
  1. Giáo viên mở màn hình lịch sử trên dashboard.
  2. Hệ thống tải danh sách các kết quả gần nhất.
  3. Giáo viên xem từng bản ghi gồm loại rác, thời gian và độ tin cậy.
  4. Giáo viên có thể lọc theo `all`, `recyclable`, `organic`, `other`.
- Luồng thay thế/ngoại lệ:
  1. Nếu chưa có dữ liệu, hệ thống hiển thị trạng thái chưa có lịch sử.
  2. Nếu mạng chậm hoặc mất kết nối, danh sách không tải được đầy đủ.
- Hậu điều kiện:
  - Giáo viên xem lại được các lần nhận diện gần đây để phục vụ theo dõi và trao đổi với học sinh.

### UC-04. Giáo viên xem thống kê theo nhóm rác

- Tác nhân chính: Giáo viên
- Mục tiêu: Nắm được số lượng và tỉ lệ rác theo từng nhóm trong một buổi học hoặc hoạt động.
- Tiền điều kiện:
  - Hệ thống đã lưu ít nhất một số kết quả nhận diện.
- Luồng chính:
  1. Giáo viên mở dashboard chính.
  2. Hệ thống tải dữ liệu thống kê tổng hợp.
  3. Dashboard hiển thị tổng số lượt nhận diện và số lượng theo từng nhóm rác.
  4. Dashboard đồng thời hiển thị tỉ lệ phần trăm của từng nhóm để giáo viên quan sát nhanh.
  5. Giáo viên dùng số liệu này để nhận xét thói quen phân loại rác của lớp.
- Luồng thay thế/ngoại lệ:
  1. Nếu chưa có dữ liệu, thống kê hiển thị giá trị bằng 0.
- Hậu điều kiện:
  - Giáo viên có cái nhìn tổng quan về mức độ phân loại rác của học sinh.

### UC-05. Giáo viên kiểm tra trạng thái sẵn sàng của hệ thống

- Tác nhân chính: Giáo viên
- Mục tiêu: Biết hệ thống có đang hoạt động ổn định để bắt đầu buổi thực hành hay không.
- Tiền điều kiện:
  - Dashboard truy cập được.
- Luồng chính:
  1. Giáo viên mở dashboard hoặc màn hình live view.
  2. Hệ thống hiển thị trạng thái các thành phần như camera, pipeline và kết nối realtime.
  3. Giáo viên quan sát xem hệ thống đã sẵn sàng nhận diện hay chưa.
  4. Nếu tất cả thành phần đều ổn định, giáo viên cho học sinh bắt đầu bỏ rác.
- Luồng thay thế/ngoại lệ:
  1. Nếu camera không hoạt động, giáo viên cần kiểm tra lại thiết bị đầu vào.
  2. Nếu mô hình hoặc pipeline chưa sẵn sàng, giáo viên chờ hệ thống khởi động xong hoặc báo người phụ trách kỹ thuật.
  3. Nếu dashboard mất kết nối WebSocket, giáo viên làm mới lại màn hình hoặc kiểm tra mạng LAN.
- Hậu điều kiện:
  - Giáo viên biết rõ hệ thống ở trạng thái sẵn sàng hay chưa sẵn sàng.

### UC-06. Giáo viên reset phiên nhận diện mới

- Tác nhân chính: Giáo viên
- Mục tiêu: Cho phép hệ thống sẵn sàng ghi nhận một lượt bỏ rác mới, đặc biệt khi nhiều món liên tiếp có cùng nhãn.
- Tiền điều kiện:
  - Giáo viên đang mở màn hình live view.
  - Kết nối realtime đang hoạt động.
- Luồng chính:
  1. Giáo viên nhấn nút reset pipeline.
  2. Dashboard gửi yêu cầu reset tới server qua WebSocket.
  3. Hệ thống xóa trạng thái chốt nhãn gần nhất trong pipeline.
  4. Dashboard chuyển về trạng thái sẵn sàng nhận diện mới.
  5. Học sinh tiếp tục đưa món rác tiếp theo vào vùng camera.
- Luồng thay thế/ngoại lệ:
  1. Nếu mất kết nối realtime, lệnh reset không được gửi thành công.
- Hậu điều kiện:
  - Hệ thống có thể chốt lại kết quả mới, kể cả khi món rác tiếp theo cùng loại với lần trước.
  - Lịch sử nhận diện cũ không bị xóa.

## 6. Ràng buộc nghiệp vụ

- Hệ thống hiện chỉ phân loại về đúng 3 nhóm: `recyclable`, `organic`, `other`.
- Mỗi lần nhận diện nên chỉ có một món rác chính trong khung hình để giảm nhiễu.
- Kết quả chỉ được lưu khi nhãn đã ổn định qua nhiều frame liên tiếp.
- Dashboard hoạt động trong cùng mạng LAN với server.
- Các chức năng nhận diện theo từng học sinh hoặc thi đua lớp chưa nằm trong phạm vi hiện tại.

## 7. Giá trị sử dụng đối với môi trường tiểu học

- Học sinh được hỗ trợ phân loại rác theo cách trực quan, dễ hiểu.
- Giáo viên có công cụ theo dõi nhanh để lồng ghép vào giờ học về môi trường.
- Dữ liệu lịch sử và thống kê giúp biến hoạt động bỏ rác thành một nội dung giáo dục có thể quan sát và đánh giá.
