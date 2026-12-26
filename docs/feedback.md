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

Kết quả cần thấy là 0020 (head). Migration 0009 thêm prediction_id cho sự kiện gán nhãn. Lịch sử cũ giữ nguyên với prediction_id rỗng. Hạ về 0008 làm mất liên kết giữa phản hồi và dự đoán.

## Thử bằng Swagger

Mở http://localhost:8000/docs. Ví dụ dùng tài liệu 15, bộ nhãn 1, dự đoán 42, mô hình nguồn 12. Thay bằng ID thật. Dùng tài liệu mới đã trích xuất, có nội dung khác các mẫu validation và test của mô hình nguồn.

### 1. Xem và gửi phản hồi

Chủ tài liệu gọi POST /api/documents/15/predictions với `{"label_set_id":1}`. Lấy id của dự đoán đã lưu theo [bước 6](classification.md). Preview không tạo ID. Xem nhãn hiện hành và revision qua GET /api/documents/15/annotations/1.

Dùng POST `/api/documents/15/predictions/42/feedback`. Ví dụ dưới đây dùng revision cá nhân 0. Với thao tác lưu riêng, bỏ `share_for_training` hoặc đặt `false`.

| Mục đích | JSON |
|---|---|
| Giữ nhãn AI đề xuất | `{"decision":"accept","expected_revision":0}` |
| Lưu danh sách đã sửa | `{"decision":"correct","label_ids":[7,9],"expected_revision":0,"note":"Đã đọc lại"}` |
| Bỏ toàn bộ nhãn AI đã chọn | `{"decision":"correct","label_ids":[],"confirm_empty":true,"expected_revision":0}` |
| Xác nhận khi AI không chọn nhãn nào | `{"decision":"accept","confirm_empty":true,"expected_revision":0}` |

**Lưu riêng** thay thế nhãn của bộ đang chọn, ghi sự kiện `feedback_saved` và giữ nguyên bản gửi đã có. Lịch sử phản hồi trả trạng thái `saved`. Khi `no_features=true`, dùng `correct` để gán thủ công. Dùng revision trả về cho lần chỉnh sửa tiếp theo. Nếu hai tab cùng ghi dựa trên một revision, lần ghi sau nhận 409.

**Chia sẻ có xác nhận** là bước riêng trên giao diện. Khi chủ kho đồng ý, gửi POST `/api/documents/15/annotations/1/submit` với `{"expected_revision":1,"share_for_training":true}` nếu vừa lưu lần 1. Bản gửi kế thừa liên kết dự đoán khi sự kiện ngay trước là lưu phản hồi. API cũ vẫn hỗ trợ gửi kèm `"share_for_training":true` trong yêu cầu phản hồi khi đã có xác nhận. Không tự đặt cờ này mặc định. Khi gửi danh sách rỗng, thêm `"confirm_empty":true`.

### 2. Duyệt độc lập

Admin độc lập xem GET /api/reviews?label_set_id=1, sau đó GET /api/reviews/15?label_set_id=1. Chỉ chủ kho được xem lịch sử qua GET /api/documents/15/annotations/1/history và GET /api/documents/15/predictions/42/feedback.

Gọi POST /api/documents/15/annotations/1/review với revision thực tế.

```json
{"expected_revision":2,"decision":"approve","note":"Đã kiểm tra độc lập"}
```

Để trả lại, dùng reject và ghi lý do. Người gửi hoặc gán nhãn không thể tự duyệt. Nếu văn bản thay đổi, chủ kho có thể rút quyền và tạo dự đoán mới.

### 3. Huấn luyện lại

Admin gọi POST /api/models/12/retrain với `{}` để kế thừa cấu hình mô hình nguồn và loại mẫu rỗng. Muốn đưa các mẫu rỗng đã xác nhận vào dataset, gửi `{"include_empty":true}`. Nếu gửi trường training thì các tham số còn thiếu dùng mặc định [bước 4](training.md).

```json
{"include_empty":false,"training":{"max_features":30000,"ngram_max":2,"c":1.0,"threshold":0.5,"balanced":true}}
```

- Hệ thống tạo phiên bản mới của dataset nguồn từ các bản approved được chủ kho chia sẻ, còn khớp nội dung, đúng bộ trên tài liệu extracted, kể cả nhãn thủ công. Phản hồi có văn bản không còn khớp bị loại. Mẫu đã rút quyền, mở lại hoặc bị trả lại không được dùng. Thay đổi nhãn cá nhân không sửa bản đã gửi.
- Tài liệu cũ giữ tập của phiên bản nguồn. Nội dung trùng sau khi chuẩn hóa khoảng trắng đi cùng tập. Nội dung mới vào train. Cần ít nhất một phản hồi đã duyệt trong train và đủ dữ liệu để học. Nếu chỉ có phản hồi trong validation hoặc test, API trả 409. Dữ liệu đánh giá có thể thay đổi khi nhãn được sửa hoặc mẫu không còn đủ điều kiện.
- Mô hình nguồn xác định dataset và cấu hình. Phản hồi có thể đến từ các phiên bản mô hình khác cùng bộ nhãn. Mỗi lần gọi thành công tạo dataset frozen và mô hình candidate mới, kể cả khi phản hồi đã dùng trước đó. Huấn luyện chạy đồng bộ và giữ giao dịch trong lúc học. Tránh gửi lặp.
- HTTP 201 trả model mới. Xem config.retraining để biết ID mô hình nguồn, dataset, số phiên bản và số mẫu phản hồi trong train. Nếu huấn luyện lỗi, giao dịch bị hủy. Mô hình đang active không bị thay thế. Kiểm tra điểm đánh giá, dữ liệu và tệp trước khi kích hoạt theo [bước 5](deployment.md).

## Kiểm thử

Dùng Python 3.12 và requirements-dev.txt từ backend. Chạy `python -m pytest -q tests/test_feedback.py` hoặc `python -m pytest -q` cho toàn bộ backend.
