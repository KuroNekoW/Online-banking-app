# Online Banking Application

**SE113.R11 – Software Testing · Nhóm 5**

[Khởi chạy ứng dụng](#setup) · [Chạy kiểm thử](#testing) · [Kết quả](#results) · [Xử lý sự cố](#troubleshooting) · [Tài liệu](#guides)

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
- Cập nhật họ tên, xác nhận thay đổi email bằng OTP và xem thông tin tài khoản ngân hàng.
- Tra cứu số dư tài khoản.
- Chuyển tiền nội bộ và tra cứu giao dịch bằng mã tham chiếu. Chuyển tiền liên ngân hàng mô phỏng dừng ở trạng thái `pending_external` (chờ xử lý bên ngoài).
- Quản lý người thụ hưởng.
- Lọc lịch sử giao dịch theo thời gian, chiều tiền vào hoặc ra và xem chi tiết từng giao dịch.
- Xem số thông báo chưa đọc, lọc và đánh dấu đã đọc.

### Quản trị viên (Admin API)

- Quản lý danh sách và thông tin khách hàng.
- Khóa và mở khóa tài khoản.
- Quản lý phân quyền.
- Theo dõi nhật ký kiểm toán (Audit Log).

## 3. Công nghệ sử dụng

| Thành phần         | Công nghệ                                                                               |
| -------------------- | ----------------------------------------------------------------------------------------- |
| Frontend             | Flutter, Dart, Provider                                                                   |
| Backend              | Python, FastAPI, Uvicorn                                                                  |
| Database             | PostgreSQL, SQLAlchemy, Alembic                                                           |
| Authentication       | JWT, Argon2, OTP                                                                          |
| Web Server           | Nginx                                                                                     |
| Email Testing        | Mailpit                                                                                   |
| Infrastructure       | Docker, Docker Compose                                                                    |
| Unit Testing         | NUnit 4.3.2, NUnitLite, C# (.NET 8), Python 3.12, unittest.mock và SQLite trong bộ nhớ |
| Automation Testing   | pytest, FastAPI TestClient, PostgreSQL và Docker Compose                                 |
| Code Coverage        | Coverage.py, pytest-cov và phân tích đường đi bằng Python                         |
| Báo cáo kiểm thử | NUnit XML, JSON, HTML và Excel (openpyxl)                                                |
| Frontend Testing     | Flutter Test, Integration Test                                                            |
| Security Testing     | ZAP                                                                                       |

## 4. Cấu trúc repository

```text
Online-banking-app/
├── app/                    # Ứng dụng Flutter
├── backend/                # Backend API và database migrations
├── unit testing/           # NUnit, cầu nối Python và báo cáo kiểm thử đơn vị
├── automation testing/     # Automation Testing Backend
├── security testing/       # Security Testing và Nginx
├── docs/                   # Tài liệu dự án
├── .env.example            # Cấu hình môi trường mẫu
├── .gitignore
├── docker-compose.yml      # Cấu hình môi trường Backend
└── README.md
```

## 5. Yêu cầu hệ thống

Cài Git để tải repository. Chọn các công cụ tùy theo công việc cần thực hiện.

| Công việc                           | Công cụ cần có                                                                                |
| ------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Chạy Backend, PostgreSQL và Mailpit | Docker Desktop với Docker Compose v2                                                             |
| Chạy ứng dụng Flutter              | Flutter SDK (stable), Chrome hoặc Edge cho Web. Dùng Android Studio và Android SDK cho Android |
| Chạy bộ NUnit                       | .NET SDK 8 và Python 3.12. Trên Windows, cài Python Launcher để dùng lệnh `py`           |
| Kiểm thử tự động Backend         | Docker Desktop với Docker Compose v2                                                             |
| Kiểm thử bảo mật                  | OWASP ZAP và môi trường Flutter Web Release, Nginx, FastAPI                                   |

Nếu chỉ chạy NUnit, sau khi clone ở mục 6.1 có thể chuyển thẳng đến [mục 8.1](#nunit). Không cần khởi động các dịch vụ Docker.

<a id="setup"></a>

## 6. Hướng dẫn cài đặt và khởi chạy

Các lệnh dưới đây sử dụng PowerShell trên Windows.

### 6.1. Clone repository

```powershell
git clone https://github.com/KuroNekoW/Online-banking-app.git
cd Online-banking-app
```

### 6.2. Cấu hình môi trường

Kiểm tra Docker và Flutter trước khi chạy ứng dụng đầy đủ.

```powershell
docker --version
docker compose version
flutter doctor
```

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
Push-Location app
flutter pub get
flutter build web --release
Pop-Location
docker compose -f "security testing/compose.yaml" up -d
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

<a id="testing"></a>

## 8. Kiểm thử phần mềm

Mỗi nhóm lệnh dưới đây bắt đầu tại thư mục gốc `Online-banking-app/`. Mở terminal mới hoặc quay lại thư mục gốc trước khi chuyển sang bộ kiểm thử khác.

<a id="nunit"></a>

### 8.1. Unit Testing – NUnit (Chương 7)

NUnit đọc từng ca từ `Tests/cases.tsv`, gửi thao tác và dữ liệu đầu vào cho `bridge.py` để gọi mã nguồn Python trong `backend/app/`. C# giữ kết quả mong đợi và đối chiếu bằng `Assert.That`. Bộ kiểm thử gồm 192 ca cô lập và một ca tương tác với SQLite trong bộ nhớ.

**Windows PowerShell**

```powershell
dotnet --list-sdks
py -3.12 --version
Set-Location ".\unit testing"
.\run-tests.bat --repo --strict
```

**Linux**

```bash
cd "unit testing"
bash run-tests.sh --repo --strict
```

Lần đầu cần kết nối mạng để tải thư viện từ PyPI và NuGet. Script tạo môi trường Python, biên dịch project .NET, chạy NUnitLite và xuất báo cáo. `--repo` chọn Backend trong repository. `--strict` kiểm tra thêm mốc 17/17 đường độc lập của ba hàm đã chọn.

Kiểm tra Terminal hiển thị `Test Count: 193`, `Passed: 193`, bảng Coverage và mã thoát 0. Để xem kết quả trên Windows, chạy trong thư mục `unit testing/`:

```powershell
Start-Process ".\reports\index.html"
Start-Process ".\reports\Unit_Test_Report.xlsx"
```

Đóng Excel trước lần chạy tiếp theo. Script chuyển báo cáo cũ vào `reports-<timestamp>/`. Xem [hướng dẫn NUnit và phân tích 17 đường đi](<unit%20testing/UT_README.md>) để đối chiếu từng quyết định với mã Test Case.

### 8.2. Flutter Testing

Chạy tại thư mục gốc project:

```powershell
cd app
flutter analyze
flutter test
```

Hướng dẫn chi tiết: [Flutter Integration Testing](app/integration_test/IT_README.md).

### 8.3. Automation Testing (Chương 8)

Bộ kiểm thử tự động Backend sử dụng môi trường Docker và PostgreSQL độc lập với database chính.

Chạy tại thư mục gốc project:

```powershell
Push-Location "automation testing"
try {
    docker compose up --build --abort-on-container-exit --exit-code-from test
    $testExit = $LASTEXITCODE
} finally {
    docker compose down
    Pop-Location
}
if ($testExit -ne 0) { throw "Automation Testing failed ($testExit)" }
```

Kết quả được lưu trong thư mục `automation testing/reports/`.

Hướng dẫn chi tiết: [Automation Testing](<automation%20testing/AT_README.md>).

### 8.4. Security Testing (Chương 9)

Sử dụng ZAP để thực hiện kiểm thử bảo mật thụ động trên môi trường Flutter Web Release, Nginx và FastAPI.

Hướng dẫn chi tiết: [Security Testing](<security%20testing/ST_README.md>).

<a id="results"></a>

## 9. Kết quả kiểm thử tham chiếu

### 9.1. Unit Testing – NUnit

Lần chạy trên Windows ngày 26/12/2026 ghi nhận **193/193 ca đạt** trong **10,118 giây** theo NUnitLite. Không có ca thất bại, bị bỏ qua hoặc chưa xác định kết quả. Thời gian này chỉ tính phần thực thi NUnit.

| Nhóm        | Bảo mật |   OTP | Schema xác thực | Schema ngân hàng | Khách hàng | Chuyển tiền |
| ------------ | --------: | ----: | ----------------: | -----------------: | -----------: | ------------: |
| Số ca đạt |       9/9 | 33/33 |             66/66 |              66/66 |          6/6 |         13/13 |

| Chỉ số            | Đạt / Tổng | Tỷ lệ | Phạm vi                                                         |
| ------------------- | ------------: | ------: | ---------------------------------------------------------------- |
| Statement Coverage  |       232/232 |    100% | Câu lệnh trong phạm vi đơn vị                              |
| Branch Coverage     |         50/50 |    100% | Nhánh trong phạm vi đơn vị                                  |
| Combined Coverage   |       282/282 |    100% | Tổng số câu lệnh và nhánh                                  |
| Function Coverage   |         17/17 |    100% | Hàm có ít nhất một dòng trong thân hàm được thực thi |
| Condition Coverage  |         34/34 |    100% | Hai kết quả của 17 điều kiện thành phần trên ba hàm    |
| Decision Coverage   |         28/28 |    100% | Hai kết quả của 14 quyết định trên ba hàm                |
| Basis Path Coverage |         17/17 |    100% | Ba hàm, tính cả ca tương tác SQLite                        |

**Phạm vi đơn vị** gồm toàn bộ `core/security.py`, `services/otp.py`, `schemas/auth.py`, `schemas/banking.py` và năm hàm API trong `backend/app/`. Hai hàm của `api/customer.py` là `account_balance`, `own_account`. Ba hàm của `api/transfers.py` là `serialize`, `get_own_transfer`, `validate_source`.

**Đọc kết quả đường đi.** Mỗi `if` được tính là một quyết định trong đồ thị luồng điều khiển. Các toán hạng được đánh giá riêng ở Condition Coverage.

| Hàm                    |         V(G) | 192 ca cô lập | Thêm UT-OTP-033 |
| ----------------------- | -----------: | --------------: | ---------------: |
| `normalize_full_name` |            3 |             3/3 |              3/3 |
| `validate_source`     |            5 |             5/5 |              5/5 |
| `verify_otp`          |            9 |             8/9 |              9/9 |
| **Tổng**         | **17** | **16/17** |  **17/17** |

Ca `UT-OTP-033` dùng hai phiên SQLAlchemy trên SQLite theo thứ tự xác định. Sau khi phiên đầu ghi nhận lần nhập sai thứ năm, phiên thứ hai gửi lại OTP với dịch vụ email giả lập. Phiên đầu đọc lại trạng thái đã thay đổi và vẫn từ chối mã sai bằng HTTP 400. Đường đi bổ sung này giúp kiểm tra hành vi tải lại dữ liệu sau commit. Khả năng xử lý đồng thời trên PostgreSQL cần được đánh giá riêng.

**Đọc báo cáo Coverage.** Trên bản mã đối chiếu, HTML gốc tại `unit testing/reports/htmlcov/index.html` tính toàn bộ sáu file, kể cả các endpoint ngoài phạm vi đơn vị. Kết quả là 308/487 câu lệnh, 50/126 nhánh và **58,40% Combined Coverage**. Bảng 100% phía trên chỉ tính phạm vi đã chọn. Có thể đối chiếu hai phạm vi trong các sheet **Phạm vi** và **Toàn bộ file** của báo cáo Excel.

### 9.2. Automation Testing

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

Bộ pytest gồm 178 ca thuộc 17 nhóm, sử dụng PostgreSQL kiểm thử riêng. Phạm vi đo trong `backend/app/` ghi nhận 1.106/1.106 câu lệnh và 230/230 nhánh. Đây là lần đo riêng với phạm vi khác bộ NUnit ở mục 9.1.

Hai ca `BEN-011` và `BEN-012` phát hiện lỗi khi cập nhật trùng người thụ hưởng nội bộ và liên ngân hàng. Sau khi sửa, cả hai trường hợp trả HTTP 409 và giữ dữ liệu nhất quán. Lần chạy hồi quy đạt 178/178 ca. Không cộng kết quả hai bộ thành số yêu cầu được kiểm thử vì các nghiệp vụ có thể trùng nhau.

### 9.3. Security Testing

| Risk Level    | Số nhóm cảnh báo |
| ------------- | -------------------: |
| High          |                    0 |
| Medium        |                    0 |
| Low           |                    1 |
| Informational |                    3 |
| Tổng cộng   |                    4 |

Kết quả được ghi nhận từ báo cáo ZAP 2.17.0 trong phạm vi kiểm thử thụ động.

Cảnh báo mức Low liên quan đến địa chỉ IP nội bộ trong tài nguyên Flutter Web. Ba nhóm Informational liên quan đến dữ liệu trong localStorage, đặc điểm ứng dụng Web và cơ chế quản lý phiên. Cần đánh giá từng cảnh báo theo môi trường triển khai.

<a id="troubleshooting"></a>

## 10. Xử lý sự cố

| Vấn đề                                                                | Cách xử lý                                                                                             |
| ------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| Docker không hoạt động                                               | Kiểm tra Docker Desktop                                                                                  |
| Backend không kết nối được                                         | Chạy `docker compose logs api` tại thư mục gốc                                                     |
| Cổng dịch vụ bị trùng                                               | Kiểm tra các cổng 5000, 8000, 8025 và 5432                                                            |
| Không nhận được OTP                                                 | Kiểm tra Mailpit tại cổng 8025                                                                         |
| Flutter không nhận thiết bị                                          | Chạy `flutter doctor` và `flutter devices`                                                          |
| Android Emulator không kết nối API                                    | Sử dụng `http://10.0.2.2:8000`                                                                        |
| Không xuất được báo cáo Excel                                     | Đóng file Excel trước khi chạy lại                                                                  |
| Nginx không khởi động                                                | Kiểm tra thư mục `app/build/web` đã được tạo                                                   |
| NUnit báo Passed nhưng Test Count bằng 0 hoặc thiếu `actual.json` | Kiểm tra `Tests/cases.tsv` có 194 dòng gồm tiêu đề và 193 ca. Xem phần khôi phục bên dưới |
| Linux không tìm thấy solution                                         | Tên file phải khớp `Banking.sln` trong `run.py`, kể cả chữ hoa và chữ thường                |
| Basis Path chỉ đạt 16/17                                              | Kiểm tra ca `UT-OTP-033`, file `refresh_case.py` và vết thực thi trong `reports/paths.json`     |

### Khôi phục dữ liệu NUnit

Chạy từ `unit testing/` sau khi script đã tạo `.venv`. Chỉ tạo lại bảng nếu dữ liệu bị thiếu hoặc sai định dạng vì `make.py` sẽ ghi đè file hiện có.

```powershell
(Get-Content .\Tests\cases.tsv).Count
(Import-Csv .\Tests\cases.tsv -Delimiter "`t").Count
```

Nếu cần khôi phục, sao lưu bảng hiện tại trước khi tạo lại:

```powershell
if (Test-Path .\Tests\cases.tsv) {
    Copy-Item .\Tests\cases.tsv ".\Tests\cases-$(Get-Date -Format yyyyMMdd-HHmmss).bak"
}
.\.venv\Scripts\python.exe .\make.py
.\run-tests.bat --repo --strict
```

<a id="guides"></a>

## 11. Tài liệu liên quan

| Tài liệu                  | Đường dẫn                                      |
| --------------------------- | -------------------------------------------------- |
| Frontend Guide              | [FE_README.md](app/FE_README.md)                    |
| Flutter Integration Testing | [IT_README.md](app/integration_test/IT_README.md)   |
| Unit Testing (NUnit)        | [UT_README.md](<unit%20testing/UT_README.md>)       |
| Automation Testing          | [AT_README.md](<automation%20testing/AT_README.md>) |
| Security Testing            | [ST_README.md](<security%20testing/ST_README.md>)   |
| Database ERD                | [database-erd.puml](docs/database-erd.puml)         |

## 12. Lưu ý

- Bỏ qua `.venv/`, `bin/`, `obj/`, `__pycache__/`, `.coverage` và các thư mục sao lưu `reports-*/` khi đưa mã kiểm thử lên Git.
- Chỉ sử dụng tài khoản và dữ liệu demo trong môi trường kiểm thử.
- Không commit file `.env`, mật khẩu riêng, JWT hoặc OTP lên GitHub.
- Không sử dụng `docker compose down -v` nếu muốn giữ dữ liệu database.
- Code Coverage 100% không đảm bảo hệ thống hoàn toàn không có lỗi.
- Kết quả kiểm thử bảo mật chỉ phản ánh phạm vi đã được đánh giá.
- Hệ thống được xây dựng cho mục đích học tập, chưa triển khai trong môi trường ngân hàng thực tế.
