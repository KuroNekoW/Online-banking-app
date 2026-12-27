# Online Banking Application – Công việc và bàn giao

**SE113.R11 · Nhóm 5 · Cập nhật ngày 27/12/2026**

[Trạng thái dự án](PROJECT_STATUS.md) · [Hướng dẫn kiểm thử](../README.md#testing)

Nhóm đã hoàn thành 24 đầu việc cuối kỳ. Các ô chưa đánh dấu ở mục 1 là việc cần tiếp tục sau đợt kiểm thử. Mục 4 dành cho phiên bản sau.

## 1. Ba ca cần xử lý

### TC-038 / CR-01 — Số tiền chuyển có phần thập phân

**FAILED · Mức ưu tiên cao.** BR-004 yêu cầu số tiền VND là số nguyên. Đối chiếu [schema ngân hàng](../backend/app/schemas/banking.py) và [API chuyển tiền](../backend/app/api/transfers.py).

- [ ] Sửa ô nhập tiền trên Flutter để báo lỗi khi nhập hoặc dán `1.5` thay vì tự chuyển thành `15`. Kiểm tra cả dấu phẩy và quy ước phân cách hàng nghìn.
- [ ] Từ chối giá trị có phần lẻ tại API trước khi tạo bản nháp. Xác minh không phát sinh OTP, bút toán hoặc thay đổi số dư.
- [ ] Chạy lại TC-038 trên giao diện và API. Kiểm tra thêm số nguyên hợp lệ và biên hạn mức của TC-037. Đính kèm ảnh và phản hồi API đã che dữ liệu nhạy cảm trước khi đóng CR-01.

### TC-062 — Bảo mật đường truyền

**BLOCKED · Mức ưu tiên nghiêm trọng.** Môi trường demo HTTP hiện tại chưa đáp ứng điều kiện kiểm thử.

- [ ] Chuẩn bị môi trường thử có chứng chỉ TLS hợp lệ cho cả giao diện và API.
- [ ] Kiểm tra chứng chỉ, kết nối HTTPS và cách xử lý truy cập HTTP. Ghi địa chỉ môi trường, ngày chạy và kết quả thực tế vào TC-062.

### TC-067 — Khả năng sử dụng

**NOT RUN · Mức ưu tiên trung bình.** Cần thực hiện theo kịch bản chương 6 trên thiết bị hoặc trình duyệt đích.

- [ ] Ghi thiết bị, phiên bản hệ điều hành, trình duyệt và kích thước màn hình. Thực hiện các bước của TC-067, lưu ảnh và ghi nhận lỗi hiển thị hoặc thao tác.
- [ ] Đối chiếu với kết quả mong đợi rồi cập nhật trạng thái. Nếu phát hiện lỗi, liên kết nhật ký lỗi với TC-067.

## 2. Phần đã hoàn thành

### Chức năng và kiểm thử hệ thống

- [x] **TC-001–TC-015** — Kiểm tra đăng ký, đăng nhập, khóa tài khoản, mật khẩu, đăng xuất và các tình huống OTP sai, hết hạn, gửi lại.
- [x] **TC-016–TC-021** — Xem tài khoản, kiểm tra quyền sở hữu, chuẩn hóa họ tên và xác nhận email mới bằng OTP.
- [x] **TC-022–TC-037, TC-039–TC-045** — Kiểm tra chuyển tiền nội bộ, liên ngân hàng mô phỏng, người thụ hưởng, hạn mức, xử lý đồng thời, chống gửi lặp, hoàn tác và tra cứu khi mất phản hồi.
- [x] **TC-046–TC-052** — Lọc lịch sử theo khoảng ngày và chiều tiền, phân trang, xem chi tiết, đánh dấu thông báo và kiểm tra quyền truy cập.
- [x] **TC-053–TC-061** — Kiểm tra API quản trị khách hàng, khóa/mở khóa, vai trò và từ chối truy cập trái quyền.
- [x] **TC-063–TC-066, TC-068** — Kiểm tra nhật ký, hiệu năng, tính sẵn sàng, sao lưu/khôi phục và làm mới phiên.

### Kiểm thử tự động và tài liệu

- [x] Chuẩn hóa 68 mã ca chương 6, cập nhật ma trận truy vết cho 51 yêu cầu và đối chiếu sơ đồ với đặc tả.
- [x] Hoàn thành bộ NUnit 193 ca và xác minh 17/17 đường độc lập trên ba hàm trong phạm vi đo.
- [x] Sửa lỗi trùng người thụ hưởng nội bộ và liên ngân hàng. BEN-011 và BEN-012 trả HTTP 409 khi cập nhật trùng. Bộ Pytest hồi quy đạt 178/178.
- [x] Tổng hợp 72 ca Flutter gồm 68 ca thuật toán ngày và 4 ca tích hợp giao diện.
- [x] Phân loại 4 nhóm cảnh báo ZAP và lưu báo cáo quét thụ động.
- [x] Tổng hợp báo cáo thực thi, nhật ký lỗi, [ERD](database-erd.puml), hướng dẫn cài đặt và hướng dẫn sử dụng.

## 3. Đầu mối bàn giao

| Thành viên | Mã công việc cuối kỳ | Phần phụ trách |
| --- | --- | --- |
| Nguyễn Phùng Gia Đạt | FT-01, FT-04, FT-05, FT-07, FT-09, FT-11, FT-17–FT-19, FT-23, FT-24 | Yêu cầu, quy tắc nghiệp vụ, sơ đồ trạng thái, ca hệ thống, truy vết, kiểm thử tự động, bảo mật và báo cáo |
| Dương Nhật Hào | FT-02, FT-08, FT-13, FT-15, FT-22 | Use Case, ERD, API nghiệp vụ và hướng dẫn cài đặt |
| Nguyễn Quang Minh | FT-03, FT-06, FT-16 | Sơ đồ hoạt động, sơ đồ tuần tự và đối chiếu luồng giao dịch |
| Trần Vinh | FT-10, FT-12, FT-14, FT-20, FT-21 | Dữ liệu NUnit, tích hợp Python, đường đi độc lập, độ bao phủ và báo cáo thực thi |

Khi chạy lại, cập nhật ca tương ứng trong `System_Test_Case.xlsx`, sheet System của `Test_Report.xlsx` và nhật ký lỗi nếu có. Sau đó đối chiếu số ca đạt với [PROJECT_STATUS.md](PROJECT_STATUS.md). Giữ kết quả cũ cùng ngày chạy để truy vết.

## 4. Kế hoạch mở rộng

- [ ] Bổ sung xác minh OTP riêng cho thay đổi số điện thoại và quản lý phiên theo thiết bị.
- [ ] Xây dựng giao diện quản trị dùng [API hiện có](../backend/app/api/admin.py), bổ sung kiểm thử phân quyền theo thao tác và xem nhật ký kiểm toán.
- [ ] Mở rộng kiểm thử giao diện từ đăng nhập đến chuyển tiền, xử lý mất kết nối và đối chiếu lịch sử trên nhiều kích thước màn hình.
- [ ] Rà soát giới hạn tần suất yêu cầu, thông báo có thể tiết lộ tài khoản và bốn nhóm cảnh báo ZAP khi thay đổi môi trường triển khai.
- [ ] Chọn các Use Case tiếp theo từ danh mục chương 2, ưu tiên theo nhu cầu khách hàng. Các nhóm dự kiến gồm sao kê, biên lai, QR, hóa đơn, thẻ, tiết kiệm và khoản vay.

Kết nối ngân hàng thật, thanh toán thật và dịch vụ gửi OTP thương mại nằm ngoài phạm vi đồ án.
