# Gán nhãn và kiểm duyệt tài liệu

Bản 0006 mở rộng backend của bước 1. Mỗi cặp tài liệu và bộ nhãn có tiến độ riêng. Một tài liệu có thể đã duyệt thể loại phim nhưng chưa được xem xét trong bộ ngôn ngữ. Từ 0012, chỉ chọn kết quả đã được chủ kho đồng ý chia sẻ và được duyệt (`approved`) thuộc đúng bộ, trên tài liệu `extracted`, khi xây dựng tập huấn luyện ở bước 3.

Xem [quyền riêng tư](privacy.md) trước khi gửi. Chỉ gửi `share_for_training=true` khi chủ kho đồng ý chia sẻ văn bản và nhãn để duyệt, xuất và huấn luyện. Dùng PUT để lưu riêng.

## 1. Nâng cấp từ 0005

Dừng backend và tiến trình ghi của bản cũ, sao lưu PostgreSQL và thư mục lưu tài liệu. Giữ nguyên `.env`, thư mục `backend/storage`, tên dự án Compose và volume cơ sở dữ liệu. Nếu đang ở 0004, đọc [hướng dẫn bước 1](documents.md) và chạy truy vấn kiểm tra trước khi nâng cấp. Thử trên bản sao trước khi dùng dữ liệu thật.

Từ thư mục gốc chứa docker-compose.yml, sau khi sao lưu, chạy các lệnh sau.

```bash
docker compose up -d db
docker compose build backend
docker compose run --rm backend alembic current
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic check
docker compose run --rm backend alembic current
docker compose up -d backend
```

Kết quả cần thấy là `0018 (head)`. Nếu cài mới, dùng `.env.example` theo README, cấu hình thông tin kết nối và khóa bí mật trước khi khởi động. Khi chạy Python trực tiếp, dùng Python 3.12 từ thư mục backend, cấu hình `DATABASE_URL` và `SECRET_KEY`, cài `requirements.txt`, chạy `alembic upgrade head`, `alembic check` và `uvicorn app.main:app`.

**Chuyển đổi dữ liệu.** Migration thêm cột `source` cho từng liên kết nhãn, tạo bảng `document_annotations` với khóa ghép tài liệu và bộ nhãn, cùng bảng `annotation_events` lưu lịch sử theo số phiên bản. Nhãn cũ giữ nguyên ID, người gán và thời điểm. Mỗi bộ đã có nhãn bắt đầu ở `in_progress`, phiên bản 1, với một sự kiện `migrated`. Không tự phê duyệt. Lịch sử trước lúc nâng cấp không thể tái tạo ngoài ảnh chụp này. Không tạo sẵn mọi tổ hợp tài liệu và bộ nhãn.

**Hoàn tác.** Lệnh `alembic downgrade 0005` giữ nhãn hiện hành nhưng xóa trạng thái, lịch sử và cột nguồn. Nếu cần giữ quyết định duyệt, hãy sao lưu trước và khôi phục từ bản sao tương ứng. Tránh vận hành đồng thời hai phiên bản backend.

## 2. Quy tắc nghiệp vụ

| Trạng thái | Diễn giải | Hành động tiếp theo |
|---|---|---|
| pending | Chưa có bản ghi trong bộ này, phiên bản 0 | Bắt đầu, lưu nhãn hoặc gửi xác nhận không có nhãn phù hợp |
| in_progress | Đang làm hoặc có nhãn đã nhập chưa được xác nhận | Sửa nhãn, gửi duyệt |
| completed | Bản đã gửi, đang chờ quyết định | Chủ kho tiếp tục sửa riêng, Admin duyệt hoặc trả lại bản gửi |
| rejected | Đã trả lại kèm lý do | Bắt đầu lại, sửa hoặc gửi lại sau khi kiểm tra |
| approved | Bản gửi đã duyệt | Sửa nhãn cá nhân hoặc rút quyền huấn luyện |

- Chủ sở hữu có thể xem, gán và gửi duyệt tài liệu của mình. Admin chỉ được xem bản gửi huấn luyện đã chia sẻ qua `/api/reviews`. Admin không được phê duyệt hoặc trả lại bản mình gửi, bản do mình cập nhật nhãn gần nhất hoặc bản vẫn có nhãn do mình gán.
- Các thao tác chuyển trạng thái yêu cầu tài liệu đã trích xuất xong. Danh sách và thống kê chỉ tính những tài liệu này. API gán nhãn cũ vẫn hỗ trợ lưu nháp trước khi trích xuất xong.
- Mỗi lần thay đổi tạo một phiên bản và lưu hành động, người thực hiện, thời điểm, ghi chú và ảnh chụp nhãn. Việc gửi lại cùng danh sách nhãn không tạo phiên bản thừa. Thùng rác giữ lịch sử cho đến khi xóa hẳn khỏi kho trực tuyến.
- Từ 0013, chỉnh sửa cá nhân không làm thay đổi bản gửi. Trong phản hồi chi tiết, `labels` và `revision` thuộc bản cá nhân. `contribution` chứa nhãn, trạng thái và revision của bản gửi đang có hiệu lực. Danh sách tiến độ và số đếm ưu tiên trạng thái đóng góp khi có bản gửi còn hiệu lực.
- `source` cho biết nguồn từng nhãn. Giá trị `manual` áp dụng cho nhãn do người dùng gán, `imported` cho nhãn CMU, `legacy` cho dữ liệu cũ không rõ nguồn. Khi nâng cấp, nhãn có người gán được coi là thủ công. Nhãn thiếu người gán trên tài liệu có metadata nguồn CMU được suy đoán là nhập từ CMU. Quyết định duyệt độc lập với nguồn. Phim nhập không có nhãn vẫn chờ xử lý.
- Trạng thái `completed` chỉ có nghĩa là đã gửi duyệt. Với bộ rỗng, phải gửi `confirm_empty=true`. Nếu có nhãn, cờ này phải là false hoặc được bỏ qua. Không suy ra mẫu âm từ một danh sách nhãn rỗng.

## 3. Thử nhanh bằng Swagger

Mở http://localhost:8000/docs và tạo hai tài khoản riêng qua `POST /api/auth/register`. Tài khoản thứ nhất tải tệp TXT và gửi duyệt. Cấp quyền admin cho tài khoản thứ hai bằng lệnh dưới đây, thay email bằng tài khoản đã đăng ký. Nếu đã có admin độc lập thì có thể dùng admin để duyệt.

```bash
docker compose exec backend python -m app.scripts.make_admin review@example.com
```

Dùng **Authorize** để chuyển tài khoản khi thử các thao tác. Ví dụ sau giả định tài liệu 15 đã trích xuất xong, bộ nhãn 2 có nhãn 7 và tài liệu chưa có nhãn trong bộ đó. Thay các ID bằng giá trị thực. Đường dẫn gốc trong bảng là `/api/documents/15/annotations/2`.

| Bước | Yêu cầu | JSON gửi kèm |
|---|---|---|
| 1. Chủ tài liệu xem phiên bản | GET đường dẫn gốc | Không cần body. Ví dụ nhận revision 0 |
| 2. Bắt đầu, có thể bỏ qua | POST thêm /start | `{"expected_revision":0}` |
| 3. Lưu nhãn | PUT /api/documents/15/labels?label_set_id=2 | `{"label_ids":[7],"expected_revision":1}` |
| 4. Xem lại nhãn và revision mới | GET đường dẫn gốc | Ví dụ nhận revision 2 |
| 5. Gửi duyệt | POST thêm /submit | `{"expected_revision":2,"share_for_training":true}` |
| 6. Admin xem lại nội dung và nhãn | GET /api/reviews/15?label_set_id=2 | Kiểm tra revision 3 |
| 7. Admin duyệt | POST thêm /review | `{"expected_revision":3,"decision":"approve","note":"Đã đối chiếu nội dung"}` |
| 8. Chủ kho xem lịch sử | GET thêm /history | Phiên bản mới nhất đứng trước |

Nếu cần trả lại ở bước 7, gửi `{"expected_revision":3,"decision":"reject","note":"Kiểm tra thêm nhãn thể loại"}`. Admin dùng revision của bản gửi. Chủ kho dùng revision cá nhân mới nhất để sửa hoặc rút quyền. Ví dụ sau khi duyệt và chưa có thay đổi khác, POST thêm `/withdraw` với `{"expected_revision":4}`. Xem [phạm vi rút quyền](privacy.md).

**Trường hợp không có nhãn phù hợp.** Với bản pending mới, gửi thẳng POST thêm `/submit` với `{"expected_revision":0,"confirm_empty":true,"share_for_training":true}`. Người khác vẫn phải duyệt. Thống kê tính bản này trong `approved` và cả tập con `approved_empty` sau khi được duyệt.

## 4. Hàng chờ và tiến độ

| Yêu cầu | Kết quả |
|---|---|
| GET /api/annotations?label_set_id=2 | Danh sách tài liệu đã trích xuất và trạng thái trong bộ 2 |
| GET /api/annotations?label_set_id=2&status=completed | Các bản chính người xem gửi |
| GET /api/reviews?label_set_id=2 | Bản gửi huấn luyện đang chờ Admin độc lập duyệt |
| GET /api/annotations?label_set_id=2&status=rejected | Tài liệu bị trả lại |
| GET /api/annotations/stats?label_set_id=2 | Tổng và số lượng của từng trạng thái trong phạm vi truy cập |
| GET /api/documents/15/annotations/2/history?limit=10&offset=0 | Chi tiết thay đổi và ảnh chụp từng phiên bản |

Danh sách và lịch sử hỗ trợ `limit` từ 1 đến 100, mặc định 20 và `offset` từ 0. Tổng tiến độ bằng pending + in_progress + completed + approved + rejected. Không cộng approved_empty lần nữa. API `/api/labels/stats` cũ đếm nhãn hiện hành, không thể dùng để xác định số bản đã duyệt.

## 5. Tránh ghi đè kết quả của người khác

Các lệnh POST chuyển trạng thái bắt buộc gửi `expected_revision` lấy từ lần đọc gần nhất. Khi sửa nhãn bằng PUT, nên truyền cả `label_set_id` và `expected_revision`. Nếu bỏ ID bộ, API cũ thay thế toàn bộ nhãn của tài liệu và không nhận expected_revision. Kiểm tra kỹ phạm vi khi dùng danh sách rỗng.

| HTTP | Cách xử lý |
|---|---|
| 403 | Kiểm tra vai trò hoặc chọn người duyệt độc lập |
| 404 | Kiểm tra tài liệu, bộ nhãn và quyền xem |
| 409 | Đọc lại revision mới nhất, kiểm tra bản đã chia sẻ và tình trạng trích xuất |
| 422 | Kiểm tra dữ liệu gửi lên, lý do trả lại, xác nhận rỗng hoặc nhãn sai bộ |

Mã liên quan nằm trong `backend/app/api/routes/annotations.py`, `backend/app/services/annotations.py`, `backend/app/models/annotation.py` và `backend/alembic/versions/0006_annotation_workflow.py`. Mọi thay đổi nhãn nên đi qua API hoặc dịch vụ được tích hợp lịch sử. Ghi trực tiếp SQL vào document_labels không cập nhật quy trình.

## 6. Kiểm thử

Từ thư mục backend, cài `requirements-dev.txt` trong môi trường Python 3.12. Lệnh mặc định chạy SQLite. Với PostgreSQL, dùng một database thử nghiệm riêng có quyền tạo và dọn schema. Thay chuỗi kết nối minh họa bằng thông tin môi trường thử nghiệm.

```bash
python -m pytest -q
ruff check .
ruff format --check .
export TEST_POSTGRES_URL='postgresql+psycopg://user:password@localhost/doc_classifier_test'
python -m pytest -q
python -m pytest -q tests/verify_postgres.py
```

### Kết quả trên bản đóng gói

- 120/120 ca đạt trên SQLite và 120/120 trên PostgreSQL 16.2, gồm 110 ca của bước 1 và 10 ca mới.
- Ca PostgreSQL riêng đạt khi kiểm tra migration, hoàn tác, chuyển đổi dữ liệu cũ và tranh chấp giữa hai quyết định duyệt. Hai người cùng phản hồi một revision chỉ tạo một quyết định mới. Yêu cầu còn lại nhận HTTP 409.
- Đã chạy thử qua FastAPI TestClient trên PostgreSQL nâng cấp bằng Alembic, từ đăng ký hai tài khoản đến duyệt một tệp TXT tiếng Việt và kiểm tra thống kê. OpenAPI có tổng cộng 28 thao tác.
- Ruff kiểm tra và xác nhận định dạng 61 tệp Python. Chưa chạy toàn bộ Docker Compose, kiểm thử tải hay nhập corpus CMU đầy đủ. Chưa triển khai giao diện, phân công tự động, tạo tập huấn luyện hay huấn luyện mô hình.
