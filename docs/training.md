# Huấn luyện mô hình đa nhãn

Schema 0014 chỉ cho phép huấn luyện từ [nguồn đã xác minh](privacy.md). Nếu đã hoàn thành [bước 3](datasets.md), giữ nguyên database và thư mục storage. Từ thư mục gốc, chạy lệnh sau để cài các thư viện ML mới trong image.

```bash
docker compose up -d --build backend
```

Nếu chạy Python trực tiếp, dùng Python 3.12 trong backend và cài lại requirements.txt. Với môi trường kiểm thử, cài requirements-dev.txt.

## Thử trên Swagger

1. Mở http://localhost:8000/docs và đăng nhập admin bằng Authorize.
2. Gọi GET /api/datasets/5/versions rồi GET /api/datasets/5/versions/1. Thay 5 bằng ID dataset và 1 bằng trường version của bản frozen. Kiểm tra phân bố bằng GET /api/datasets/5/versions/1/items?split=train. Cần ít nhất hai mẫu train có tập nhãn khác nhau và văn bản tạo được từ vựng.
3. Gọi POST /api/datasets/5/versions/1/train với body `{}` hoặc cấu hình mặc định dưới đây.

```json
{
  "max_features": 30000,
  "ngram_max": 2,
  "c": 1.0,
  "threshold": 0.5,
  "balanced": true
}
```

4. HTTP 201 trả về id mô hình, version tăng dần trong bộ nhãn, config, metrics và trạng thái candidate. Lần gọi mới tạo phiên bản mới. Backend không tự kích hoạt mô hình.
5. Admin có thể xem GET /api/models/{model_id} và GET /api/models?label_set_id=1&limit=20&offset=0. Bộ lọc dataset_version_id dùng khóa id của bản dữ liệu, khác số version trên URL huấn luyện.

HTTP 403 báo thiếu quyền, 404 khi không tìm thấy bản yêu cầu, 409 khi dùng nháp hoặc xung đột lưu, 422 khi cấu hình hoặc dữ liệu train không hợp lệ.

## Cách đọc kết quả

- TF-IDF học từ vựng và trọng số chỉ trên train, dùng từ đơn và cặp từ liên tiếp khi ngram_max bằng 2. Mỗi nhãn có một Logistic Regression nhị phân, theo chiến lược One-vs-Rest. C nhỏ tăng mức điều chuẩn. balanced bật trọng số cân bằng hai lớp. Xác suất từ threshold trở lên được tính là có nhãn.
- Xem metrics.validation để chọn cấu hình. Dùng metrics.test để báo cáo sau khi chốt cấu hình. Không chọn tham số dựa trên test. Tập rỗng trả null. Không có tập đánh giá thì chưa thể kết luận về khả năng tổng quát hóa.
- F1 micro tính gộp quyết định của các nhãn. F1 macro lấy trung bình các F1 riêng, gồm cả nhãn không có mẫu dương trong tập đánh giá. Phép chia không xác định nhận 0. exact_match là tỷ lệ tài liệu đúng toàn bộ tập nhãn. per_label cho biết precision, recall, F1 và số mẫu dương.
- constant_label_ids liệt kê nhãn có trong mọi mẫu train, luôn dự đoán dương. unseen_label_ids là nhãn chỉ gặp lúc đánh giá và được tính là bỏ sót. Nếu có các trường hợp này, kiểm tra lại phân bố và bổ sung dữ liệu. unconverged_label_ids báo các bộ phân loại chưa hội tụ.

## Lưu trữ và giới hạn

Tệp joblib nằm trong backend/storage/models theo cấu hình mặc định. Tệp chứa bộ TF-IDF, các bộ phân loại, thứ tự ID, tên nhãn và ngưỡng. Cơ sở dữ liệu lưu đường dẫn tương đối, SHA-256, phiên bản scikit-learn, cấu hình, ánh xạ chỉ số và điểm đánh giá. Sao lưu storage cùng database. Chỉ nạp tệp từ nguồn tin cậy với môi trường tương thích.

Huấn luyện chạy đồng bộ và đọc dữ liệu vào RAM. Tránh gửi lặp khi đang chờ. Nếu kết nối bị ngắt, kiểm tra danh sách trước khi gửi lại. Bước này chưa có hàng đợi, giao diện, kích hoạt mô hình hay API dự đoán.

Chạy `python -m pytest -q tests/test_training.py` trong backend để thử luồng huấn luyện. Dữ liệu và tệp mô hình của bài kiểm thử dùng thư mục tạm.
