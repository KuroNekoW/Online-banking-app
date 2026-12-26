# SE113 · Nhóm 5 · Kiểm thử đơn vị với NUnit

**Mobile Online Banking · Chương 7**  
Lần chạy trên Windows với `--repo --strict` đạt **193/193 ca**, gồm **192 ca cô lập** và **1 ca tương tác với SQLite**. Ba hàm được phân tích luồng điều khiển đạt **17/17 đường độc lập** khi tính cả ca SQLite. Riêng 192 ca cô lập đạt **16/17**.

[Chạy kiểm thử](#run) · [Kết quả](#results) · [17 đường độc lập](#paths) · [Ma trận điều kiện](#matrix) · [Minh chứng](#reports)

<a id="run"></a>
## 1. Chạy trực tiếp trên Backend

Đặt `unit testing/` và `backend/` cùng cấp trong thư mục gốc `Online-banking-app/`. Cần .NET SDK 8 và Python 3.12. Trên Windows, cài Python Launcher để dùng lệnh `py`. Lần đầu cần kết nối mạng để tải thư viện NuGet và PyPI. Không cần khởi động Docker, PostgreSQL, Mailpit hay máy chủ FastAPI.

### Windows PowerShell

Từ thư mục gốc repository, chạy:

```powershell
Set-Location ".\unit testing"
dotnet --list-sdks
py -3.12 --version
.\run-tests.bat --repo --strict
```

Nếu đang ở trong `unit testing`, chỉ chạy dòng cuối. Kiểm tra dòng `Backend` trỏ đến thư mục `backend` của repository. Khi lệnh kết thúc, kiểm tra `$LASTEXITCODE` bằng 0, số ca thực thi và bảng tổng hợp cuối Terminal.

```powershell
Start-Process ".\reports\index.html"
Start-Process ".\reports\Unit_Test_Report.xlsx"
```

### Linux

Từ thư mục gốc repository, chạy:

```bash
cd "unit testing"
bash run-tests.sh --repo --strict
```

Trên hệ thống phân biệt chữ hoa và chữ thường, tên `Banking.sln` phải khớp với tên trong `run.py`. Nếu Git đang theo dõi tên `banking.sln`, có thể đổi tên qua một bước trung gian bằng `git mv`.

- `--repo` chọn mã thật trong `../backend`.
- `--strict` kiểm tra thêm rằng số đường độc lập và tổng độ phức tạp đều bằng 17. Khi thay đổi cấu trúc hàm, cần rà soát lại CFG và ngưỡng này.
- Đóng file Excel trước khi chạy lại. Script chuyển báo cáo cũ vào `reports-<timestamp>/` rồi tạo `reports/` mới.

<a id="results"></a>
## 2. Kết quả và phạm vi đo

Kết quả tham chiếu được ghi nhận ngày **26/12/2026** trên Windows với NUnitLite 4.3.2 và .NET 8.0.34. NUnit ghi nhận **10,118 giây** thực thi, chưa gồm cài thư viện, biên dịch và xuất báo cáo. Thời gian có thể thay đổi giữa các lần chạy.

| Nhóm | Tiền tố mã | Đạt / Tổng | Nội dung tiêu biểu |
|---|---|---:|---|
| Bảo mật | UT-SEC | 9/9 | Mật khẩu, Access Token, Refresh Token |
| OTP | UT-OTP | 33/33 | Tạo, xác minh, gửi lại và tải lại trạng thái |
| Schema xác thực | UT-AUTH | 66/66 | Đăng ký, đăng nhập, mật khẩu, định dạng OTP |
| Schema ngân hàng | UT-BANK | 66/66 | Họ tên, email, người thụ hưởng, số tiền và hạn mức |
| Khách hàng | UT-CUST | 6/6 | Số dư và quyền sở hữu tài khoản |
| Chuyển tiền | UT-TRF | 13/13 | Tài khoản nguồn, quyền sở hữu giao dịch và dữ liệu trả về |
| **Tổng** | | **193/193** | **0 Failed · 0 Skipped · 0 Inconclusive · 0 Warnings** |

### 2.1. Các chỉ số

| Tiêu chí | Đạt / Tổng | Tỷ lệ | Cách đọc |
|---|---:|---:|---|
| Pass Rate | 193/193 | 100% | Kết quả thực tế khớp với kỳ vọng của từng ca NUnit |
| Statement Coverage | 232/232 | 100% | Các dòng lệnh có thể thực thi do Coverage.py ghi nhận |
| Branch Coverage | 50/50 | 100% | Các hướng nhánh trong phạm vi mục 2.2 |
| Combined Coverage | 282/282 | 100% | (232 + 50) / (232 + 50) |
| Function Coverage | 17/17 | 100% | Mỗi hàm được chọn có ít nhất một dòng thân hàm đã chạy |
| Condition Coverage | 34/34 | 100% | 17 điều kiện thành phần, mỗi điều kiện có cả True và False |
| Decision Coverage | 28/28 | 100% | 14 quyết định if, mỗi quyết định có cả True và False |
| Basis Path Coverage | 17/17 | 100% | Tổng hạng của ba tập đường đi khi có ca SQLite |

Ba chỉ số cuối chỉ áp dụng cho `normalize_full_name`, `validate_source` và `verify_otp`. Hai con số 17 ở Function Coverage và Basis Path Coverage lần lượt đếm **hàm** và **đường độc lập**.

### 2.2. Phạm vi mã nguồn

Đường dẫn dưới đây tính từ `backend/app/`. Số liệu chi tiết lấy từ bản mã đối chiếu của nhóm. Khi chạy lại, dùng sheet **Phiên bản** để kiểm tra SHA-256 của từng file.

| File | Đối tượng được tính | Câu lệnh | Nhánh |
|---|---|---:|---:|
| `core/security.py` | Toàn bộ | 31/31 | 2/2 |
| `services/otp.py` | Toàn bộ | 79/79 | 30/30 |
| `schemas/auth.py` | Toàn bộ | 38/38 | Không có nhánh được công cụ đếm |
| `schemas/banking.py` | Toàn bộ | 60/60 | 4/4 |
| `api/customer.py` | `account_balance`, `own_account` | 5/5 | 2/2 |
| `api/transfers.py` | `serialize`, `get_own_transfer`, `validate_source` | 19/19 | 12/12 |
| **Tổng** | **4 file đầy đủ + 5 hàm API** | **232/232** | **50/50** |

**Vì sao báo cáo HTML gốc có thể hiện 58,40%?** Khi tính toàn bộ sáu file trên bản mã đối chiếu, Coverage.py ghi nhận 308/487 câu lệnh và 50/126 nhánh. Độ bao phủ kết hợp là (308 + 50) / (487 + 126) = 58,40%. Phần chênh lệch đến từ các endpoint còn lại trong hai file API. Tỷ lệ 100% ở bảng tổng hợp chỉ áp dụng cho phạm vi đã chọn. Cả hai phép đo đều chưa bao quát toàn bộ Backend.

### 2.3. Cách bộ kiểm thử hoạt động

1. `Tests/BankingTests.cs` dùng `TestCaseSource` đọc bốn cột của `Tests/cases.tsv`. Mỗi dòng dữ liệu tạo một ca NUnit.
2. C# gửi mã ca, thao tác và đầu vào qua stdin cho `bridge.py`. Giá trị mong đợi được giữ ở phía NUnit để so sánh bằng `Assert.That`.
3. Python gọi hàm Backend, cô lập các phụ thuộc theo từng ca và trả kết quả hoặc ngoại lệ đã quan sát. Dịch vụ gửi thư được giả lập.
4. Coverage.py đo mã gốc theo mã ca. Sau khi dừng phép đo, `paths.py` chạy lại ba hàm trên bản cây cú pháp (AST) trong bộ nhớ, đối chiếu kết quả và hướng nhánh với dữ liệu gốc trong `arcs.json`. Lượt phân tích họ tên gọi trực tiếp validator.
5. `report.py` tổng hợp kết quả NUnit, số liệu bao phủ và vết thực thi để xuất HTML, Excel. Các lượt chạy lại phục vụ phân tích không được cộng vào 193 ca.

<a id="paths"></a>
## 3. Phân tích đủ 17 đường đi độc lập

**Quy ước.** Mỗi hàm đánh số quyết định riêng từ D1. T là True, F là False. Dấu — nghĩa là hàm đã kết thúc trước khi đến quyết định đó. P01–P17 là nhãn trình bày, còn cột Test Case giữ nguyên mã trong bộ NUnit.

Trong ba đồ thị luồng điều khiển (CFG) không có vòng lặp này, mỗi `if` được tính là một quyết định. Các lối thoát được quy về một điểm kết thúc chung khi tính độ phức tạp. Với P quyết định nhị phân, **V(G) = P + 1**. Mô hình không tách từng toán hạng ngắn mạch thành một đỉnh quyết định riêng và không tính các ngoại lệ ngầm.

| Hàm | P | V(G) | Chỉ 192 ca cô lập | Có thêm UT-OTP-033 |
|---|---:|---:|---:|---:|
| `normalize_full_name` | 2 | 3 | 3/3 | 3/3 |
| `validate_source` | 4 | 5 | 5/5 | 5/5 |
| `verify_otp` | 8 | 9 | 8/9 | 9/9 |
| **Tổng** | **14** | **17** | **16/17 (94,12%)** | **17/17 (100%)** |

Mỗi đường được biểu diễn bằng vector có tọa độ đầu là 1, tiếp theo là một tọa độ cho mỗi cạnh True đã đi. Với các CFG đang xét, `paths.py` dùng khử Gauss trên phân số để chọn các vector làm tăng hạng. Một ca mới đi qua cùng chuỗi quyết định vẫn có thể kiểm tra giá trị biên hữu ích, nhưng không làm tăng số đường độc lập.

### 3.1. `normalize_full_name()` · 2 + 1 = 3 đường độc lập

 `schemas/banking.py`

```mermaid
flowchart TD
 A{"D1 · Giá trị None?"} -->|T| B["Trả None"]
 A -->|F| C["Chuẩn hóa khoảng trắng"]
 C --> D{"D2 · Dưới 2 ký tự?"}
 D -->|T| E["ValueError"]
 D -->|F| F["Trả họ tên"]
```

| Mã | Dòng | Biểu thức quyết định |
|---|---:|---|
| D1 | 14 | `value is None` |
| D2 | 17 | `len(value) < 2` |

| Đường | Test Case | D1 | D2 | Tình huống và kết quả |
|---|---|:---:|:---:|---|
| P01 | UT-BANK-009 | T | — | Đầu vào là None → trả None. |
| P02 | UT-BANK-010 | F | T | Một chữ A có khoảng trắng hai bên → sau chuẩn hóa chỉ còn một ký tự, từ chối. |
| P03 | UT-BANK-012 | F | F | Họ tên có khoảng trắng thừa → trả Nguyen Van A. |

UT-BANK-011 (chỉ có khoảng trắng) cùng đường P02. UT-BANK-013 (tên hợp lệ dài hai ký tự) cùng đường P03.

### 3.2. `validate_source()` · 4 + 1 = 5 đường độc lập

 `api/transfers.py`

```mermaid
flowchart TD
 A{"D1 · for_update?"} -->|T| B["Thêm FOR UPDATE"]
 B --> C["Truy vấn tài khoản"]
 A -->|F| C
 C --> D{"D2 · Thiếu hoặc khác chủ?"}
 D -->|T| E["404"]
 D -->|F| F{"D3 · Không hoạt động?"}
 F -->|T| G["400 · Trạng thái"]
 F -->|F| H{"D4 · Thiếu số dư?"}
 H -->|T| I["400 · Số dư"]
 H -->|F| J["Trả tài khoản"]
```

| Mã | Dòng | Biểu thức quyết định |
|---|---:|---|
| D1 | 42 | `for_update` |
| D2 | 45 | `source is None or source.owner_id != user.id` |
| D3 | 47 | `source.status != AccountStatus.active` |
| D4 | 49 | `account_balance(db, source.id) < amount` |

| Đường | Test Case | D1 | D2 | D3 | D4 | Tình huống và kết quả |
|---|---|:---:|:---:|:---:|:---:|---|
| P04 | UT-TRF-005 | F | F | F | F | Tài khoản hợp lệ, đủ số dư → trả tài khoản. |
| P05 | UT-TRF-006 | T | F | F | F | Bật for_update, các điều kiện hợp lệ → trả tài khoản. |
| P06 | UT-TRF-007 | F | T | — | — | Tài khoản khác chủ → HTTP 404. |
| P07 | UT-TRF-009 | F | F | T | — | Tài khoản bị đóng băng → HTTP 400. |
| P08 | UT-TRF-010 | F | F | F | T | Số dư 100, yêu cầu 101 → HTTP 400. |

UT-TRF-008 (không tìm thấy tài khoản) cùng đường P06 với trường hợp khác chủ, nhưng kiểm tra toán hạng khác của D2. UT-TRF-011 (số dư đúng bằng số tiền chuyển) cùng đường P04. P05 chỉ kiểm tra hướng tạo truy vấn trong môi trường giả lập.

### 3.3. `verify_otp()` · 8 + 1 = 9 đường độc lập

 `services/otp.py`

```mermaid
flowchart TD
 A{"D1 · Thiếu hoặc sai mục đích?"} -->|T| Z["400 · Không hợp lệ"]
 A -->|F| B{"D2 · Rejected và hết lượt?"}
 B -->|T| Y["400 · Hết lượt"]
 B -->|F| C{"D3 · Trạng thái không cho phép?"}
 C -->|T| Z
 C -->|F| D{"D4 · Đã hết hạn?"}
 D -->|T| X["Đánh dấu expired, trả 400"]
 D -->|F| E{"D5 · Đã xác minh?"}
 E -->|T| W["Trả bản ghi đã xác minh"]
 E -->|F| F{"D6 · Mã sai?"}
 F -->|F| V["Xác minh thành công"]
 F -->|T| G["Tăng bộ đếm"]
 G --> H{"D7 · Đạt giới hạn?"}
 H -->|T| I["Đặt rejected"]
 H -->|F| J["Commit"]
 I --> J
 J --> K{"D8 · Trạng thái là rejected?"}
 K -->|T| L["400 · Hết lượt"]
 K -->|F| M["400 · Mã sai"]
```

| Mã | Dòng | Biểu thức quyết định |
|---|---:|---|
| D1 | 45 | `challenge is None or challenge.purpose != purpose` |
| D2 | 47 | `challenge.status == OtpStatus.rejected and challenge.attempt_count >= challenge.max_attempts` |
| D3 | 52 | `challenge.status not in (OtpStatus.sent, OtpStatus.verified)` |
| D4 | 55 | `challenge.expires_at <= now` |
| D5 | 59 | `challenge.status == OtpStatus.verified` |
| D6 | 61 | `not verify_password(code, challenge.code_hash)` |
| D7 | 63 | `challenge.attempt_count >= challenge.max_attempts` |
| D8 | 66 | `challenge.status == OtpStatus.rejected` |

| Đường | Test Case | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | Tình huống và kết quả |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| P09 | UT-OTP-006 | T | — | — | — | — | — | — | — | Không tìm thấy yêu cầu OTP → HTTP 400. |
| P10 | UT-OTP-008 | F | T | — | — | — | — | — | — | Yêu cầu đã bị từ chối và đã hết lượt → HTTP 400. |
| P11 | UT-OTP-009 | F | F | T | — | — | — | — | — | Trạng thái rejected với bộ đếm giả lập dưới ngưỡng → HTTP 400. |
| P12 | UT-OTP-011 | F | F | F | T | — | — | — | — | OTP hết hạn → đánh dấu expired, commit và trả HTTP 400. |
| P13 | UT-OTP-012 | F | F | F | F | T | — | — | — | Đã xác minh trước đó → trả bản ghi verified. |
| P14 | UT-OTP-013 | F | F | F | F | F | T | F | F | Sai lần đầu → bộ đếm bằng 1, trạng thái sent, HTTP 400. |
| P15 | UT-OTP-015 | F | F | F | F | F | T | T | T | Sai lần thứ năm → trạng thái rejected, HTTP 400. |
| P16 | UT-OTP-016 | F | F | F | F | F | F | — | — | Mã đúng → trạng thái verified. |
| P17 | UT-OTP-033 | F | F | F | F | F | T | T | F | Hai phiên SQLite → sau commit đọc lại sent, bộ đếm về 0, mã sai vẫn bị từ chối với HTTP 400. |

UT-OTP-007 (sai mục đích) cùng đường P09, UT-OTP-010 (đã sử dụng) cùng đường P11 và UT-OTP-014 (sai lần thứ tư) cùng đường P14. P11 dùng trạng thái tổng hợp để kiểm tra riêng điều kiện.

### 3.4. Vì sao UT-OTP-033 tạo thêm một đường?

| Ca | D7 · Đạt giới hạn | D8 · Đọc lại rejected | Quan sát |
|---|:---:|:---:|---|
| UT-OTP-013 | F | F | Mã sai, còn lượt |
| UT-OTP-015 | T | T | Mã sai, hết lượt |
| UT-OTP-033 | T | F | Phiên thứ hai đã ghi nhận lần gửi lại trước lúc phiên đầu đọc lại |

Khi commit được giả lập và không làm thay đổi trạng thái, D7 và D8 luôn cùng giá trị khi cả hai được đánh giá. Hạng của tập đường đi trong `verify_otp` dừng ở 8.

Trong `refresh_case.py`, ca UT-OTP-033 sử dụng hai phiên SQLAlchemy trên SQLite trong bộ nhớ theo thứ tự xác định. Phiên thứ nhất ghi nhận lần nhập sai thứ năm. Sau commit, phiên thứ hai gọi `resend_otp` với dịch vụ gửi thư giả lập. Khi phiên thứ nhất tải lại bản ghi, trạng thái là `sent`, bộ đếm nhập sai bằng 0 và số lần gửi bằng 2. **Yêu cầu dùng mã sai vẫn nhận HTTP 400.**

Trên bản mã đối chiếu, `arcs.json` ghi nhận cạnh 63 → 64 (D7 đúng) và 66 → 71 (D8 sai). Đây là bằng chứng của đường P17 trên mã gốc. Ca này kiểm tra tương tác với tầng lưu trữ theo trình tự đã thiết lập. Nó không đánh giá tải đồng thời hay cơ chế khóa trên PostgreSQL.

<a id="matrix"></a>
## 4. Đối chiếu Condition và Decision Coverage

Bảng dưới lấy một ca đại diện cho mỗi kết quả của từng điều kiện. C2.1 và C2.2 là hai toán hạng của D2 trong cùng một hàm. Khi có đánh giá ngắn mạch, toán hạng bị bỏ qua không được tính là False. Ví dụ, khi không tìm thấy tài khoản, Python dừng ở `source is None` và không đọc `source.owner_id`.

| Hàm | Mã | Điều kiện | Ví dụ True | Ví dụ False |
|---|---|---|---|---|
| `normalize_full_name` | C1.1 | `value is None` | UT-BANK-009 | UT-BANK-010 |
| `normalize_full_name` | C2.1 | `len(value) < 2` | UT-BANK-010 | UT-BANK-012 |
| `validate_source` | C1.1 | `for_update` | UT-TRF-006 | UT-TRF-005 |
| `validate_source` | C2.1 | `source is None` | UT-TRF-008 | UT-TRF-005 |
| `validate_source` | C2.2 | `source.owner_id != user.id` | UT-TRF-007 | UT-TRF-005 |
| `validate_source` | C3.1 | `source.status != AccountStatus.active` | UT-TRF-009 | UT-TRF-005 |
| `validate_source` | C4.1 | `account_balance(db, source.id) < amount` | UT-TRF-010 | UT-TRF-005 |
| `verify_otp` | C1.1 | `challenge is None` | UT-OTP-006 | UT-OTP-007 |
| `verify_otp` | C1.2 | `challenge.purpose != purpose` | UT-OTP-007 | UT-OTP-008 |
| `verify_otp` | C2.1 | `challenge.status == OtpStatus.rejected` | UT-OTP-008 | UT-OTP-010 |
| `verify_otp` | C2.2 | `challenge.attempt_count >= challenge.max_attempts` | UT-OTP-008 | UT-OTP-009 |
| `verify_otp` | C3.1 | `challenge.status not in (OtpStatus.sent, OtpStatus.verified)` | UT-OTP-009 | UT-OTP-011 |
| `verify_otp` | C4.1 | `challenge.expires_at <= now` | UT-OTP-011 | UT-OTP-012 |
| `verify_otp` | C5.1 | `challenge.status == OtpStatus.verified` | UT-OTP-012 | UT-OTP-013 |
| `verify_otp` | C6.1 | `not verify_password(code, challenge.code_hash)` | UT-OTP-013 | UT-OTP-016 |
| `verify_otp` | C7.1 | `challenge.attempt_count >= challenge.max_attempts` | UT-OTP-015 | UT-OTP-013 |
| `verify_otp` | C8.1 | `challenge.status == OtpStatus.rejected` | UT-OTP-015 | UT-OTP-013 |

Các cột D trong mục 3 thể hiện kết quả của toàn bộ biểu thức `if`. Bảng trên thể hiện kết quả của từng điều kiện thành phần. Bộ kiểm thử này không đo MC/DC, mọi tổ hợp dữ liệu hay mọi đường đi có thể có của hệ thống.

<a id="reports"></a>
## 5. Mã nguồn và minh chứng

| Tệp | Công dụng |
|---|---|
| `Banking.sln`, `Banking.UnitTests.csproj` | Solution .NET 8, NUnit 4.3.2 và NUnitLite |
| `Tests/BankingTests.cs`, `Tests/cases.tsv` | Tổ chức từng test, dữ liệu và kết quả mong đợi |
| `bridge.py`, `refresh_case.py` | Gọi Backend, tạo dữ liệu giả lập và thực thi ca SQLite |
| `make.py` | Sinh lại bảng 193 ca. Lệnh này ghi đè bảng hiện tại |
| `paths.py`, `report.py` | Phân tích vết thực thi, tính hạng và xuất báo cáo |
| `run.py`, `run-tests.bat`, `run-tests.sh`, `requirements.txt` | Chuẩn bị môi trường và chạy bộ kiểm thử |
| [Báo cáo HTML](reports/index.html) · [Excel](reports/Unit_Test_Report.xlsx) | Xem tổng quan, phạm vi, ma trận, vết chạy và phiên bản mã nguồn |
| [NUnit XML](reports/NUnit.xml) · [Kết quả thực tế](reports/actual.json) | Đối chiếu kết quả từng ca và thời gian thực thi |
| [Đường đi](reports/paths.json) · [Cạnh thực thi](reports/arcs.json) | Xem `isolated_basis` của bộ cô lập, `basis` của bộ mở rộng và các cạnh theo từng ca |
| [Coverage JSON](reports/coverage.json) · [Coverage XML](reports/coverage.xml) · [HTML gốc](reports/htmlcov/index.html) | Số liệu thô của sáu file, bao gồm các endpoint ngoài phạm vi mục 2.2 |

GitHub hiển thị mã nguồn HTML khi mở trực tiếp từ repository. Để xem báo cáo đã định dạng, mở file HTML trên máy sau khi chạy. Khi lưu minh chứng lên Git, bỏ qua `.venv/`, `bin/`, `obj/`, `__pycache__/`, `.coverage` và các thư mục sao lưu `reports-*/`.

## 6. Khắc phục lỗi thường gặp

**NUnit báo Passed nhưng Test Count bằng 0 hoặc thiếu actual.json.** Kiểm tra bảng đầu vào trước khi đọc báo cáo.

```powershell
(Get-Content .\Tests\cases.tsv).Count
(Import-Csv .\Tests\cases.tsv -Delimiter "`t").Count
```

Bảng chuẩn có **194 dòng**, gồm tiêu đề và **193 ca**. Nếu cần tái tạo bảng, sao lưu các thay đổi thủ công trước khi chạy:

```powershell
if (Test-Path .\Tests\cases.tsv) {
    Copy-Item .\Tests\cases.tsv ".\Tests\cases-$(Get-Date -Format yyyyMMdd-HHmmss).bak"
}
.\.venv\Scripts\python.exe .\make.py
.\run-tests.bat --repo --strict
```

**Thiếu đường P17.** Kiểm tra mã `UT-OTP-033` trong bảng dữ liệu và kết quả NUnit. Trong `reports/paths.json`, đối chiếu `verify_otp.logs` của ca này với D7 = 1 và D8 = 0. Nếu mã nguồn thay đổi, kiểm tra lại CFG trước khi so sánh với kết quả tham chiếu.

**Không xuất được Excel.** Đóng bảng tính đang mở, kiểm tra quyền ghi vào thư mục và chạy lại script. Khi chạy riêng bằng Test Explorer, cần chạy thêm quy trình đầy đủ từ script để có báo cáo tổng hợp.
