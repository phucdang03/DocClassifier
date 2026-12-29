# Sprint 36 · Gợi ý kết hợp trên website

## R36.1 · Tìm và sửa nhãn

Mở tài liệu đã trích xuất, chọn bộ nhãn, vào **Nhãn cá nhân → Gợi ý kết hợp → Tìm nhãn phù hợp**. Xem căn cứ của từng nhãn, chọn hoặc bỏ chọn, bổ sung nhãn trong danh sách rồi bấm **Lưu nhãn**. Nếu chưa đủ căn cứ, người dùng vẫn có thể tự gắn nhãn. Luồng khám phá cụm từ cũ vẫn dùng được.

`GET /api/documents/{document_id}/discovery/{label_set_id}/adaptive?history=false` trả tối đa ba nhãn và revision hiện tại, đặt no-store. API kiểm tra chủ tài liệu và quyền xem bộ nhãn. Không ghi prediction, không tạo nhãn, không tự lưu. Khi lưu, giao diện gửi expected_revision qua API gắn nhãn hiện có.

## R36.2 · Các nguồn gợi ý

- Từ khóa dùng tối đa 24.000 ký tự đầu. Trong ba kết quả TF-IDF, mỗi tên trùng cả cụm cộng 1 + độ tương đồng. Nếu mọi nguồn đều thiếu căn cứ, chỉ hiện một kết quả trùng một phần và cảnh báo.
- Bộ nhãn chung có thể dùng mô hình ML đang hoạt động. Mỗi nhãn đạt ngưỡng khi có đặc trưng cộng 2 + xác suất. Bộ riêng bỏ qua nguồn này.
- E5 cục bộ dùng cấu hình E5_DIR hiện có, cần pgvector khi dùng PostgreSQL. Tối đa 64 nhãn, bốn đoạn đầu mỗi đoạn 900 ký tự. Dùng tên và mô tả, nếu thiếu mô tả thì dùng từ vựng của năm chủ đề S35 khi phù hợp. Lấy tối đa ba độ tương đồng từ 0,84 và cách điểm cao nhất không quá 0,012. Mỗi nhãn cộng 1 + độ tương đồng. Giao diện báo khi nguồn tùy chọn không khả dụng.
- Điểm cộng dồn dùng để xếp thứ tự, hòa điểm ưu tiên ID nhỏ. Chỉ mô hình ML trả xác suất. Các ngưỡng và trọng số còn cần kiểm chứng trên hồ sơ nghiệp vụ.

## R36.3 · Lịch sử riêng

Tùy chọn mặc định tắt. Khi bật, mỗi lần tìm dùng tối đa 40 tài liệu đã trích xuất được gắn nhãn thủ công gần nhất bởi chính chủ trong cùng bộ. Bỏ tài liệu hiện tại, thùng rác, nhãn đã tắt, nhãn nhập khẩu và nhãn cũ đã bị thay thế. So sánh TF-IDF từ và cặp từ trên 4.000 ký tự đầu, lấy tối đa ba tài liệu có cosine từ 0,28. Mỗi nhãn cộng 2 + độ tương đồng cao nhất. Không gửi tên, ID hoặc văn bản của tài liệu cũ về trình duyệt. Dữ liệu so sánh chỉ tồn tại trong lần tìm. Sửa và lưu nhãn rồi tìm lại để dùng thay đổi. Không huấn luyện lại mô hình chung.

## R36.4 · Đánh giá ngoại tuyến

Trong backend với cấu hình thử nghiệm và phụ thuộc E5, chạy `python -m app.scripts.benchmark_adaptive --e5-dir /path/to/e5 --wiki-dir /path/to/locked`. Bỏ --wiki-dir để chỉ chạy vi94, bỏ --e5-dir để chỉ đo từ khóa và lịch sử. Script đối chiếu SHA-256 của trích đoạn với scripts/fixtures/wiki35.json. Đo trực tiếp hàm gợi ý với bộ nhãn riêng, không dùng mô hình ML chung. ML được kiểm tra riêng trong test_predictions.py.

| Tập và cấu hình | Đúng nhãn đầu | Đúng toàn bộ nhãn | Không gợi ý | Nhãn thừa | Nhãn thiếu |
|---|---:|---:|---:|---:|---:|
| vi94 · Khám phá cũ | 5/20 | 1/20 | 13 | 4 | 27 |
| vi94 · Từ khóa mới | 5/20 | 1/20 | 13 | 2 | 27 |
| vi94 · Từ khóa và lịch sử | 9/20 | 4/20 | 10 | 2 | 22 |
| vi94 · Từ khóa và E5 | 19/20 | 12/20 | 1 | 2 | 6 |
| vi94 · Từ khóa, E5 và lịch sử | 20/20 | 14/20 | 0 | 3 | 3 |
| Wiki · Khám phá cũ | 23/40 | 2/40 | 1 | 75 | 7 |
| Wiki · Từ khóa mới, có hoặc không có lịch sử | 23/40 | 20/40 | 1 | 20 | 17 |
| Wiki · Từ khóa và E5, có hoặc không có lịch sử | 33/40 | 24/40 | 1 | 19 | 7 |

vi94 dùng 20 mẫu test đa nhãn giả lập, lấy 40 mẫu train làm lịch sử. Wiki dùng 40 trích đoạn công khai, mỗi bài có một nhãn tham chiếu, lấy 39 bài còn lại làm lịch sử. Số nhãn thừa có thể lớn hơn số bài. Lọc kết quả trùng một phần giảm nhiễu nhưng khi thiếu E5 có thể bỏ sót nhiều nhãn hơn. Lịch sử không cải thiện kết quả Wiki. Các mẫu đã được xem khi điều chỉnh xếp hạng nên đây là số đo phát triển. Cần thử độc lập với tài liệu nghiệp vụ được phép trước khi kết luận về độ chính xác thực tế.

Kiểm thử hồi quy nằm trong backend/tests/test_discovery.py, backend/tests/test_predictions.py và frontend/tests/adaptive.spec.js. Chưa thay đổi gói marketplace, schema dữ liệu hoặc triển khai production.
