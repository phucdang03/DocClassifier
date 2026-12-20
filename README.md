# DocClassifier

Ứng dụng phân loại tài liệu đa nhãn. Người dùng tải tài liệu, gán nhãn và phản hồi dự đoán. Admin kiểm duyệt, tạo tập dữ liệu, huấn luyện và triển khai mô hình.

## Chuẩn bị v1.0.0

Phiên bản ứng viên sử dụng Alembic 0011, Python 3.12, Node.js 22 và PostgreSQL 16. Xem [quy trình CI/CD và phát hành](docs/release.md), [lịch sử thay đổi](CHANGELOG.md) và [các lần chạy GitHub Actions](https://github.com/phucdang03/DocClassifier/actions).

## Cấu trúc dự án

| Thư mục | Nội dung |
|---|---|
| [backend/](backend/) | FastAPI, xử lý tài liệu, mô hình ML, Alembic và kiểm thử Python |
| [frontend/](frontend/) | Dashboard React, Vite và kiểm thử Playwright |
| [docs/](docs/) | Hướng dẫn vận hành, ảnh giao diện và báo cáo đánh giá |

Cấu hình dùng chung nằm ở thư mục gốc. Tệp docker-compose.yml chạy ứng dụng, compose.integration.yml chạy kiểm thử trong môi trường riêng. Dữ liệu đầu vào nằm trong backend/data, tài liệu và mô hình trong backend/storage.

## Tài liệu

- [Bảo mật và quản lý tài khoản](docs/account-security.md)

- [Docker và môi trường phát triển](docs/docker.md) · [Cấu hình production](docs/production.md)

- [Dashboard](docs/dashboard.md) · [Tài liệu](docs/documents.md) · [Gán nhãn và kiểm duyệt](docs/annotations.md)
- [Tập dữ liệu](docs/datasets.md) · [Huấn luyện](docs/training.md) · [Triển khai](docs/deployment.md)
- [Phân loại](docs/classification.md) · [Phản hồi](docs/feedback.md) · [Kiểm thử và hiệu năng](docs/testing.md)

## Dùng lại database sau khi đổi tên

Tên Compose mặc định là docclassify. Nếu đã chạy phiên bản cũ bằng Docker, dùng cùng tên dự án Compose trước đây để giữ liên kết với volume PostgreSQL. Ví dụ, thêm COMPOSE_PROJECT_NAME=doc-classifier vào .env nếu đó là tên dự án cũ. Kiểm tra bằng docker compose ls -a trước khi khởi động. Giữ nguyên thông tin kết nối và backend/storage.

## Nâng cấp lên schema 0011

Hệ thống chỉ có `user` và `admin`. Migration 0010 chuyển tài khoản `reviewer` cũ về `user`, giữ ID, mật khẩu, tài liệu và lịch sử duyệt. Không tự cấp quyền admin. Hạ về 0009 chỉ gỡ ràng buộc, không khôi phục vai trò cũ.

Dừng backend cũ, sao lưu PostgreSQL và storage. Giữ nguyên .env, tên dự án Compose và volume. Dùng bản mã nguồn mới thay cho bản cũ để loại bỏ script cấp quyền đã ngừng sử dụng. Nếu dữ liệu có vai trò tùy chỉnh khác, hãy kiểm tra trước khi nâng cấp vì database chỉ chấp nhận hai vai trò trên.

```bash
docker compose up -d db
docker compose build backend frontend
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend alembic current
docker compose up -d backend frontend
```

Kết quả mong đợi là 0011 (head). Tải lại trang để cập nhật menu.

## Chạy dự án

```bash
python scripts/init_env.py
docker compose up -d --build db backend frontend
```

- API + Swagger: http://localhost:8000/docs
- Migration tự chạy khi backend khởi động (`alembic upgrade head`).
- Dashboard tại http://localhost:5173. Xem [hướng dẫn sử dụng](docs/dashboard.md).

## Tạo tài khoản admin

Đăng ký một tài khoản qua `/docs` (`POST /api/auth/register`), rồi:

```bash
docker compose exec backend python -m app.scripts.make_admin email@example.com
```

Đăng nhập lại (hoặc dùng token cũ, role được đọc từ DB mỗi request) để quản lý label.

## Phân quyền

| Hành động | user | admin |
|---|---|---|
| Xem danh sách nhãn, phân loại thử văn bản | Có | Có |
| Xem, gán nhãn, gửi duyệt, dự đoán và phản hồi | Tài liệu của mình | Mọi tài liệu |
| Xóa hoặc trích xuất lại tài liệu | Tài liệu của mình | Mọi tài liệu |
| Quản lý nhãn, bộ nhãn và xem thống kê nhãn | Không | Có |
| Duyệt, trả lại hoặc mở lại | Không | Có |
| Quản lý tập dữ liệu, huấn luyện và triển khai | Không | Có |

Admin không thể duyệt hoặc trả lại bản do chính mình gửi hoặc gán nhãn. Nếu chỉ có một admin, hãy để user gán nhãn và gửi duyệt.

## Upload và trích xuất text

| Endpoint | Mô tả |
|---|---|
| `POST /api/documents` | Upload `.pdf` / `.docx` / `.txt` (multipart, field `file`). Trả về ngay với `status: "uploaded"` |
| `GET /api/documents/{id}` | Xem trạng thái: `uploaded` → `extracting` → `extracted` / `failed` |
| `GET /api/documents/{id}/content` | Text đã trích xuất, tiêu đề, metadata (409 nếu chưa xong) |
| `GET /api/documents?status=&limit=&offset=` | Danh sách có phân trang |
| `POST /api/documents/{id}/reextract` | Thử lại tài liệu `failed`, `uploaded` hoặc `extracting` quá hạn |
| `DELETE /api/documents/{id}` | Xóa tài liệu và file |

```bash
curl -X POST http://localhost:8000/api/documents \
  -H "Authorization: Bearer $TOKEN" -F "file=@sach.pdf"
```

- Tác vụ quá hạn chuyển sang `failed` khi khởi động và khi quét mỗi phút. Đặt `EXTRACTION_TIMEOUT_SECONDS` theo thời gian xử lý thực tế, mặc định 1800. Chủ tài liệu hoặc admin yêu cầu thử lại qua API.
- Trích xuất chạy nền (FastAPI `BackgroundTasks`), client gọi `GET /documents/{id}` để theo dõi.
- Người dùng chỉ thấy tài liệu của mình; `admin` thấy tất cả.
- Giới hạn cấu hình qua `.env`: `MAX_UPLOAD_BYTES` (mặc định 10 MB), `MAX_PDF_PAGES` (300), `MAX_TEXT_CHARS` (2 triệu).
- PDF scan/ảnh chưa có text sẽ báo `failed` với gợi ý cần OCR (OCR để giai đoạn sau).
- Production: đặt thêm giới hạn dung lượng ở reverse proxy (vd nginx `client_max_body_size`), vì server phải nhận hết body trước khi kiểm tra.
- File lưu ở `backend/storage/uploads/` dưới tên ngẫu nhiên; tên gốc chỉ lưu trong DB để hiển thị.

## Gán nhãn và kiểm duyệt

Bảng `document_labels` chứa nhãn hiện hành. Chỉ dùng bản `approved` của đúng bộ nhãn và tài liệu đã trích xuất cho bước tạo dataset. Nhãn nhập từ CMU và nhãn có trước bản 0006 cần được xác nhận. Xem [hướng dẫn API và ví dụ](docs/annotations.md).

| Endpoint | Mô tả |
|---|---|
| `PUT /api/documents/{id}/labels` | Đặt **toàn bộ** nhãn của tài liệu: `{"label_ids": [1, 3]}`. Gửi `[]` để xóa hết |
| `GET /api/documents/{id}/labels` | Nhãn hiện tại kèm người gán và thời điểm gán |
| `GET /api/documents?labeled=false` | Không có nhãn nào, kể cả kết quả rỗng đã duyệt |
| `GET /api/documents?label_id=1` | Tài liệu có label này |
| `GET /api/labels/stats?label_set_id=2` | Đếm theo bộ 2, bao gồm số tài liệu chưa gán trong bộ này |
| `PUT /api/documents/{id}/labels?label_set_id=2` | Thay thế riêng bộ 2, không ảnh hưởng bộ khác |
| `GET /api/labels/stats` | Đếm tài liệu theo nhãn, gồm cả bản chưa duyệt (chỉ admin) |
| `GET /api/annotations?label_set_id=1&status=completed` | Tài liệu đang chờ duyệt trong bộ 1 |
| `GET /api/annotations/stats?label_set_id=1` | Thống kê trạng thái theo bộ và quyền truy cập |

Quy tắc:
- Khi trạng thái là `completed` hoặc `approved`, cần mở lại trước khi thay đổi nhãn.
- `PUT` là thay thế toàn bộ, idempotent và nguyên tử: một label sai thì không có thay đổi nào được ghi.
- Nhãn giữ nguyên qua lần `PUT` mới thì giữ người gán và thời điểm gán ban đầu.
- Label đã tắt (`is_active=false`) không gán mới được, nhưng nhãn đã gán từ trước vẫn được giữ.
- Xóa label đang được dùng trả 409; muốn xóa kèm toàn bộ nhãn đã gán phải thêm `?force=true`.
  Nên tắt label thay vì xóa để không mất dữ liệu huấn luyện.
- Chỉ tài liệu `extracted` mới được tính trong thống kê (vì chỉ chúng có text để huấn luyện).

## Dataset mẫu: CMU Movie Summary Corpus

42.306 tóm tắt cốt truyện phim (Wikipedia) kèm thể loại (Freebase), mỗi phim có nhiều thể loại, đúng
bài toán multi-label. Giấy phép **CC BY-SA 3.0**; nếu công khai dự án hãy ghi nguồn và trích dẫn
Bamman, O'Connor, Smith, "Learning Latent Personas of Film Characters", ACL 2013.
Trang dataset: https://www.cs.cmu.edu/~ark/personas

```bash
mkdir -p backend/data && cd backend/data
curl -O https://www.cs.cmu.edu/~ark/personas/data/MovieSummaries.tar.gz   # ~46 MB
cd ../..

# 1) Xem thể loại thật sự có trong dữ liệu (nên làm trước, tên Freebase có thể khác dự đoán)
docker compose exec backend python -m app.scripts.import_cmu_movies \
    --source data/MovieSummaries.tar.gz --list-genres

# 2) Xem trước kết quả, chưa ghi gì
docker compose exec backend python -m app.scripts.import_cmu_movies \
    --source data/MovieSummaries.tar.gz --dry-run --limit 5000

# 3) Nạp thật (--owner là email một tài khoản đã đăng ký)
docker compose exec backend python -m app.scripts.import_cmu_movies \
    --source data/MovieSummaries.tar.gz --owner you@example.com --limit 5000
```

Tùy chọn hay dùng:
- `--label-set-id 2` chọn bộ nhãn đã tồn tại, mặc định 1. Nhãn bị tắt sẽ dừng lượt nhập. Tài liệu trùng nội dung của cùng chủ sở hữu vẫn bị bỏ qua kể cả khi đổi bộ đích.
- `--genres "Drama,Comedy,Romance Film=Romance,Comedy film=Comedy"`: tự chọn thể loại; `Tên=Label` để đổi
  tên hoặc gộp nhiều thể loại thành một label. Không gõ thì dùng 12 thể loại nội dung phổ biến mặc định.
- `--limit N --seed 42`: lấy mẫu ngẫu nhiên N tài liệu, cùng seed thì ra cùng tập.
- `--min-count 30`: bỏ thể loại có ít phim hơn ngưỡng. `--min-chars 200`: bỏ tóm tắt quá ngắn.
- `--include-unlabeled`: nạp cả phim không thuộc thể loại nào đã chọn (làm tập "chưa gán nhãn").

Lưu ý:
- Chạy lại an toàn: tài liệu trùng nội dung bị bỏ qua nên có thể nạp thêm bằng `--limit` lớn hơn.
- Nhãn nạp vào có `labeled_by = NULL` để phân biệt với nhãn do người xác nhận.
- Thể loại Freebase khá nhiễu và chồng lấn (Drama gắn cho khoảng một phần tư số phim). Đừng kỳ vọng F1
  cao; hãy xem F1 từng label và Macro-F1, không nhìn accuracy.
- Các thẻ như `Black-and-white`, `Short Film`, `World cinema` mô tả hình thức chứ không phải nội dung nên
  không nằm trong danh sách mặc định.

## Migration (Alembic)

```bash
# Sau khi sửa model trong app/models/:
docker compose exec backend alembic revision --autogenerate -m "mô tả thay đổi"
# MỞ file mới trong backend/alembic/versions/ để kiểm tra, rồi:
docker compose exec backend alembic upgrade head
docker compose exec backend alembic check     # báo nếu model còn lệch với DB
```

Model mới phải được import trong `app/models/__init__.py` thì Alembic mới thấy.

## Test

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Test mặc định dùng SQLite trong bộ nhớ. Xem [cách kiểm thử với PostgreSQL](docs/annotations.md).

## Cấu trúc

- `backend/app/api/routes/` — endpoint (auth, labels)
- `backend/app/models/` — SQLAlchemy models
- `backend/app/schemas/` — Pydantic (validation, response)
- `backend/app/ml/` — TF-IDF, huấn luyện và đánh giá mô hình đa nhãn
- `docs/schema.legacy.sql` — thiết kế cũ, không chạy; Alembic là nguồn schema chính thức.

Xem [ghi chú thay đổi cơ sở dữ liệu](docs/database-refactor.md) để đối chiếu migration 0004.

## Sprint 10.3

[Triển khai máy chủ, HTTPS, sao lưu và giám sát](docs/server.md)

## Sprint 10.4

[Mô hình DEMO tiếng Việt và cách thử phân loại](docs/demo-vi.md)

## Sprint 10.5

[Sao lưu, khôi phục, giám sát và đo tải cục bộ](docs/operations.md)
