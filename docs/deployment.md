# Quản lý và triển khai phiên bản mô hình

## Nâng cấp từ bước 4

Dừng backend cũ và các tiến trình ghi. Sao lưu PostgreSQL và backend/storage cùng thời điểm. Giữ nguyên .env, volume, thư mục storage và tên dự án Compose. Thử trên bản sao trước khi chạy với dữ liệu thật. Từ thư mục gốc chạy lần lượt các lệnh sau.

```bash
docker compose up -d db
docker compose build backend
docker compose run --rm backend alembic current
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend alembic current
docker compose up -d backend
```

Kết quả cuối cần là 0015 (head). Xem [điều kiện xác minh nguồn](privacy.md) trước khi kích hoạt hoặc quay lui. Migration 0007 của GitHub thêm deployment_events. Các mô hình cũ giữ trạng thái hiện có và bắt đầu ở revision 0 nếu chưa có lịch sử. Hạ schema bằng alembic downgrade 0006 sẽ xóa lịch sử triển khai và giữ trạng thái hiện hành. Để quay lại mô hình cũ, dùng API rollback bên dưới.

## Thử trên Swagger

Mở http://localhost:8000/docs và đăng nhập admin. Chuẩn bị hai candidate theo [bước 4](training.md). Ví dụ dùng bộ nhãn 1 và model có id 12, 13. Thay bằng id thực tế, không dùng trường version. Admin được xem, kiểm tra tệp và trạng thái sẵn sàng. Chỉ admin được thay đổi triển khai.

1. GET /api/models?label_set_id=1&status=candidate để chọn mô hình sau khi xem kết quả validation. Có thể lọc active hoặc archived.
2. POST /api/models/12/verify để kiểm tra tệp. Không cần body.
3. GET /api/label-sets/1/deployment để lấy active_id và revision. Nếu chưa triển khai, active_id là null.
4. Dùng các thao tác dưới đây với đường dẫn gốc /api/label-sets/1/deployment. Mỗi lần ghi thành công tăng revision của bộ nhãn lên một. Ví dụ bắt đầu từ 0.

| Phương thức | Đường dẫn thêm | Body hoặc kết quả |
|---|---|---|
| POST | /activate | `{"model_id":12,"expected_revision":0,"note":"Đã kiểm tra validation"}` |
| GET | /readiness | `{"model_id":12,"ready":true}` |
| POST | /activate | `{"model_id":13,"expected_revision":1,"note":"Đổi sang bản mới"}` |
| POST | /rollback | `{"model_id":12,"expected_revision":2,"note":"Khôi phục bản ổn định"}` |
| GET | /history?limit=20&offset=0 | Lịch sử mới nhất trước, có ID người thao tác, thời gian, lý do và ID mô hình trước và sau |
| POST | /deactivate | `{"expected_revision":3,"note":"Tạm dừng phục vụ"}` |

## Quy tắc vận hành

- Mỗi bộ nhãn có tối đa một active. Activate nhận candidate. Rollback nhận archived của cùng bộ và cần chỉ rõ đích. Sau deactivate, dùng rollback để phục hồi bản vừa dừng. Việc thay đổi trạng thái và ghi lịch sử nằm trong một giao dịch.
- Hệ thống kiểm tra dataset frozen, phiên bản xử lý, scikit-learn, đường dẫn và SHA-256 trước khi nạp đúng các byte đã kiểm tra. Sau đó đối chiếu nhãn, thứ tự, ngưỡng và thử tính xác suất. Nếu đích lỗi, mô hình hiện tại vẫn giữ nguyên. Các kiểm tra này không đánh giá chất lượng dự đoán.
- HTTP 409 có thể do revision cũ, trạng thái không hợp lệ hoặc tệp lỗi. Đọc detail, lấy lại trạng thái và kiểm tra lịch sử trước khi thử lại. HTTP 404 khi sai bộ, sai ID hoặc gọi readiness khi chưa có active. HTTP 422 khi thiếu lý do hoặc dữ liệu gửi sai.
- Readiness kiểm tra lại tệp ở mỗi lần gọi. Nếu tệp active hỏng sau triển khai, quản trị viên có thể rollback sang bản khác còn tốt. Không tự động chuyển phiên bản. Tất cả backend dùng chung database phải truy cập được cùng kho tệp tin cậy. Không nạp joblib từ nguồn lạ hoặc cho phép người dùng sửa kho mô hình và mã băm.
- Hàm load_active trong app/services/model_loader.py trả mô hình và bộ dữ liệu đã nạp cho bước 6. Bước này chưa cung cấp API phân loại tài liệu hay cache mô hình.

Chạy `python -m pytest -q tests/test_deployment.py` trong backend để kiểm tra quy trình bằng dữ liệu tạm.
