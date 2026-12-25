
# Security Testing - Online Banking App

## 1. Giới thiệu

Kiểm thử bảo mật ứng dụng Online Banking bằng ZAP 2.17.0 thông qua
phương pháp Passive Security Testing nhằm đánh giá cấu hình bảo mật
và các vấn đề liên quan đến HTTP Request/Response trong quá trình
sử dụng ứng dụng.

## 2. Môi trường kiểm thử

| Thành phần   | Công nghệ              |
| -------------- | ------------------------ |
| Testing Tool   | ZAP 2.17.0               |
| Testing Method | Passive Security Testing |
| Frontend       | Flutter Web Release      |
| Backend        | FastAPI                  |
| Database       | PostgreSQL               |
| Web Server     | Nginx                    |
| Environment    | Docker                   |
| Browser        | Microsoft Edge           |

## 3. Cấu trúc thư mục

| File/Folder                         | Chức năng                                       |
| ----------------------------------- | ------------------------------------------------- |
| compose.yaml                        | Cấu hình Docker cho Nginx                       |
| nginx.conf                          | Cấu hình Web Server và Security Headers        |
| ST_README.md                        | Hướng dẫn và phân tích kết quả kiểm thử |
| reports/                            | Lưu báo cáo kiểm thử bảo mật               |
| reports/ZAP_Security_Report_v3.html | Báo cáo chi tiết từ ZAP                       |
| reports/ZAP_Security_Report_v3/     | Tài nguyên giao diện báo cáo HTML            |

## 4. Hướng dẫn khởi động

### 4.1. Khởi động Backend

Mở Terminal tại thư mục gốc project.

```powershell
docker compose up --build -d
```

Kiểm tra trạng thái Backend:

```powershell
curl.exe -i http://127.0.0.1:8000/health
```

### 4.2. Build Flutter Web

```powershell
cd app
flutter pub get
flutter build web --release
```

### 4.3. Khởi động Nginx

```powershell
cd "../security testing"
docker compose up -d
```

Địa chỉ sử dụng trong môi trường kiểm thử:

| Thành phần      | URL                        |
| ----------------- | -------------------------- |
| Frontend          | http://127.0.0.1:5000      |
| Backend           | http://127.0.0.1:8000      |
| API Documentation | http://127.0.0.1:8000/docs |
| Mailpit           | http://127.0.0.1:8025      |

### 4.4. Dừng môi trường kiểm thử

Tại thư mục security testing:

```powershell
docker compose down
```

Tại thư mục gốc project:

```powershell
cd ..
docker compose down
```

## 5. Phạm vi kiểm thử

Quá trình kiểm thử được thực hiện trên môi trường local với tài khoản
và dữ liệu demo, thông qua việc phân tích thụ động lưu lượng HTTP
phát sinh từ các nghiệp vụ của ứng dụng.

| ID     | Chức năng                    |
| ------ | ------------------------------ |
| SEC-01 | Đăng nhập                   |
| SEC-02 | Xem thông tin tài khoản     |
| SEC-03 | Xem hồ sơ cá nhân          |
| SEC-04 | Quản lý người thụ hưởng |
| SEC-05 | Chuyển tiền                  |
| SEC-06 | Xác thực OTP                 |
| SEC-07 | Xem lịch sử giao dịch       |
| SEC-08 | Xem chi tiết giao dịch       |
| SEC-09 | Xem thông báo                |
| SEC-10 | Đăng xuất                   |

## 6. Các biện pháp bảo mật đã áp dụng

| Biện pháp             | Mục đích                                                    |
| ----------------------- | -------------------------------------------------------------- |
| Content-Security-Policy | Kiểm soát nguồn tài nguyên được phép tải             |
| CSP Nonce               | Kiểm soát các khối CSS nội tuyến được phép sử dụng |
| X-Frame-Options         | Hạn chế Clickjacking                                         |
| X-Content-Type-Options  | Ngăn MIME Type Sniffing                                       |
| Referrer-Policy         | Hạn chế tiết lộ thông tin URL                             |
| Permissions-Policy      | Hạn chế quyền truy cập trình duyệt không cần thiết    |
| Cache-Control           | Hạn chế lưu trữ dữ liệu nhạy cảm vào cache            |
| Security Middleware     | Bổ sung chính sách bảo mật cho phản hồi API             |
| Nginx                   | Quản lý cấu hình bảo mật Web Server                      |
| Flutter Release Build   | Loại bỏ các thành phần debug không cần thiết           |

## 7. Kết quả kiểm thử

Thời gian xuất báo cáo: 25/12/2026 19:25:31.

### 7.1. Thống kê theo mức độ rủi ro

| Risk Level    | Số nhóm cảnh báo | Tỷ lệ |
| ------------- | -------------------: | ------: |
| High          |                    0 |      0% |
| Medium        |                    0 |      0% |
| Low           |                    1 |     25% |
| Informational |                    3 |     75% |
| Tổng cộng   |                    4 |    100% |

### 7.2. Thống kê theo thành phần

| Thành phần | High | Medium | Low | Info | Tổng |
| ------------ | ---: | -----: | --: | ---: | ----: |
| Frontend     |    0 |      0 |   1 |    2 |     3 |
| Backend      |    0 |      0 |   0 |    1 |     1 |
| Tổng cộng  |    0 |      0 |   1 |    3 |     4 |

### 7.3. Ý nghĩa mức độ rủi ro

| Risk Level    | Ý nghĩa                                             |
| ------------- | ----------------------------------------------------- |
| High          | Rủi ro cao, cần ưu tiên xử lý                   |
| Medium        | Rủi ro trung bình, cần đánh giá và khắc phục |
| Low           | Rủi ro thấp, cần xem xét cải thiện              |
| Informational | Thông tin bổ sung cần đánh giá theo ngữ cảnh  |

### 7.4. Ý nghĩa độ tin cậy

| Confidence     | Ý nghĩa                                                  |
| -------------- | ---------------------------------------------------------- |
| Confirmed      | Cảnh báo đã được xác nhận                         |
| High           | Độ tin cậy cao                                          |
| Medium         | Độ tin cậy trung bình                                  |
| Low            | Độ tin cậy thấp                                        |
| False Positive | Cảnh báo đã được xác định là không chính xác |

## 8. Phân tích các cảnh báo còn tồn tại

### 8.1. Private IP Disclosure

| Thuộc tính       | Giá trị    |
| ------------------ | ------------ |
| Risk               | Low          |
| Confidence         | Medium       |
| Thành phần       | Frontend     |
| Tài nguyên       | main.dart.js |
| Số lần ghi nhận | 1            |

**Mô tả**

ZAP phát hiện địa chỉ IP nội bộ trong tài nguyên JavaScript
của ứng dụng Flutter Web.

**Nguyên nhân**

Ứng dụng hỗ trợ nhiều nền tảng, bao gồm Web, Desktop và Android.
Địa chỉ 10.0.2.2:8000 được sử dụng để Android Emulator kết nối
với Backend trên máy phát triển và vẫn xuất hiện trong bản build Web.

**Đánh giá**

Đây là địa chỉ phục vụ môi trường phát triển Android. Trong phạm vi
kiểm thử hiện tại, chưa có bằng chứng cho thấy cảnh báo này làm
lộ thông tin tài khoản hoặc dữ liệu giao dịch.

**Đề xuất**

Tách cấu hình API theo nền tảng và môi trường triển khai tại
thời điểm build để hạn chế đưa thông tin cấu hình không cần thiết
vào bản phát hành Web.

### 8.2. Information Disclosure - Information in Browser localStorage

| Thuộc tính       | Giá trị     |
| ------------------ | ------------- |
| Risk               | Informational |
| Confidence         | High          |
| Thành phần       | Frontend      |
| Số lần ghi nhận | 4             |

**Mô tả**

ZAP ghi nhận ứng dụng lưu trữ dữ liệu trong localStorage
của trình duyệt.

**Nguyên nhân**

Ứng dụng sử dụng Flutter Secure Storage để hỗ trợ quản lý
thông tin xác thực và duy trì phiên đăng nhập.

**Đánh giá**

Việc lưu trữ dữ liệu liên quan đến phiên đăng nhập trên trình duyệt
cần được xem xét kỹ, đặc biệt đối với ứng dụng ngân hàng.
Cảnh báo này chưa chứng minh dữ liệu xác thực đã bị truy cập
trái phép.

**Đề xuất**

- Rà soát cơ chế lưu trữ Access Token và Refresh Token.
- Giới hạn thời gian tồn tại của phiên đăng nhập.
- Xóa dữ liệu xác thực khi đăng xuất.
- Cân nhắc cơ chế cookie HttpOnly, Secure và SameSite
  kết hợp biện pháp phòng chống CSRF khi triển khai thực tế.

### 8.3. Modern Web Application

| Thuộc tính       | Giá trị     |
| ------------------ | ------------- |
| Risk               | Informational |
| Confidence         | Medium        |
| Thành phần       | Frontend      |
| Số lần ghi nhận | 1             |

**Mô tả**

ZAP nhận diện ứng dụng sử dụng công nghệ web hiện đại và
JavaScript để tải nội dung động.

**Nguyên nhân**

Flutter Web sử dụng JavaScript và Flutter Engine để khởi tạo,
hiển thị và cập nhật giao diện ứng dụng.

**Đánh giá**

Đây là đặc điểm kiến trúc bình thường của Flutter Web.
Cảnh báo mang tính cung cấp thông tin và chưa cho thấy
lỗ hổng bảo mật cụ thể.

**Đề xuất**

Không yêu cầu chỉnh sửa chức năng hiện tại chỉ để loại bỏ
cảnh báo này.

### 8.4. Session Management Response Identified

| Thuộc tính       | Giá trị        |
| ------------------ | ---------------- |
| Risk               | Informational    |
| Confidence         | High             |
| Thành phần       | Backend          |
| API                | POST /auth/login |
| Số lần ghi nhận | 1                |

**Mô tả**

ZAP nhận diện phản hồi HTTP có chứa thông tin liên quan
đến cơ chế quản lý phiên đăng nhập.

**Nguyên nhân**

Backend sử dụng JWT để xác thực người dùng và quản lý
phiên đăng nhập thông qua Access Token và Refresh Token.

**Đánh giá**

Đây là hành vi dự kiến của chức năng xác thực tài khoản.
Việc ZAP nhận diện cơ chế quản lý phiên chưa chứng minh
hệ thống tồn tại lỗi xác thực.

**Đề xuất**

Tiếp tục duy trì việc kiểm tra thời hạn token, thu hồi phiên,
phân quyền truy cập và bảo vệ thông tin xác thực.

## 9. Tổng hợp đánh giá cảnh báo

| Cảnh báo                             | Risk          | Hướng xử lý                                 |
| -------------------------------------- | ------------- | ----------------------------------------------- |
| Private IP Disclosure                  | Low           | Cải thiện cấu hình theo nền tảng          |
| Browser localStorage                   | Informational | Tiếp tục đánh giá cơ chế lưu trữ token |
| Modern Web Application                 | Informational | Ghi nhận đặc điểm công nghệ              |
| Session Management Response Identified | Informational | Ghi nhận cơ chế xác thực                   |

## 10. Kết luận

Kết quả kiểm thử bảo mật thụ động bằng ZAP 2.17.0 ghi nhận
4 nhóm cảnh báo, bao gồm 1 cảnh báo mức Low và 3 cảnh báo
mức Informational.

Không ghi nhận cảnh báo mức High hoặc Medium trong phạm vi
lưu lượng được quan sát.

Hệ thống đã áp dụng các biện pháp bảo mật liên quan đến
HTTP Security Headers, Content Security Policy, CSP Nonce,
kiểm soát bộ nhớ cache và cấu hình máy chủ Nginx.

Các vấn đề còn tồn tại chủ yếu liên quan đến cấu hình môi trường,
lưu trữ dữ liệu trình duyệt và đặc điểm kiến trúc ứng dụng.

## 11. Giới hạn kiểm thử

- Kết quả chỉ phản ánh phạm vi lưu lượng HTTP đã được quan sát.
- Môi trường kiểm thử sử dụng dữ liệu demo và HTTP localhost.
- Passive Testing không đảm bảo phát hiện toàn bộ lỗ hổng bảo mật.
- Số lượng cảnh báo không tương đương số lượng lỗi đã xác nhận.
- Cần đánh giá bổ sung trước khi triển khai trên môi trường thực tế.

## 12. Xem báo cáo chi tiết

Mở file sau bằng trình duyệt:

[ZAP Security Report](reports/ZAP_Security_Report_v3.html)

Giữ nguyên thư mục tài nguyên đi kèm để báo cáo hiển thị
đầy đủ định dạng.

## 13. Lưu ý

- Không sử dụng tài khoản ngân hàng hoặc dữ liệu người dùng thật.
- Không công khai mật khẩu, OTP, Access Token hoặc Refresh Token.
- Loại bỏ dữ liệu nhạy cảm khỏi báo cáo trước khi push GitHub.
- Chỉ thực hiện kiểm thử trên môi trường được cấp phép.
