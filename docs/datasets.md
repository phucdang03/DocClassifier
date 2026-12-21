# Quản lý tập dữ liệu

Xem [hướng dẫn nâng cấp](privacy.md) trước khi dùng dữ liệu cũ. Các phiên bản tạo trước 0012 được bảo toàn và cách ly khỏi API.

```bash
docker compose up -d --build backend
docker compose exec backend alembic current
```

Kiểm tra kết quả là 0016. Mở http://localhost:8000/docs và dùng Authorize. Admin tạo dataset, tạo phiên bản, đóng băng và xóa nháp. Admin chỉ xem và xuất bản chụp từ nguồn đã xác minh. Tài khoản user không có quyền truy cập module này.

## Theo dõi nguồn và rút quyền

Từ 0013, mẫu mới lấy nhãn của bản gửi đã duyệt và tham chiếu đúng `training_contributions` qua tài liệu, bộ nhãn và `submission_revision`. Việc sửa nhãn riêng không làm đổi mẫu. Mẫu cũ và dữ liệu DEMO không có liên kết chính xác sẽ để trống revision.

Khi chủ kho rút quyền, các phiên bản có mẫu của tài liệu trong bộ đó được đánh dấu `withdrawal_affected=true`. Admin vẫn xem được danh sách phiên bản. Truy cập chi tiết, xuất và huấn luyện bị chặn, kể cả khi chủ kho chia sẻ lại. Tạo phiên bản mới từ các bản gửi hợp lệ. Xem [quy trình xử lý](privacy.md).

## Thử với dữ liệu đã duyệt

Chuẩn bị ít nhất một tài liệu có nhãn đã được duyệt theo bước 2. Thay các ID trong ví dụ bằng ID thật. Các đường dẫn dưới đây tính từ /api/datasets.

| Thao tác | Đường dẫn | Dữ liệu hoặc kết quả |
|---|---|---|
| POST | /api/datasets (đường dẫn đầy đủ) | `{"name":"Phim","label_set_id":1}` |
| GET | ?label_set_id=1 | Tra ID dataset, ví dụ 5 |
| POST | /5/versions | `{"seed":42,"validation_percent":10,"test_percent":10,"include_empty":false}` hoặc `{}` để dùng mặc định |
| GET | /5/versions | Liệt kê phiên bản mới nhất trước. Dùng trường version trong URL, không dùng id |
| GET | /5/versions/1 | Tổng số mẫu, số mẫu rỗng, phân bố theo tập và nhãn |
| GET | /5/versions/1/items?split=train&limit=10&offset=0 | Kiểm tra nội dung và nhãn trước khi đóng băng |
| DELETE | /5/versions/1 | Chỉ dùng khi muốn bỏ nháp. Số phiên bản nháp mới nhất có thể được dùng lại sau khi xóa |
| POST | /5/versions/1/freeze | Khóa phiên bản đã kiểm tra |
| GET | /5/versions/1/export?split=train | Tải JSONL của train. Bỏ split để tải cả ba tập |

Mỗi dòng JSONL có dạng sau.

```json
{"document_id":15,"text":"Nội dung phim","split":"train","labels":[{"label_id":7,"name":"Drama"}]}
```

## Quy tắc chọn mẫu

- Khi tạo phiên bản, hệ thống lấy các tài liệu extracted có văn bản khác trắng còn khớp với bản được chủ kho đồng ý chia sẻ và sự kiện approved đúng revision hiện tại của bộ nhãn. Chỉ khi bật include_empty mới lấy thêm các mẫu rỗng được xác nhận và duyệt. Không dùng dữ liệu chưa duyệt làm mẫu âm.
- Văn bản và tên nhãn được sao chép ngay lúc tạo nháp. Mở lại hoặc sửa nhãn nguồn không cập nhật bản sao. Tạo phiên bản khác để lấy dữ liệu mới. Khóa ngoại ngăn xóa hẳn tài liệu và nhãn còn được tham chiếu, kể cả trong nháp.
- Hệ thống nhóm văn bản giống nhau sau khi chuẩn hóa khoảng trắng rồi sắp xếp bằng SHA-256 với seed. Tỷ lệ tính trên nhóm nên số tài liệu thực tế có thể lệch. Luôn dành chỗ cho train. Với ít nhóm, validation hoặc test có thể rỗng. Kiểm tra thống kê trước khi freeze. Chưa phân tầng theo nhãn.
- Cùng nguồn và cấu hình cho cùng cách chia. Khi nguồn thay đổi, nhóm có thể chuyển tập. Hãy lưu cấu hình riêng nếu cần tạo lại vì database chỉ lưu kết quả chia. Dùng cùng một bản frozen khi so sánh mô hình.
- API trả 409 khi không có mẫu phù hợp, tên trùng trong cùng bộ, xuất nháp hoặc sửa bản frozen. Lỗi 422 thường do tỷ lệ không hợp lệ. Tổng hai tỷ lệ phải dưới 100.
- Khóa frozen áp dụng qua API. Không sửa bảng trực tiếp. Khi tạo phiên bản, backend đọc dữ liệu đủ điều kiện vào bộ nhớ. Cần đo tải trước khi dùng với kho tài liệu lớn.

## Kiểm thử

Từ backend với Python 3.12 và requirements-dev.txt, chạy `python -m pytest -q`, `ruff check .` và `ruff format --check .`. Các ca riêng cho bước này nằm trong tests/test_datasets.py.
