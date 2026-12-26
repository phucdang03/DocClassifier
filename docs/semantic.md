# Tìm theo nghĩa trong thư viện • Sprint 21

## Sử dụng

Vào **Tài liệu → Tìm theo nghĩa**. Xem số tệp đã lập chỉ mục. Khi còn tệp đang xử lý, chọn **Cập nhật tiến độ**. Nhập câu hỏi ngắn như “Tôi muốn xem giấy tờ thuê chỗ ở”, chọn **Theo nghĩa** hoặc **Kết hợp từ khóa** và bấm **Tìm đoạn liên quan**. Mở tên tệp để đối chiếu trích đoạn. Số trang chỉ hiện khi xác định được.

Tìm kiếm từ khóa và các bộ lọc hiện hành vẫn ở bên dưới. Khung tìm theo nghĩa truy vấn riêng trên toàn bộ kho của tài khoản, tối đa 10 tệp, mỗi tệp lấy đoạn tốt nhất. Không có kết quả nghĩa là chưa có đoạn đạt ngưỡng trong số tệp sẵn sàng. Hãy kiểm tra tiến độ hoặc tìm bằng từ khóa.

## Bật thử trên Docker Compose phát triển

Mặc định không nạp mô hình. Không cần khóa API. Cần sao lưu và nâng cơ sở dữ liệu lên 0020 theo [README](../README.md#nâng-cấp-lên-schema-0020). Dùng PostgreSQL 16 có pgvector. Cấu hình này dành cho máy phát triển.

1. Tải [model.onnx](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/model.onnx) và [tokenizer.json](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/tokenizer.json) vào cùng thư mục ngoài Git. Đặt DC_E5_DIR trong .env ở gốc dự án bằng đường dẫn tuyệt đối tới thư mục trên máy chủ Docker. Đối chiếu [SHA-256](discovery.md) trước khi dùng. Mã cũng kiểm tra hai tệp khi khởi động.
2. Khởi động DB và tạo extension một lần bằng tài khoản quản trị DB. Lệnh sau dùng phiên đăng nhập trong container và cú pháp Bash hoặc PowerShell.
3. Dựng lại các dịch vụ với tệp Compose bổ sung. Thư mục mô hình được gắn chỉ đọc. Cần cho phép thời gian lập chỉ mục lần đầu.

```sh
docker compose up -d --wait db
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public"'
docker compose -f docker-compose.yml -f compose.semantic.yml up -d --build
```

Chạy ngoài Docker thì cài thêm backend/requirements-e5.txt sau các phụ thuộc chuẩn và đặt E5_DIR trỏ tới thư mục mô hình trong tiến trình API. Dùng một tiến trình để tránh nạp nhiều bản mô hình. Nếu thiếu extension, mô hình hoặc thư viện, chức năng này tắt và tìm từ khóa vẫn hoạt động. Tắt bằng cách khởi động lại với cấu hình chuẩn, bỏ E5_DIR. Tắt không xóa vector đã lưu. Không gửi truy vấn hay tài liệu tới nhà cung cấp ngoài.

## Thiết kế và kiểm soát quyền

- Mỗi tiến trình xử lý từng lô tối đa 8 đoạn. Mỗi đoạn tối đa 420 ký tự, ưu tiên trang, đoạn văn, dòng, câu rồi đến khoảng trắng. Lưu thứ tự từ 0 và khoảng ký tự Unicode [start, end). PDF mới có mốc trang khi trích xuất. Không đoán trang cho PDF cũ hay bản OCR đã sửa toàn văn.
- Khóa chính gồm tài liệu và thứ tự. Mỗi lô kiểm tra lại chủ, trạng thái, nội dung và tiến độ dưới khóa tài liệu trước khi ghi. Khi thay văn bản, xóa chỉ mục cũ trong cùng giao dịch. Mô hình mới thay thế chỉ mục cũ. Chỉ đưa tệp đủ đoạn và đúng phiên bản vào kết quả.
- GET /api/semantic trả trạng thái. POST /api/semantic nhận query dài 1–255 ký tự và mode là e5 hoặc hybrid. Cả hai truy vấn lọc theo chủ tệp, trạng thái đã trích xuất, thùng rác, cờ xóa, mã mô hình và phiên bản văn bản. Thùng rác ẩn tệp ngay. Khôi phục cho phép tìm lại bản còn khớp. Xóa vĩnh viễn xóa các đoạn theo khóa ngoại.
- Vector 384 chiều lưu dạng REAL[] để bản cài chỉ dùng từ khóa không phụ thuộc extension. PostgreSQL tính khoảng cách cosine chính xác bằng pgvector trên vector đã ép kiểu. SQLite dùng tích vô hướng cho kiểm thử. Không lưu thêm toàn văn trong bảng đoạn. Bản sao DB chứa vector vẫn cần bảo vệ như dữ liệu nguồn.
- Giới hạn thử nghiệm là 5.000 đoạn đã lập chỉ mục cho mỗi chủ khi tìm. Chưa có HNSW. Khi vượt giới hạn, dùng từ khóa. Kết hợp tính lại TF-IDF trên tập đoạn được phép ở mỗi truy vấn. Không dùng số đo dưới đây để cam kết độ trễ trên kho lớn.

## TC21.3 • So sánh có đối chứng

Tệp backend/tests/fixtures/search21.json gồm 8 mô tả cố định, 12 truy vấn phát triển và 24 truy vấn kiểm tra tách biệt. SHA-256 là cfe5a0243d0be1f2a7e53b64954cdd1d15a17ac68d97f16fb22422ae69a23634. Đặt ngưỡng từ 0 đến 1 bước 0,01 để tối đa trung bình tỷ lệ đúng trên mọi câu trong chủ đề và tỷ lệ từ chối đúng ngoài chủ đề. Khi hòa lấy ngưỡng cao hơn. Không điều chỉnh lại theo tập kiểm tra.

| Phương pháp | Ngưỡng | Đúng / trả lời | Bao phủ trên 16 câu | Từ chối đúng | p95 (ms) | RAM đỉnh (MiB) |
|---|---|---|---|---|---|---|
| TF-IDF | 0,38 | 5/5 | 31,25% | 8/8 | 1,71 | 104,0 |
| E5 | 0,85 | 9/9 | 56,25% | 8/8 | 18,44 | 1.278,4 |
| Kết hợp | 0,40 | 9/10 | 62,50% | 8/8 | 20,93 | 1.293,1 |

Đo top 1 của truy vấn sau khi nạp mô hình và tạo chỉ mục trong bộ nhớ. Không gồm truy vấn SQL, mạng hay giao diện. E5 dùng tiền tố query và passage. Kết hợp cộng 25% TF-IDF với 75% cosine được chuyển tuyến tính từ khoảng 0,70–1,00 về 0–1 và chặn ngoài khoảng. TF-IDF là đối chứng riêng, khác tìm chuỗi hiện có. Mẫu tự soạn còn nhỏ. Giữ tìm từ khóa mặc định, thử E5 theo nhu cầu và đánh giá lại với dữ liệu được phép.

Chạy trong backend trên Linux, từng tiến trình riêng với OMP_NUM_THREADS và OPENBLAS_NUM_THREADS bằng 1.

```sh
python -m app.scripts.benchmark_search tfidf
python -m app.scripts.benchmark_search e5 --model "$E5_DIR"
python -m app.scripts.benchmark_search hybrid --model "$E5_DIR"
```

TC21.1 và TC21.2 nằm trong tests/test_semantic.py. Trên PostgreSQL thử nghiệm, chạy tests/init_vector.sql một lần trước pytest. Compose tích hợp đã có bước này khi tạo DB tạm. Kiểm thử Chromium dùng mô hình thật trong frontend/tests/e5.spec.js cần E5_DIR và TEST_POSTGRES_URL trỏ đến PostgreSQL thử nghiệm riêng, với môi trường Python trên PATH đã cài phụ thuộc phát triển và E5.
