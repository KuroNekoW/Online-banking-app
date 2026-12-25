# Project TODO Checklist

Checklist phát triển tiếp theo dựa trên Use Case Catalog và phạm vi MVP trong `SE113.R11_Group 5_Mid-term Report.md`, đối chiếu với mã nguồn hiện tại.

> Phạm vi hiện tại là ứng dụng ngân hàng mô phỏng chạy local. Chuyển khoản liên ngân hàng chưa nằm trong checklist triển khai ngay.

## 1. Hoàn thiện các luồng MVP đang có

### Lịch sử giao dịch — UC-C36, UC-C38, UC-C39

- [ ] Bổ sung `start_date` và `end_date` cho API `GET /transactions`.
- [ ] Lọc lịch sử theo khoảng ngày ở backend, dùng cùng một quy ước múi giờ/ngày giữa Flutter và API.
- [ ] Kiểm tra lịch sử chỉ trả giao dịch thuộc tài khoản của người dùng hiện tại.
- [ ] Kiểm tra phân trang và tổng số bản ghi sau khi áp dụng lọc.
- [ ] Kiểm tra app hiển thị đúng giao dịch, chiều tiền vào/ra, số tiền, thời gian, trạng thái và mã tham chiếu.
- [ ] Thêm test backend cho lọc ngày, biên khoảng ngày, phân trang và giao dịch ngoài quyền sở hữu.
- [ ] Thêm widget/service test cho danh sách, kết quả rỗng, lỗi API và lọc ngày.

### Hồ sơ cá nhân — UC-C13, UC-C14

- [x] Thêm màn hình chỉnh sửa hồ sơ và đổi email bằng OTP gửi tới email mới.
- [x] Hiển thị lỗi API khi lưu thất bại, đồng bộ lại hồ sơ sau khi lưu thành công.
- [x] Backend kiểm tra email trùng, gắn OTP với đúng user, chỉ cập nhật sau OTP hợp lệ và ghi audit log.
- [ ] Đổi số điện thoại cần một luồng OTP riêng trước khi mở trường trên UI.
- [x] Backend test tên hợp lệ/không hợp lệ, email OTP đúng user/email trùng và giới hạn resend (32 backend tests passed).

### Người thụ hưởng — UC-C26, UC-C27, UC-C28, UC-C29

- [ ] Thêm thao tác chỉnh sửa người thụ hưởng trên app (API cập nhật đã có).
- [ ] Kiểm tra trùng người thụ hưởng theo chủ sở hữu, số tài khoản và ngân hàng.
- [ ] Sau thêm/sửa/xóa, cập nhật danh sách và xử lý lỗi API rõ ràng.
- [ ] Thêm test backend và widget/service test cho thêm, sửa, xóa, trùng dữ liệu và không có quyền sở hữu.

### Chuyển tiền và tra cứu kết quả — UC-C22, UC-C24, UC-C32, UC-C33, UC-C34

- [ ] Kiểm tra đầy đủ luồng tạo yêu cầu → xem xác nhận → OTP → kết quả thành công/thất bại.
- [ ] Bổ sung hoặc hoàn thiện tra cứu lại giao dịch bằng mã tham chiếu khi app timeout hoặc mất kết nối (FR-027).
- [ ] Đảm bảo UI chỉ báo thành công khi backend xác nhận giao dịch đã hoàn tất.
- [ ] Kiểm tra gửi lặp cùng idempotency key không tạo giao dịch ghi sổ trùng.
- [ ] Thêm test cho số dư không đủ, tài khoản đích không hợp lệ, OTP sai/hết hạn, gửi lặp và lỗi mạng.

## 2. Bổ sung cổng Admin cho MVP

Backend đã có API admin cơ bản; frontend chưa có màn hình tương ứng.

### Đăng nhập và phân quyền — UC-A01

- [ ] Dùng đăng nhập hiện tại cho admin và chặn người không có vai trò ADMIN khỏi khu vực quản trị.
- [ ] Thêm điều hướng/màn hình admin riêng, không hiển thị chức năng quản trị cho customer.
- [ ] Xử lý phiên hết hạn/refresh token và điều hướng về đăng nhập.

### Quản lý khách hàng — UC-A03, UC-A04, UC-A07, UC-A08

- [ ] Hiển thị danh sách khách hàng có phân trang.
- [ ] Thêm tìm kiếm/lọc theo tiêu chí backend hỗ trợ.
- [ ] Hiển thị chi tiết hồ sơ, tài khoản và trạng thái khách hàng.
- [ ] Thêm khóa khách hàng kèm lý do và xác nhận thao tác.
- [ ] Thêm mở khóa khách hàng kèm lý do và xác nhận thao tác.
- [ ] Hiển thị kết quả/lỗi thao tác và tải lại trạng thái sau cập nhật.

### Vai trò và audit — UC-A10

- [ ] Hiển thị vai trò và quyền tương ứng.
- [ ] Thêm luồng gán/thay đổi vai trò theo giới hạn backend, có xác nhận trước khi lưu.
- [ ] Hiển thị audit log cho thao tác quản trị nếu phù hợp với phạm vi giao diện MVP.
- [ ] Thêm test backend/API và widget test cho phân quyền, danh sách, khóa/mở khóa và gán vai trò.

### Authorization và quản lý phiên

- [x] API customer kiểm tra bearer token, tài khoản active, session chưa bị thu hồi và quyền sở hữu tài nguyên.
- [x] API admin chặn customer; thao tác khóa tài khoản/đổi role thu hồi các session hiện hành.
- [x] API từ chối session đã hết hạn kể cả khi access token ký số vẫn còn hạn; có test hồi quy.
- [x] Refresh token được xoay vòng và token cũ bị từ chối khi dùng lại; có test hồi quy.
- [x] Gửi lại OTP chuyển tiền yêu cầu session hợp lệ của đúng chủ giao dịch; OTP đăng ký/reset vẫn dùng được trước đăng nhập.
- [x] Tự khóa tài khoản sau 5 lần đăng nhập sai liên tiếp; admin unlock đặt lại bộ đếm.
  - [x] OTP sai lần thứ 5 báo rõ challenge bị hủy; người dùng có thể resend mã mới sau cooldown ngay trên màn hình đăng ký.
- [x] Đặt giới hạn 50 triệu VND/giao dịch, từ chối tài khoản nhận nội bộ không tồn tại và chống tái sử dụng idempotency key với payload khác.
- [x] Khóa hàng tài khoản nguồn khi xác thực/hạch toán để ngăn hai giao dịch đồng thời chi tiêu vượt số dư.
- [ ] Bổ sung rate limit cho đăng nhập, đăng ký, gửi lại OTP và yêu cầu reset mật khẩu; hiện phù hợp demo local nhưng chưa chống brute force/abuse khi public.
- [ ] Ẩn khác biệt tài khoản tồn tại/không tồn tại trong password reset và đăng ký nếu cần tránh account enumeration.
- [ ] Áp dụng permission code theo từng admin endpoint; hiện mọi tài khoản có role `ADMIN` dùng được toàn bộ API admin.
- [ ] Bổ sung session management (xem/thu hồi phiên theo thiết bị) nếu nằm trong phạm vi sản phẩm.
- [ ] Chuyển email/số điện thoại hồ sơ sang luồng xác minh OTP trước khi cho phép thay đổi.

## 3. Kiểm thử và chất lượng

  - [x] Chạy backend tests trên database `postgres-test`, không dùng database phát triển (32 passed).
- [ ] Chạy `flutter analyze` và xử lý lỗi analyzer thuộc thay đổi của project.
- [ ] Mở rộng Flutter smoke test thành widget tests cho các luồng chính.
- [ ] Thêm integration/E2E test cho đăng nhập, chuyển khoản nội bộ, OTP và lịch sử.
- [ ] Kiểm tra trên Android emulator theo các kích thước màn hình được chọn.
- [ ] Ghi kết quả test và lỗi còn tồn tại trong tài liệu bàn giao.

## 4. Tính năng mở rộng sau MVP

Các mục dưới đây có trong Use Case Catalog của báo cáo nhưng chưa cần làm trước khi MVP ổn định:

- [ ] Sao kê tài khoản: UC-C20, UC-C21.
- [ ] Biên lai giao dịch: UC-C40, UC-C41.
- [ ] Chuyển tiền bằng QR: UC-C25.
- [ ] Thanh toán hóa đơn/nạp tiền điện thoại: UC-C43 đến UC-C49.
- [ ] Quản lý thẻ: UC-C50 đến UC-C56.
- [ ] Tiết kiệm và khoản vay: UC-C57 đến UC-C65.
- [ ] Cài đặt thông báo và hỗ trợ/feedback/khiếu nại: UC-C67 đến UC-C72.
- [ ] Sinh trắc học, quản lý phiên/thiết bị, PIN, hạn mức và tùy chỉnh ứng dụng: UC-C08 đến UC-C12, UC-C73 đến UC-C79.
- [ ] Dashboard quản trị và thao tác quản lý tài khoản ngân hàng: UC-A02, UC-A09.

## 5. Ngoài phạm vi hiện tại

- [ ] Chuyển khoản liên ngân hàng thực tế: chưa triển khai cho tới khi phạm vi được thống nhất lại. Backend hiện mô phỏng trạng thái xử lý; không kết nối ngân hàng ngoài.
- [ ] Tích hợp nhà cung cấp thanh toán hóa đơn, SMS/email production hoặc push notification production.

## Thứ tự thực hiện gợi ý

1. Hoàn thiện lọc lịch sử theo ngày và kiểm tra dữ liệu lịch sử.
2. Bổ sung sửa hồ sơ và sửa người thụ hưởng.
3. Hoàn thiện tra cứu kết quả chuyển khoản sau lỗi mạng.
4. Xây màn hình Admin dựa trên API đang có.
5. Mở rộng test tự động cho các luồng vừa hoàn thiện.
6. Chọn tính năng mở rộng sau khi MVP đã chạy ổn định.
