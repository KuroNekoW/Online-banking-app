# Online Banking Application – Trạng thái dự án

**SE113.R11 · Nhóm 5 · Cập nhật ngày 27/12/2026**

[Danh sách công việc](PROJECT_TODO.md) · [Cài đặt và chạy thử](../README.md#setup) · [ERD](database-erd.puml)

## 1. Tiến độ bàn giao

Nhóm đã hoàn thành **24/24 đầu việc cuối kỳ** theo bảng phân công, gồm phát triển chức năng, kiểm thử và tổng hợp tài liệu. Ứng dụng có thể dùng để trình diễn trên môi trường mô phỏng. Báo cáo hệ thống ghi nhận **65/68 ca đạt (95,59%)**. Ba ca cần theo dõi được liệt kê tại [mục 3](#theo-doi).

| Phạm vi                               | Kết quả đã bàn giao                                                                                                       |        Ca đạt |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | --------------: |
| Xác thực và OTP                     | Đăng ký, đăng nhập, khóa sau 5 lần sai, gửi lại OTP, khôi phục và đổi mật khẩu, đăng xuất                  |           15/15 |
| Hồ sơ và tài khoản                | Cập nhật họ tên, xác nhận email mới bằng OTP, xem tài khoản và số dư theo quyền sở hữu                         |             6/6 |
| Chuyển tiền và người thụ hưởng | Chuyển nội bộ, xác thực OTP, chống ghi sổ trùng, tra cứu theo mã tham chiếu, thêm/sửa/xóa người thụ hưởng   |           23/24 |
| Lịch sử và thông báo              | Lọc theo ngày và chiều tiền, phân trang, xem chi tiết, đánh dấu đã đọc và mở giao dịch từ thông báo        |             7/7 |
| Quản trị qua API                     | Tìm kiếm và xem khách hàng, khóa/mở khóa, kiểm soát vai trò và quyền truy cập                                    |             9/9 |
| Phi chức năng                        | Bảo vệ dữ liệu trong nhật ký, hiệu năng truy vấn số dư, tính sẵn sàng, sao lưu/khôi phục và làm mới phiên |             5/7 |
| **Tổng chương 6**             | **TC-001 đến TC-068**                                                                                                  | **65/68** |

Trong 65 ca đạt, 47 ca có kết quả ở mức API và dữ liệu, 18 ca do nhóm xác nhận bổ sung. Ma trận truy vết liên kết đủ **41 yêu cầu chức năng và 10 yêu cầu phi chức năng** với ca kiểm thử. Mức bao phủ thiết kế 51/51 không đồng nghĩa mọi ca đã đạt.

**Giới hạn mô phỏng.** Chuyển liên ngân hàng dừng ở `pending_external`. Ứng dụng không chuyển tiền thật. Nhóm kiểm thử quản trị qua API. Giao diện quản trị riêng và đổi số điện thoại bằng OTP thuộc kế hoạch mở rộng.

## 2. Kết quả kiểm thử đã ghi nhận

| Bộ kiểm thử                                   |          Kết quả | Phạm vi và minh chứng                                                                                                           |
| ------------------------------------------------ | -----------------: | ---------------------------------------------------------------------------------------------------------------------------------- |
| [NUnit](<../unit%20testing/UT_README.md>)         |      193/193 đạt | 192 ca cô lập và 1 ca tương tác SQLite. Ca UT-OTP-033 giúp hoàn tất 17/17 đường độc lập trên 3 hàm.               |
| [Pytest](<../automation%20testing/AT_README.md>)  |      178/178 đạt | 17 nhóm API trên PostgreSQL kiểm thử. BEN-011 và BEN-012 đã đạt sau khi sửa lỗi cập nhật trùng người thụ hưởng. |
| [Flutter](../app/integration_test/IT_README.md)   |        72/72 đạt | 30 ca DayInMonth, 38 ca CheckDate và 4 ca tích hợp giao diện.                                                                  |
| [OWASP ZAP](<../security%20testing/ST_README.md>) | 4 nhóm cảnh báo | Quét thụ động ghi nhận 1 Low và 3 Informational. Không ghi nhận High hoặc Medium trong phạm vi quét.                    |

NUnit đạt 100% trên các tiêu chí trong phạm vi đã chọn. Khi tính toàn bộ sáu tệp, độ bao phủ kết hợp là 58,40%. Pytest đo riêng 1.106 câu lệnh và 230 nhánh. Xem [phạm vi đo](../README.md#results). Các bộ có nghiệp vụ trùng nhau nên không cộng số ca thành tổng yêu cầu.

<a id="theo-doi"></a>

## 3. Các ca cần theo dõi

| Mã            | Trạng thái | Kết quả và bước tiếp theo                                                                                                                                                                                            |
| -------------- | ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TC-038 / CR-01 | FAILED       | API nhận 1,5 VND và tạo bản nháp với HTTP 201, trái BR-004. Chưa phát sinh OTP hay thay đổi số dư. Trên giao diện, nhóm ghi nhận nhập `1.5` thành `15`. Cần sửa cả hai lớp và kiểm thử lại. |
| TC-062         | BLOCKED      | Chưa có môi trường giao diện và API dùng chứng chỉ TLS để xác minh đường truyền. Cần kiểm tra HTTPS, chứng chỉ và cách xử lý HTTP.                                                                |
| TC-067         | NOT RUN      | Chưa ghi nhận phiên đánh giá khả năng sử dụng theo kịch bản trên thiết bị hoặc trình duyệt đích. Bốn ca tích hợp Flutter chưa thay thế được đánh giá này.                                  |

## 4. Tiếp nhận dự án

1. Từ thư mục gốc, làm theo [README](../README.md#setup) để tạo `.env`, khởi động Docker Compose và chạy Flutter. Khi `SEED_DEMO_DATA=true`, backend tạo dữ liệu mẫu.
2. Kiểm tra [API health](http://127.0.0.1:8000/health) trả về `{"status":"ok"}`. Dùng [Mailpit](http://127.0.0.1:8025) để nhận OTP và [Swagger UI](http://127.0.0.1:8000/docs) để kiểm tra API quản trị.
3. Dùng hai tài khoản demo để chuyển một số tiền VND nguyên hợp lệ. Đối chiếu mã tham chiếu, số dư, chiều tiền và thông báo. Nếu mất phản hồi, tra cứu giao dịch trước khi gửi yêu cầu mới.
4. Sau mỗi thay đổi, chạy [bộ kiểm thử liên quan](../README.md#testing) trên dữ liệu thử riêng. Ghi kết quả, phiên bản và minh chứng vào hồ sơ bàn giao trước khi đổi trạng thái.

**Nguồn đối chiếu** gồm [mã nguồn tại b3bf137](https://github.com/KuroNekoW/Online-banking-app/tree/b3bf137e72ffdcfdd704bde980469094c4636c10), bảng phân công cuối kỳ và `Test_Report.xlsx` ngày 27/12/2026 trong gói báo cáo của nhóm. Xem các sheet System, RTM, Coverage, Hồi quy và Security.
