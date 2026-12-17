# Phản hồi và huấn luyện lại

## Nâng cấp từ 0008

Dừng backend và các tiến trình ghi cũ. Sao lưu PostgreSQL và backend/storage cùng thời điểm. Giữ nguyên .env, tên dự án Compose và volume. Thử trên bản sao trước khi dùng dữ liệu thật. Từ thư mục gốc chạy lần lượt các lệnh sau.

```bash
docker compose up -d db
docker compose build backend
docker compose run --rm backend alembic current
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend alembic current
docker compose up -d backend
```

Kết quả cần thấy là 0009 (head). Migration thêm prediction_id cho sự kiện gán nhãn. Lịch sử cũ giữ nguyên với prediction_id rỗng. Hạ về 0008 làm mất liên kết giữa phản hồi và dự đoán.

## Thử bằng Swagger

Mở http://localhost:8000/docs. Ví dụ dùng tài liệu 15, bộ nhãn 1, dự đoán 42, mô hình nguồn 12. Thay bằng ID thật. Dùng tài liệu mới đã trích xuất, có nội dung khác các mẫu validation và test của mô hình nguồn.

### 1. Xem và gửi phản hồi

Chủ tài liệu hoặc admin gọi POST /api/documents/15/predictions với `{"label_set_id":1}`. Lấy id của dự đoán đã lưu theo [bước 6](classification.md). Preview không tạo ID. Xem nhãn hiện hành và revision qua GET /api/documents/15/annotations/1.

Gọi POST /api/documents/15/predictions/42/feedback với một trong các lựa chọn sau. Ví dụ giả sử revision hiện tại là 0.

| Mục đích | Body |
|---|---|
| Đồng ý với các nhãn AI chọn | `{"decision":"accept","expected_revision":0}` |
| Thay bằng danh sách nhãn đầy đủ đã sửa | `{"decision":"correct","label_ids":[7,9],"expected_revision":0,"note":"Đã đối chiếu nội dung"}` |
| Bỏ toàn bộ nhãn AI đã chọn | `{"decision":"correct","label_ids":[],"confirm_empty":true,"expected_revision":0}` |
| Xác nhận AI không chọn nhãn nào khi có đặc trưng | `{"decision":"accept","confirm_empty":true,"expected_revision":0}` |

**Thao tác này thay thế nhãn hiện hành của đúng bộ và gửi duyệt trong một giao dịch.** Nhãn của bộ khác giữ nguyên. Bản dự đoán gốc không đổi. Với no_features=true, cần dùng correct để gán nhãn thủ công. Không dùng correct để gửi lại đúng tập nhãn AI đã chọn khi có đặc trưng.

Kết quả trả về trạng thái completed và revision mới. Thay đổi nhãn và gửi duyệt có thể tăng revision hai lần. Dùng số trả về thay vì tự cộng. Nếu đang completed hoặc approved, cần mở lại theo [bước 2](annotations.md). Khi nội dung đã thay đổi, cần tạo dự đoán mới.

### 2. Duyệt độc lập

Tài khoản admin khác xem GET /api/annotations?label_set_id=1&status=completed. Đọc GET /api/documents/15/annotations/1/history để tìm prediction_id của lần gửi. Xem phần thay đổi với GET /api/documents/15/predictions/42/feedback?limit=20&offset=0. Mỗi lần gửi có danh sách nhãn thêm và bỏ cùng kết quả xử lý của lần đó. Dùng GET /api/documents/15/annotations/1 để biết trạng thái hiện tại sau khi mở lại.

Gọi POST /api/documents/15/annotations/1/review với revision thực tế.

```json
{"expected_revision":2,"decision":"approve","note":"Đã kiểm tra độc lập"}
```

Để trả lại, dùng reject và ghi lý do. Người gửi hoặc gán nhãn không thể tự duyệt. Nếu văn bản đã thay đổi khi đang chờ duyệt, trả lại rồi tạo dự đoán mới.

### 3. Huấn luyện lại

Admin gọi POST /api/models/12/retrain với `{}` để kế thừa cấu hình mô hình nguồn và loại mẫu rỗng. Muốn đưa các mẫu rỗng đã xác nhận vào dataset, gửi `{"include_empty":true}`. Nếu gửi trường training thì các tham số còn thiếu dùng mặc định [bước 4](training.md).

```json
{"include_empty":false,"training":{"max_features":30000,"ngram_max":2,"c":1.0,"threshold":0.5,"balanced":true}}
```

- Hệ thống tạo phiên bản mới của dataset nguồn từ **tất cả** bản approved hiện hành đúng bộ trên tài liệu extracted, kể cả nhãn thủ công. Phản hồi có văn bản không còn khớp bị loại. Mẫu đã mở lại hoặc bị trả lại không được dùng.
- Tài liệu cũ giữ tập của phiên bản nguồn. Nội dung trùng sau khi chuẩn hóa khoảng trắng đi cùng tập. Nội dung mới vào train. Cần ít nhất một phản hồi đã duyệt trong train và đủ dữ liệu để học. Nếu chỉ có phản hồi trong validation hoặc test, API trả 409. Dữ liệu đánh giá có thể thay đổi khi nhãn được sửa hoặc mẫu không còn đủ điều kiện.
- Mô hình nguồn xác định dataset và cấu hình. Phản hồi có thể đến từ các phiên bản mô hình khác cùng bộ nhãn. Mỗi lần gọi thành công tạo dataset frozen và mô hình candidate mới, kể cả khi phản hồi đã dùng trước đó. Huấn luyện chạy đồng bộ và giữ giao dịch trong lúc học. Tránh gửi lặp.
- HTTP 201 trả model mới. Xem config.retraining để biết ID mô hình nguồn, dataset, số phiên bản và số mẫu phản hồi trong train. Nếu huấn luyện lỗi, giao dịch bị hủy. Mô hình đang active không bị thay thế. Kiểm tra điểm đánh giá, dữ liệu và tệp trước khi kích hoạt theo [bước 5](deployment.md).

## Kiểm thử

Dùng Python 3.12 và requirements-dev.txt từ backend. Chạy `python -m pytest -q tests/test_feedback.py` hoặc `python -m pytest -q` cho toàn bộ backend.
