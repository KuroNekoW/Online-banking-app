
# Online Banking Application

## 1. Giới thiệu

| Thông tin        | Nội dung                                                                                                                                        |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Môn học         | SE113.R11 - Software Testing                                                                                                                     |
| Nhóm thực hiện | Nhóm 5                                                                                                                                          |
| Thành viên      | 1. Nguyễn Phùng Gia Đạt - 23520259<br />2. Dương Nhật Hào - 23520445<br />3. Nguyễn Quang Minh - 23520942<br />4. Trần Vinh - 23521797 |
| Đề tài         | Online Banking Application                                                                                                                       |
| Repository        | [GitHub](https://github.com/KuroNekoW/Online-banking-app)                                                                                         |

Ứng dụng mô phỏng hệ thống ngân hàng trực tuyến, hỗ trợ quản lý tài khoản, chuyển tiền, xác thực OTP, quản lý giao dịch và các chức năng quản trị.

Dự án được xây dựng phục vụ mục đích học tập và kiểm thử phần mềm, không kết nối với ngân hàng thật hoặc xử lý tiền thật.

## 2. Chức năng chính

### Khách hàng (Customer)

- Đăng ký, đăng nhập và đăng xuất.
- Xác thực OTP, quên mật khẩu và đổi mật khẩu.
- Quản lý thông tin cá nhân và tài khoản ngân hàng.
- Tra cứu số dư tài khoản.
- Chuyển tiền nội bộ và liên ngân hàng mô phỏng.
- Quản lý người thụ hưởng.
- Tra cứu lịch sử và chi tiết giao dịch.
- Quản lý thông báo.

### Quản trị viên (Admin)

- Quản lý danh sách và thông tin khách hàng.
- Khóa và mở khóa tài khoản.
- Quản lý phân quyền.
- Theo dõi nhật ký kiểm toán (Audit Log).

## 3. Công nghệ sử dụng

| Thành phần       | Công nghệ                      |
| ------------------ | -------------------------------- |
| Frontend           | Flutter, Dart, Provider          |
| Backend            | Python, FastAPI, Uvicorn         |
| Database           | PostgreSQL, SQLAlchemy, Alembic  |
| Authentication     | JWT, Argon2, OTP                 |
| Web Server         | Nginx                            |
| Email Testing      | Mailpit                          |
| Infrastructure     | Docker, Docker Compose           |
| Automation Testing | Pytest, FastAPI TestClient, Mock |
| Code Coverage      | Pytest-cov, Coverage.py          |
| Frontend Testing   | Flutter Test, Integration Test   |
| Security Testing   | ZAP                              |

## 4. Cấu trúc repository

```text
Online-banking-app/
├── app/                    # Ứng dụng Flutter
├── backend/                # Backend API và database migrations
├── automation testing/     # Automation Testing Backend
├── security testing/       # Security Testing và Nginx
├── docs/                   # Tài liệu dự án
├── .env.example            # Cấu hình môi trường mẫu
├── .gitignore
├── docker-compose.yml      # Cấu hình môi trường Backend
└── README.md
```

## 5. Yêu cầu hệ thống

- Git.
- Docker Desktop và Docker Compose v2.
- Flutter SDK (stable).
- Google Chrome hoặc Microsoft Edge.
- Android Studio và Android SDK nếu chạy trên Android.
- ZAP nếu thực hiện kiểm thử bảo mật.

Kiểm tra môi trường:

```powershell
git --version
docker --version
docker compose version
flutter doctor
```

## 6. Hướng dẫn cài đặt và khởi chạy

Các lệnh dưới đây sử dụng PowerShell trên Windows.

### 6.1. Clone repository

```powershell
git clone https://github.com/KuroNekoW/Online-banking-app.git
cd Online-banking-app
```

### 6.2. Cấu hình môi trường

Khởi động Docker Desktop và tạo file `.env` từ cấu hình mẫu.

```powershell
if (!(Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}
```

### 6.3. Khởi động Backend

```powershell
docker compose up --build -d
```

Kiểm tra trạng thái:

```powershell
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

Kết quả mong đợi:

```json
{"status":"ok"}
```

Backend tự động áp dụng database migrations và khởi tạo dữ liệu demo khi `SEED_DEMO_DATA=true`.

### 6.4. Khởi động Frontend

Chọn một trong hai phương thức sau, bắt đầu từ thư mục gốc project.

#### Cách 1. Flutter Debug

Sử dụng trong quá trình phát triển ứng dụng.

```powershell
cd app
flutter pub get
flutter run -d chrome
```

#### Cách 2. Flutter Web Release và Nginx

Khuyến nghị sử dụng khi demo và kiểm thử bảo mật.

```powershell
cd app
flutter pub get
flutter build web --release
cd "../security testing"
docker compose up -d
```

Truy cập ứng dụng tại [http://127.0.0.1:5000](http://127.0.0.1:5000).

### 6.5. Địa chỉ các dịch vụ

| Dịch vụ           | Địa chỉ                   |
| ------------------- | ---------------------------- |
| Flutter Web Release | http://127.0.0.1:5000        |
| Backend API         | http://127.0.0.1:8000        |
| Swagger UI          | http://127.0.0.1:8000/docs   |
| Health Check        | http://127.0.0.1:8000/health |
| Mailpit (OTP)       | http://127.0.0.1:8025        |

### 6.6. Dừng ứng dụng

Chạy tại thư mục gốc project:

```powershell
docker compose -f "security testing/compose.yaml" down
docker compose down
```

Nếu sử dụng Flutter Debug, nhấn `Ctrl + C` tại Terminal đang chạy Flutter.

## 7. Tài khoản demo

Khi bật `SEED_DEMO_DATA=true`, hệ thống khởi tạo các tài khoản khách hàng sau.

| Email                    | Mật khẩu mặc định | Số tài khoản | Số dư ban đầu |
| ------------------------ | ---------------------- | --------------- | ----------------: |
| alice.demo@banking.local | DemoCustomer123!       | 100000000001    |     1.000.000 VND |
| bob.demo@banking.local   | DemoCustomer123!       | 100000000002    |       500.000 VND |

Mã OTP được gửi đến [Mailpit](http://127.0.0.1:8025) trong môi trường local.

Số dư có thể thay đổi sau khi thực hiện giao dịch.

## 8. Kiểm thử phần mềm

### 8.1. Flutter Testing

Chạy tại thư mục gốc project:

```powershell
cd app
flutter analyze
flutter test
```

Hướng dẫn chi tiết: [Flutter Integration Testing](app/integration_test/IT_README.md).

### 8.2. Automation Testing

Bộ kiểm thử tự động Backend sử dụng môi trường Docker và PostgreSQL độc lập với database chính.

Chạy tại thư mục gốc project:

```powershell
cd "automation testing"
docker compose up --build --abort-on-container-exit --exit-code-from test
docker compose down
```

Kết quả được lưu trong thư mục `automation testing/reports/`.

Hướng dẫn chi tiết: [Automation Testing](<automation%20testing/AT_README.md>).

### 8.3. Security Testing

Sử dụng ZAP để thực hiện kiểm thử bảo mật thụ động trên môi trường Flutter Web Release, Nginx và FastAPI.

Hướng dẫn chi tiết: [Security Testing](<security%20testing/ST_README.md>).

## 9. Kết quả kiểm thử tham chiếu

### 9.1. Automation Testing

| Chỉ số           | Kết quả |
| ------------------ | --------: |
| Total Test Cases   |       178 |
| Passed             |       178 |
| Failed             |         0 |
| Error              |         0 |
| Skipped            |         0 |
| Pass Rate          |      100% |
| Statement Coverage |      100% |
| Branch Coverage    |      100% |
| Combined Coverage  |      100% |

Phạm vi đo Code Coverage là thư mục `backend/app/`.

### 9.2. Security Testing

| Risk Level    | Số nhóm cảnh báo |
| ------------- | -------------------: |
| High          |                    0 |
| Medium        |                    0 |
| Low           |                    1 |
| Informational |                    3 |
| Tổng cộng   |                    4 |

Kết quả được ghi nhận từ báo cáo ZAP 2.17.0 trong phạm vi kiểm thử thụ động.

## 10. Xử lý sự cố

| Vấn đề                             | Cách xử lý                                           |
| ------------------------------------- | ------------------------------------------------------- |
| Docker không hoạt động            | Kiểm tra Docker Desktop                                |
| Backend không kết nối được      | Chạy `docker compose logs api` tại thư mục gốc   |
| Cổng dịch vụ bị trùng            | Kiểm tra các cổng 5000, 8000, 8025 và 5432          |
| Không nhận được OTP              | Kiểm tra Mailpit tại cổng 8025                       |
| Flutter không nhận thiết bị       | Chạy `flutter doctor` và `flutter devices`        |
| Android Emulator không kết nối API | Sử dụng `http://10.0.2.2:8000`                      |
| Không xuất được báo cáo Excel  | Đóng file Excel trước khi chạy lại                |
| Nginx không khởi động             | Kiểm tra thư mục `app/build/web` đã được tạo |

## 11. Tài liệu liên quan

| Tài liệu                  | Đường dẫn                                      |
| --------------------------- | -------------------------------------------------- |
| Frontend Guide              | [FE_README.md](app/FE_README.md)                    |
| Flutter Integration Testing | [IT_README.md](app/integration_test/IT_README.md)   |
| Automation Testing          | [AT_README.md](<automation%20testing/AT_README.md>) |
| Security Testing            | [ST_README.md](<security%20testing/ST_README.md>)   |
| Database ERD                | [database-erd.puml](docs/database-erd.puml)         |

## 12. Lưu ý

- Chỉ sử dụng tài khoản và dữ liệu demo trong môi trường kiểm thử.
- Không commit file `.env`, mật khẩu riêng, JWT hoặc OTP lên GitHub.
- Không sử dụng `docker compose down -v` nếu muốn giữ dữ liệu database.
- Code Coverage 100% không đảm bảo hệ thống hoàn toàn không có lỗi.
- Kết quả kiểm thử bảo mật chỉ phản ánh phạm vi đã được đánh giá.
- Hệ thống được xây dựng cho mục đích học tập, chưa triển khai trong môi trường ngân hàng thực tế.
