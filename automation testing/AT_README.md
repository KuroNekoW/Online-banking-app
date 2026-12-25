
# Automation Testing - Online Banking App

## 1. Giới thiệu

Bộ kiểm thử tự động Backend sử dụng Pytest, FastAPI TestClient,
PostgreSQL và Docker. Môi trường kiểm thử được tách biệt với
database chính của ứng dụng.

## 2. Yêu cầu

- Docker Desktop
- Docker Compose
- Microsoft Excel (để xem báo cáo)

## 3. Cấu trúc thư mục

| File             | Chức năng                                 |
| ---------------- | ------------------------------------------- |
| compose.yaml     | Cấu hình môi trường kiểm thử Docker  |
| helpers.py       | Các hàm và dữ liệu hỗ trợ kiểm thử |
| test_full.py     | 113 test case chức năng và tích hợp    |
| test_extra.py    | 50 test case bổ sung                       |
| test_coverage.py | 15 test case White-box                      |
| run.py           | Điều phối quá trình kiểm thử         |
| report.py        | Tổng hợp và xuất báo cáo              |
| reports/         | Lưu kết quả kiểm thử                   |

## 4. Hướng dẫn chạy

Khởi động Docker Desktop và mở Terminal tại thư mục gốc project.

```bash
cd "automation testing full"
```

Chạy toàn bộ test case:

```bash
docker compose up --build --abort-on-container-exit --exit-code-from test
```

Dọn dẹp container sau khi hoàn thành:

```bash
docker compose down
```

## 5. Xem kết quả

Sau khi chạy, kết quả được lưu trong thư mục `reports/`.

| File                        | Nội dung                                           |
| --------------------------- | --------------------------------------------------- |
| Automation_Test_Report.xlsx | Báo cáo kiểm thử tổng hợp                     |
| api.xml                     | Kết quả kiểm thử định dạng JUnit XML         |
| coverage.json               | Dữ liệu độ bao phủ mã nguồn                  |
| coverage/index.html         | Báo cáo Coverage trực quan theo từng dòng code |

## 6. Phân tích kết quả

### Báo cáo Excel

| Sheet                | Nội dung                                     |
| -------------------- | --------------------------------------------- |
| Tổng quan           | Thống kê kết quả toàn bộ test case      |
| Theo chức năng     | Kết quả theo từng nhóm chức năng        |
| Chi tiết kiểm thử | Mô tả, kết quả mong đợi và thực tế   |
| Code Coverage        | Độ bao phủ mã nguồn theo từng file      |
| Missing Coverage     | Các dòng và nhánh chưa được thực thi |

### Ý nghĩa các chỉ số

| Chỉ số           | Ý nghĩa                                      |
| ------------------ | ---------------------------------------------- |
| PASS               | Kết quả thực tế đúng với mong đợi     |
| FAIL               | Kết quả thực tế khác với mong đợi      |
| ERROR              | Phát sinh lỗi trong quá trình kiểm thử   |
| SKIPPED            | Test case bị bỏ qua                          |
| Pass Rate          | Tỷ lệ test case thành công                 |
| Statement Coverage | Tỷ lệ câu lệnh đã được thực thi      |
| Branch Coverage    | Tỷ lệ nhánh đã được thực thi          |
| Combined Coverage  | Độ bao phủ tổng hợp câu lệnh và nhánh |

## 7. Kết quả kiểm thử tham chiếu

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

## 8. Lưu ý

- Đóng file Excel trước khi chạy lại.
- Báo cáo cũ sẽ được ghi đè sau mỗi lần chạy.
- Database kiểm thử được khởi tạo độc lập với database chính.
- Coverage chỉ áp dụng cho mã nguồn Backend trong phạm vi `app`.
- Coverage 100% không đồng nghĩa với hệ thống hoàn toàn không có lỗi.
