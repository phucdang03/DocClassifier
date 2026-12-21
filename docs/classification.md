# Phân loại tài liệu đa nhãn

## Nâng cấp từ 0007

Dừng backend và các tiến trình ghi cũ. Sao lưu PostgreSQL và backend/storage cùng thời điểm, giữ nguyên .env, tên dự án Compose và volume. Thử trên bản sao trước khi dùng với dữ liệu thật. Từ thư mục gốc chạy lần lượt các lệnh sau.

```bash
docker compose up -d db
docker compose build backend
docker compose run --rm backend alembic current
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend alembic current
docker compose up -d backend
```

Kết quả mong đợi là 0017 (head). Migration 0008 tạo bảng predictions. Hạ xuống 0007 sẽ xóa toàn bộ lịch sử dự đoán. Các mô hình và nhãn kiểm duyệt hiện tại được giữ nguyên.

## Thử bằng Swagger

Mở http://localhost:8000/docs và đăng nhập. Cần có mô hình active của bộ nhãn muốn dùng. Admin có thể kích hoạt theo [bước 5](deployment.md) và kiểm tra GET /api/label-sets/1/deployment/readiness. Thay ID bộ nhãn 1 và tài liệu 15 trong ví dụ bằng ID thực tế.

1. Thử văn bản trực tiếp bằng POST /api/predictions/preview. Endpoint này yêu cầu đăng nhập và không lưu văn bản hay kết quả vào bảng predictions.

```json
{"label_set_id":1,"text":"Bộ phim kể về cuộc chiến và hành trình trở về của một gia đình."}
```

2. Để phân loại và lưu lịch sử, tải tài liệu lên, chờ trạng thái extracted rồi gọi POST /api/documents/15/predictions.

```json
{"label_set_id":1}
```

3. HTTP 201 trả kết quả mới. Dùng trường id của kết quả để đọc lại bằng GET /api/documents/15/predictions/{prediction_id}. Mỗi lần POST thành công tạo một bản ghi riêng.
4. Gọi GET /api/documents/15/predictions?label_set_id=1&limit=20&offset=0 để xem lịch sử mới nhất trước. Bỏ label_set_id để xem mọi bộ trên tài liệu này. Limit từ 1 đến 100.

## Đọc kết quả

- model_version_id là ID mô hình thực sự dùng khi xử lý yêu cầu. model_version là số phiên bản trong bộ nhãn. Người gọi không tự chỉ định mô hình hay ngưỡng. Mỗi yêu cầu nạp lại và kiểm tra tệp mô hình đang active.
- scores sắp theo probability giảm dần, cùng điểm thì theo label_id tăng dần. Mỗi mục chứa label_id, name, probability, threshold và selected. Xác suất được tính độc lập cho từng nhãn nên tổng có thể vượt 1. Ngưỡng lấy từ mô hình. Nhãn được chọn khi probability lớn hơn hoặc bằng threshold.
- predicted_label_ids chứa tất cả ID đạt ngưỡng. Danh sách này có thể rỗng dù scores có điểm. Nếu no_features là true thì văn bản không có đặc trưng nào thuộc từ vựng, cả hai danh sách đều rỗng. Đây là quyết định từ chối dự đoán của API. Điểm đánh giá ở bước 4 vẫn bao gồm dự đoán gốc của bộ phân loại khi vector toàn 0.
- text_sha256 là mã băm SHA-256 của văn bản UTF-8 đã trích xuất lúc dự đoán. Lịch sử giữ nguyên tên nhãn, điểm và ngưỡng kể cả khi chuyển mô hình. Bảng predictions không sao chép toàn văn. Chuyển vào thùng rác giữ lịch sử. Chỉ xóa hẳn khỏi kho trực tuyến mới xóa lịch sử tương ứng.
- Chỉ chủ kho được dự đoán và đọc lịch sử của tài liệu. Không tự động gán nhãn hoặc cập nhật trạng thái duyệt. Dataset huấn luyện vẫn lấy từ kết quả được chia sẻ và phê duyệt độc lập.
- HTTP 401 khi chưa đăng nhập, 404 khi không truy cập được tài liệu, không có dự đoán tương ứng hoặc chưa có mô hình active. HTTP 409 khi chưa trích xuất được nội dung hoặc mô hình không vượt qua kiểm tra. HTTP 422 nếu body không hợp lệ hoặc văn bản xem thử trống.

## Kiểm thử

Chạy `python -m pytest -q tests/test_predictions.py` trong backend sau khi cài requirements-dev.txt. Các ca kiểm thử tự tạo dữ liệu tạm, huấn luyện, kích hoạt và chuyển phiên bản. API xử lý từng yêu cầu đồng bộ. Chưa có tác vụ tự chạy sau upload hoặc phân loại hàng loạt.
