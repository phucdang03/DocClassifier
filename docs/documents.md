# Quản lý tài liệu và trích xuất nội dung

Bản này nâng cấp dự án từ 0004 lên 0005. Thay đổi tập trung vào lưu tài liệu, xử lý tác vụ bị gián đoạn, phân quyền và tính nhất quán giữa các bộ nhãn. Phần cuối có lệnh kiểm thử và kết quả trên dữ liệu mẫu.

## Cách nâng cấp từ 0004

1. Giữ nguyên bản gốc. Dừng các tiến trình backend cũ và chờ xử lý xong các tác vụ đang chạy. Sao lưu PostgreSQL cùng thư mục lưu tệp, mặc định là `backend/storage`. Giữ lại `.env` và dữ liệu của bạn khi chuyển mã nguồn. Tệp ZIP chỉ chứa mã, cấu hình mẫu và tài liệu.
2. Với database ở 0004, chạy truy vấn chỉ đọc trong [kiem-tra-0004.sql](kiem-tra-0004.sql). Nếu có kết quả, đối chiếu từng liên kết và xác định đúng bộ nhãn trước khi chuyển phiên bản. Không tự động đổi nhãn dựa vào tên vì hai bộ có thể trùng tên.
3. Từ thư mục gốc dự án, dùng các lệnh bên dưới nếu đang dùng Docker Compose. Giữ đúng tên project Compose và volume PostgreSQL hiện có. Chạy thử trên bản sao dữ liệu trước, đặc biệt khi các bảng lưu phiên bản có nhiều hàng vì thao tác bổ sung ràng buộc có thể giữ khóa bảng.
4. Xác nhận `alembic current` ở 0005 và `alembic check` không báo chênh lệch. Mở Swagger tại http://localhost:8000/docs để kiểm tra một tệp mẫu và quyền truy cập.

```bash
docker compose up -d db
docker compose build backend
docker compose run --rm backend alembic current
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend alembic current
docker compose up -d backend
```

Nếu chạy Python trực tiếp, từ `backend` tạo môi trường Python 3.12, cài `requirements.txt`, cấu hình `DATABASE_URL`, `SECRET_KEY` rồi chạy `alembic upgrade head`, `alembic check` và `uvicorn app.main:app`. Host `db` trong cấu hình mẫu dành cho mạng Compose.

**Khi nâng cấp gặp lỗi.** PostgreSQL hoàn tác giao dịch 0005 nếu có liên kết sai bộ. Xem tên ràng buộc trong báo lỗi và kiểm tra dữ liệu gốc. Nếu cần quay lại từ 0005, dừng backend, sao lưu rồi dùng mã mới chạy `alembic downgrade 0004` trước khi phục hồi mã cũ. Thao tác này bỏ thông tin lượt chạy và ràng buộc mới. Bản 0004 vẫn chặn hạ tiếp về 0003.

## Chín thay đổi và lý do

### 1. Cập nhật ca kiểm thử nhãn

`backend/tests/test_document_labels.py` kiểm tra cả `label_set_id` trong phản hồi danh sách và chi tiết tài liệu. Giữ trường này trong API để phân biệt hai nhãn có cùng tên.

### 2. Giữ tệp sau khi giao dịch thành công

`backend/app/services/documents.py` chuyển `db.refresh(document)` ra khỏi phạm vi dọn tệp khi giao dịch lỗi. Một lần đọc lại thất bại sau commit không còn xóa tệp đã có bản ghi. Nếu lỗi xảy ra trước khi lưu được bản ghi, ứng dụng vẫn dọn tệp tạm. Khi việc đọc lại lỗi sau commit, client có thể vẫn gặp lỗi và tài liệu còn ở trạng thái `uploaded`. Kiểm tra danh sách tài liệu rồi gọi trích xuất lại. Cơ chế này không phục hồi tệp bị mất từ trước.

### 3. Phục hồi tác vụ bị gián đoạn

Mỗi lượt trích xuất có thời điểm bắt đầu và mã riêng. Một lệnh cập nhật có điều kiện chỉ cho phép một tiến trình nhận việc. Khi ghi, mã lượt chạy phải còn khớp. Trạng thái và nội dung được lưu trong cùng giao dịch để tiến trình cũ không thể ghi đè kết quả mới.

Khi khởi động và mỗi 60 giây, ứng dụng tìm bản ghi `uploaded` đã quá hạn nhận việc, bản ghi `extracting` quá hạn hoặc bản ghi cũ thiếu thời gian bắt đầu và chuyển sang `failed`. Chủ tài liệu hoặc admin thử lại bằng `POST /api/documents/{id}/reextract`. Có thể yêu cầu ngay khi hết hạn, không phải chờ lần quét kế tiếp. Đang chạy hợp lệ hoặc đã hoàn tất trả 409. Sau khi nhận việc, phản hồi cho biết trạng thái `extracting`.

`EXTRACTION_TIMEOUT_SECONDS` mặc định 1800. Với `uploaded`, thời hạn tính từ khi tạo bản ghi. Với `extracting`, thời hạn tính lại từ khi nhận việc. Sau khi trạng thái chuyển sang `failed`, chủ tài liệu hoặc admin có thể bấm Trích xuất lại trên dashboard. Chọn mức lớn hơn thời gian xử lý bình thường của tệp dài. Quá hạn làm mất quyền ghi của lượt cũ, không cưỡng bức dừng tiến trình hoặc tự chạy lại. Ứng dụng vẫn dùng BackgroundTasks.

### 4. Tách quyền duyệt khỏi quyền quản lý tài liệu

User và Admin chỉ thao tác với tài liệu của mình. Không được đổi tên hay xóa nhãn đang gắn với tài liệu khác chủ. Chỉ admin được dùng force=true khi xóa nhãn. Không thể xóa nhãn đang được tập dữ liệu hoặc mô hình tham chiếu.

### 5. Thống kê theo bộ

`GET /api/labels/stats?label_set_id=2` chỉ trả các nhãn của bộ 2. Mỗi dòng có ID bộ. Mẫu số là các tài liệu đã trích xuất của chính tài khoản đang đăng nhập. Một tài liệu chỉ có nhãn bộ 1 vẫn được tính là chưa gán trong bộ 2. Nếu bỏ tham số, hệ thống thống kê chung như trước. Bộ không tồn tại trả 404.

### 6. Chọn bộ đích khi nhập CMU

Tạo bộ đích trước rồi thay ID và email trong ví dụ. Chạy từ thư mục `backend`.

```bash
python -m app.scripts.import_cmu_movies --source data/MovieSummaries.tar.gz --label-set-id 2 --dry-run
python -m app.scripts.import_cmu_movies --source data/MovieSummaries.tar.gz --label-set-id 2 --owner you@example.com
```

Mặc định vẫn là bộ 1. Chế độ xem trước không truy cập database. Khi ghi thật, bộ không tồn tại hoặc nhãn đích đang tắt sẽ dừng nhập, tránh gán nhãn mà API đã vô hiệu hóa. Tài liệu cùng nội dung của cùng người dùng vẫn bị bỏ qua dù chọn bộ khác. Để thêm nhãn cho tài liệu đã có, dùng API gán nhãn theo bộ. Script không di chuyển dữ liệu cũ.

### 7. Tăng kiểm thử nhiều bộ nhãn

Các ca mới xác minh hai bộ có nhãn trùng tên, cập nhật sai bộ trả 422, gửi danh sách rỗng chỉ xóa trong bộ chỉ định, thống kê bộ trống và nhập lại không sinh bản ghi trùng. Để tương thích với máy khách cũ, `PUT /api/documents/{id}/labels` khi thiếu `label_set_id` vẫn thay thế nhãn trên toàn tài liệu. Nên luôn truyền tham số khi chỉ chỉnh một bộ.

### 8. Ngăn liên kết sai giữa dữ liệu và mô hình

Migration `backend/alembic/versions/0005_document_recovery_and_scopes.py` điền bộ nhãn từ bản ghi cha vào bốn bảng con, rồi kiểm tra bằng khóa ngoại ghép. Mỗi nhãn mẫu phải thuộc bộ của tập dữ liệu. Mỗi mô hình phải thuộc bộ của phiên bản dữ liệu nguồn. Nhãn đầu ra phải thuộc bộ của mô hình. Quy tắc này áp dụng cả khi ghi SQL trực tiếp.

ORM có thể suy ra bộ từ bản ghi cha khi tạo hàng mới. Khi ghi SQL trực tiếp, cần cung cấp `label_set_id` cho `dataset_versions`, `dataset_items`, `dataset_item_labels` và `model_version_labels`. Nên truyền rõ ID khi ghi hàng loạt để tránh truy vấn phụ. Việc khóa nội dung phiên bản frozen và quy trình duyệt sẽ thuộc các bước tiếp theo.

### 9. Chuẩn hóa mã và khóa thư viện

Ruff kiểm tra mã và định dạng theo `backend/pyproject.toml`. Tệp .in lưu phụ thuộc trực tiếp. Hai tệp .txt khóa cả phiên bản phụ thuộc gián tiếp. Phiên bản Starlette đã chọn hỗ trợ httpx2 để kiểm thử. Docker vẫn cài `requirements.txt`. Chỉ cần tạo lại tệp khóa khi chủ động nâng thư viện.

```bash
uv pip compile requirements.in --python-version 3.12 --universal -o requirements.txt
uv pip compile requirements-dev.in --python-version 3.12 --universal -o requirements-dev.txt
```

## Kiểm thử từ thư mục backend

```bash
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
python -m pytest -q
```

Mặc định dùng SQLite trong bộ nhớ. Để kiểm tra PostgreSQL, dùng database thử nghiệm riêng với quyền tạo schema. Thay chuỗi kết nối bên dưới bằng cấu hình thử nghiệm của bạn. Mỗi ca tạo một schema ngẫu nhiên và dọn schema này sau khi chạy.

```bash
export TEST_POSTGRES_URL='postgresql+psycopg://user:password@localhost/doc_classifier_test'
python -m pytest -q
python -m pytest -q tests/verify_postgres.py
```

Bộ test chung tạo bảng từ ORM. Ca kiểm thử riêng chạy Alembic trên PostgreSQL, kiểm tra liên kết sai có làm giao dịch hoàn tác, nâng và hạ phiên bản, đối chiếu ORM và mô phỏng hai tiến trình cùng nhận việc.

## Kết quả đã xác minh cho bản đóng gói

| Phép kiểm tra | Kết quả |
|---|---|
| SQLite, Python 3.12.14 | 110/110 ca đạt trong 93,71 giây |
| PostgreSQL 16.2, cùng bộ kiểm thử | 110/110 ca đạt trong 102,85 giây |
| Kiểm tra riêng nâng cấp và hai lượt nhận việc đồng thời | 1/1 ca đạt trong 11,46 giây |
| Ruff và kiểm tra tính tương thích thư viện | Đạt |
| Kiểm tra cú pháp Docker Compose với cấu hình mẫu | Đạt |

Bộ chung gồm 97 ca ban đầu sau khi cập nhật kỳ vọng của một ca và 13 ca bổ sung. Kiểm thử CMU dùng dữ liệu mô phỏng. Chưa thử với toàn bộ corpus, dữ liệu sản xuất hoặc tải lớn. Chưa khởi chạy cụm Docker Compose. PostgreSQL được chạy độc lập trong môi trường kiểm thử.
