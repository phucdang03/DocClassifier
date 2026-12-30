# DocClassifier

[Phân loại đa nhãn theo ngữ cảnh](docs/sprint44.md) · Đánh giá câu loại trừ, mất xuống dòng và độ tin cậy.

[Tổng hợp nhiều nguồn bằng LLM](docs/sprint39.md) · Xem trích đoạn, dự trù chi phí và xác nhận từng lần. Mặc định xử lý cục bộ.

[Hội thoại tài liệu](docs/sprint38.md) · Hỏi tiếp trên nhiều tệp, đối chiếu trích dẫn, đề xuất nhãn và thư mục.

[Sắp xếp thông minh trên website](docs/sprint37.md) · Tìm tệp gần giống, lọc theo nhãn, chuyển thư mục và hoàn tác.

[Gợi ý kết hợp trên website](docs/sprint36.md) · Chọn và sửa nhãn trước khi lưu, tùy chọn dùng lịch sử cá nhân.

[Gợi ý chủ đề tiếng Việt bằng E5 cục bộ và bí danh](docs/sprint35.md) · Chế độ semantic là tùy chọn.

[Đánh giá tiếng Việt, thử Windows và kiểm tra ứng dụng agent](docs/sprint34.md) · Chọn phrase cho nhãn cụ thể hoặc overlap để tìm rộng hơn.

[Gói thử cho Agensi](docs/sprint33.md) · [Bản nháp giới thiệu tiếng Anh](docs/agensi-listing.md).

[Đóng gói và cài thử DocClassifier Skill](docs/sprint32.md) · Codex và Claude Code.

[Huấn luyện mô hình cục bộ và duyệt nhãn từng tệp](docs/sprint31.md) · Chạy thử bằng PowerShell với dữ liệu mẫu.

[Thử phân loại thư mục cục bộ và xem JSON](docs/sprint30.md) · Python 3.12, không cần khởi động máy chủ.

[Hồ sơ nghiệm thu Sprint 28](docs/sprint28.md) · [Tệp demo](docs/pilot/demo28.txt) · [Biên bản và sơ đồ](docs/sprint28.md#đối-chiếu-đóng-góp)

## Trình diễn trên dữ liệu mẫu

Dùng bản sao sạch, Python 3.12 trong môi trường ảo đã kích hoạt với lệnh python, Node.js 22 và npm. Chạy tại thư mục gốc với TEST_POSTGRES_URL, E5_DIR và UI_TEST_BUILD chưa đặt. Máy chủ thử dùng SQLite tạm trên loopback, dữ liệu tự dọn khi kết thúc.

~~~bash
python -m pip install -r backend/requirements-dev.txt
cd frontend
npm ci
npx --no-install playwright install chromium
npm run demo
~~~

Hai lượt kiểm tra độc lập qua trình duyệt sẽ tải demo28.txt, lưu nhãn Giáo dục, tìm “hoc bong mua thu” và mở lại. Kết quả mong đợi là 2 passed. Để xem trình duyệt, dùng `npm run demo -- --headed`. Xem hướng dẫn bên dưới để chạy ứng dụng tương tác.

## Chức năng chính

Sprint 27 · Trong bản nháp kế hoạch, chọn tất cả rồi bỏ từng tệp, xác nhận và thực hiện. Khi ghi lỗi, chọn Thử lại ngay tại tệp đó. Xem [quy trình](docs/plans.md).

[Sprint 26 · Vận hành và phục hồi trong CI](docs/ops26.md) dùng dữ liệu tổng hợp.

[Sprint 25 · Lab AWS riêng](docs/aws-lab.md) dùng dữ liệu tổng hợp. Phải duyệt chi phí trước khi tạo tài nguyên.

[Trợ lý](docs/agent.md) hỗ trợ xem trước và [thực hiện thay đổi có xác nhận](docs/plans.md).

[![DocClassifier CI](https://github.com/phucdang03/DocClassifier/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/phucdang03/DocClassifier/actions/workflows/ci.yml)
[Hướng dẫn sử dụng](docs/dashboard.md) · [Kế hoạch phát triển](docs/memory/ROADMAP.md) · [Lịch sử thay đổi](CHANGELOG.md)

DocClassifier là ứng dụng web phân loại nhiều nhãn cho một tài liệu. Người dùng tải lên PDF có lớp chữ, DOCX hoặc TXT, đọc nội dung trích xuất, gán nhãn và phản hồi đề xuất của mô hình. Mỗi người có thể tự quản lý bộ nhãn cá nhân. Admin quản lý danh mục chung, kiểm duyệt và huấn luyện mô hình theo từng bộ nhãn.

**Sprint 28 · Alembic 0020 · Chưa phát hành v1.0.0**

[Biên bản nghiệm thu và cách chạy lại](docs/acceptance.md) gồm HTTPS cục bộ, tải, phục hồi PostgreSQL và mẫu thử người dùng. Cần nghiệm thu trên máy đích và với người dùng thật trước khi phát hành.

**[Đọc PDF và khôi phục tài liệu](docs/lifecycle.md)** · Mở tài liệu để đọc PDF hoặc tải tệp gốc. Trong **Tài liệu → Thùng rác**, chọn khôi phục hoặc kiểm tra các tham chiếu trước khi xóa hẳn.

**Thử [Thư viện](docs/library.md)** · Trong Tài liệu, tìm “hop dong” để xem đoạn trích có dấu, lọc nhiều nhãn rồi dùng nút bút chì để đổi tên, xếp thư mục và đánh dấu yêu thích.

**[Hỏi đáp có nguồn](docs/answers.md)** · Hỏi trên kho cá nhân hoặc trong một tài liệu. Mở dẫn chứng tại trang PDF hoặc đoạn văn. Tra hợp đồng hết hạn tháng tới theo ngày đã xác nhận.

**[Tìm theo nghĩa](docs/semantic.md)** · Trong Tài liệu, tìm đoạn liên quan bằng E5 cục bộ hoặc kết hợp từ khóa. Chế độ thử nghiệm cần bật riêng.

**[Phân tích tài liệu](docs/analysis.md)** · Bôi đen đoạn cần gửi, kiểm tra chi phí và trích dẫn trước khi lưu. Mặc định tắt tích hợp bên ngoài.

**Thử [Khám phá](docs/discovery.md)** · Tải hợp đồng có chữ, mở **Gán nhãn → Khám phá**, đọc đoạn nguồn và chọn nhãn. Bạn có thể sửa cụm từ rồi lưu vào bộ cá nhân mới hoặc đã có. Trên Tổng quan, vòng tiến độ đếm tài liệu đã gán nhãn theo bộ đang chọn.

**Thử bộ riêng** · Mở **Bộ nhãn → Tạo bộ nhãn**, đặt tên “Công việc” rồi chọn **Thêm nhãn** để tạo “Hợp đồng”. Kiểm tra dòng “Công việc · Cá nhân” ở đầu trang. Chỉ bạn thấy bộ này. Có thể đổi tên, ẩn và khôi phục nhãn.

> [!IMPORTANT]
> **Lưu nhãn** và **Lưu nhãn vào kho riêng** đều có hiệu lực ngay. Bạn có thể sửa nhãn mà không cần Admin duyệt. Chỉ chọn **Chia sẻ để huấn luyện** nếu bạn đồng ý cho Admin đọc văn bản và nhãn của bản gửi.

![Dashboard DocClassifier](docs/dashboard.png)

## Chạy lần đầu với Docker

Cần Git, Python 3.12 cho các script, Docker Engine chạy Linux containers và Docker Compose v2. Trên Windows có thể dùng Docker Desktop với WSL 2. Nếu đã có dữ liệu, hãy đọc [hướng dẫn nâng cấp](#nâng-cấp-lên-schema-0020) trước khi khởi động.

Nếu chưa có mã nguồn, chạy hai lệnh sau trong PowerShell hoặc terminal.

```sh
git clone https://github.com/phucdang03/DocClassifier.git
cd DocClassifier
```

Từ thư mục chứa `docker-compose.yml`, chạy lần lượt và dừng nếu một bước báo lỗi. Kiểm tra `docker version` có phần Server.

```sh
docker version
docker compose version
python scripts/init_env.py
python scripts/check_docker.py
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
python scripts/check_docker.py --running
```

Script tạo `.env` nếu chưa có. Giữ bí mật tệp này. Backend tự chạy migration khi khởi động. Cấu hình mặc định dành cho phát triển cục bộ.

| Địa chỉ | Dùng để |
|---|---|
| [Dashboard](http://127.0.0.1:5173) | Đăng ký, đăng nhập và tải tài liệu |
| [Swagger UI](http://127.0.0.1:8000/docs) | Xem và thử API |
| [Health](http://127.0.0.1:8000/health) và [Ready](http://127.0.0.1:8000/ready) | Kiểm tra dịch vụ và trạng thái sẵn sàng |

Khi gặp lỗi, chạy `docker compose logs --tail=100 backend frontend db` và xem [hướng dẫn Docker](docs/docker.md). Dùng `docker compose stop` để dừng mà vẫn giữ dữ liệu.

## Thử phân loại một tài liệu

1. Đăng ký hai tài khoản thử nghiệm. Giữ một tài khoản User để gán nhãn. Thay email bên dưới bằng email tài khoản còn lại để cấp quyền Admin trên máy phát triển.

   ```sh
   docker compose exec backend python -m app.scripts.make_admin email@example.com
   ```

2. Đăng nhập lại bằng Admin vì lệnh cấp quyền thu hồi phiên cũ. Trong **Bộ nhãn**, chọn phạm vi **Chung** khi tạo bộ “Công việc” với hai nhãn “Hợp đồng” và “Nhân sự”.
3. Đăng nhập bằng User, chọn đúng bộ nhãn, tải lên một tệp TXT mẫu và đợi trạng thái `extracted`. Mở tài liệu, chọn cả hai nhãn rồi nhấn **Lưu nhãn**. Tìm lại tệp theo tên để kiểm tra.
4. Nếu có quyền chia sẻ, chọn **Chia sẻ để huấn luyện** rồi **Đồng ý và gửi duyệt**. Bạn có thể sửa nhãn cá nhân trong lúc chờ. Bản gửi vẫn giữ các nhãn đã xác nhận.
5. Đăng nhập bằng Admin, chọn cùng bộ nhãn rồi mở **Gán nhãn & duyệt → Bản gửi huấn luyện → Xem để duyệt**. Chọn **Phê duyệt** hoặc ghi lý do và chọn **Trả lại**. Chủ kho có thể xem quyết định trong lịch sử tài liệu.

**Thử AI.** Bộ nhãn mới chưa có mô hình hoạt động. Bạn có thể chọn **Khám phá**, gán thủ công, dùng [mô hình DEMO tiếng Việt](docs/demo-vi.md) trong môi trường demo riêng hoặc [huấn luyện](docs/training.md) và [kích hoạt](docs/deployment.md) mô hình cho bộ đã chọn. Mô hình dự đoán trong danh mục đã học. Trong **Dự đoán AI**, chọn **Dự đoán và lưu**, kiểm tra các nhãn rồi chọn **Lưu nhãn vào kho riêng**. Chỉ nhãn trong bộ hiện tại được thay thế.

**Rút quyền huấn luyện** áp dụng cho mọi lần gửi của tài liệu trong bộ đang chọn. Các phiên bản dataset liên quan bị đánh dấu và ngừng sử dụng cùng mô hình đã học từ chúng. Lịch sử và nhãn cá nhân vẫn còn. Tệp xuất ra ngoài không thể được thu hồi tự động.

## Phân quyền

| Hành động | user | admin |
|---|---|---|
| Xem danh sách nhãn, phân loại thử văn bản | Có | Có |
| Xem, gán nhãn, gửi duyệt, dự đoán và phản hồi | Tài liệu của mình | Tài liệu của mình |
| Xóa hoặc trích xuất lại tài liệu | Tài liệu của mình | Tài liệu của mình |
| Quản lý nhãn, bộ nhãn và xem thống kê nhãn | Không | Có |
| Sửa nhãn cá nhân và rút quyền huấn luyện | Tài liệu của mình | Tài liệu của mình |
| Duyệt hoặc trả lại | Không | Bản được chia sẻ, do người khác gửi |
| Quản lý tập dữ liệu, huấn luyện và triển khai | Không | Có |

Admin không thể duyệt hoặc trả lại bản do chính mình gửi hoặc gán nhãn. Nếu chỉ có một admin, hãy để user gán nhãn và gửi duyệt.

## Kiến trúc và dữ liệu

```mermaid
flowchart LR
    UI[React và Vite] --> API[FastAPI]
    API --> DB[(PostgreSQL 16)]
    API --> Storage[Tệp và mô hình]
    API --> ML[TF-IDF và Logistic Regression]
    ML --> UI2[Gợi ý theo bộ nhãn]
    UI2 --> Private[Lưu nhãn cá nhân]
    Private -->|Tùy chọn| Consent[Xác nhận chia sẻ]
    Consent --> Review[Admin duyệt]
    Consent -->|Rút quyền| Block[Cách ly dữ liệu và mô hình liên quan]
    Review --> Dataset[Phiên bản tập dữ liệu]
    Dataset --> Train[Huấn luyện và kích hoạt]
    Train --> ML
```

| Thư mục | Nội dung |
|---|---|
| [backend/app](backend/app/) | Python 3.12, FastAPI, SQLAlchemy, xử lý tài liệu và scikit-learn |
| [backend/alembic](backend/alembic/) | Lịch sử schema PostgreSQL |
| [frontend/src](frontend/src/) | React, Vite và Node.js 22 |
| [scripts](scripts/) | Kiểm tra cấu hình, sao lưu, phục hồi và đóng gói |
| [docs](docs/) | Hướng dẫn nghiệp vụ, triển khai và bàn giao |

Tệp và mô hình nằm trong `backend/storage` khi chạy cấu hình phát triển. Sao lưu thư mục này cùng thời điểm với PostgreSQL. Git chỉ chuyển các tệp đã commit và push.

## Tiếp nối giữa Codex Desktop và Cloud

Đọc [AGENTS.md](AGENTS.md), [trạng thái hiện tại](docs/memory/CURRENT_STATUS.md), [nhật ký](docs/memory/SESSION_LOG.md) và [việc tiếp theo](docs/memory/NEXT_TASKS.md). Kiểm tra nhánh và thay đổi cục bộ trước khi cập nhật.

```sh
git status -sb
git fetch origin
git log -3 --oneline
```

Nếu đang ở `main` và thư mục làm việc sạch, chạy `git pull --ff-only origin main`. Nếu công việc chưa hợp nhất, chuyển sang đúng nhánh đã đẩy lên GitHub. Trước khi đổi máy, ghi lại kết quả kiểm thử và việc còn dở trong [docs/memory](docs/memory/), commit và push cùng thay đổi. Lịch sử chat, cơ sở dữ liệu và tệp tải lên cần được quản lý riêng.

## Lộ trình Sprint 19–28

| Sprint | Mục tiêu | Phụ thuộc | Công nghệ dự kiến |
|---|---|---|---|
| 19 · P0 | Tiến độ và trải nghiệm phân loại | S18 | React, FastAPI, SQLAlchemy |
| 20 · P0 | Phân tích tài liệu bằng LLM | S19 | FastAPI, Pydantic, API mô hình |
| 21 · P0 | Tìm kiếm ngữ nghĩa | S19 và dữ liệu mẫu | E5, PostgreSQL, pgvector |
| 22 · P0 | Hỏi đáp có nguồn | S20 và S21 | RAG, SQL, LLM |
| 23 · P0 | Trợ lý gọi công cụ | S22 | FastAPI, Function Calling |
| 24 · P0 | Xác nhận và thực thi kế hoạch | S23 | Máy trạng thái, PostgreSQL |
| 25 · P0 | Môi trường AWS thử nghiệm | S24 và duyệt chi phí | EC2, S3, IAM, Docker |
| 26 · P1 | Vận hành và phục hồi trên AWS | S25 | RDS, CloudWatch, GitHub Actions |
| 27 · P1 | Trải nghiệm và chất lượng giao diện | S19 và S24 | React, TypeScript, Playwright |
| 28 · P0 | Nghiệm thu và hồ sơ sản phẩm | S19–27 và TC18 còn mở | UAT, CI, báo cáo đánh giá |

[30 yêu cầu và ca nghiệm thu](docs/memory/ROADMAP.md) · [Hồ sơ dự án 3.0](https://drive.google.com/drive/folders/1fxUNxGEt0TsLxYgy55hIXexTA7wF3XdY) · [Giới hạn đã biết](docs/memory/KNOWN_ISSUES.md)

## Kiểm thử

Dùng môi trường Python 3.12 riêng đã kích hoạt và cơ sở dữ liệu thử. Từ thư mục gốc, chạy kiểm thử backend mặc định với SQLite.

```sh
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
cd ..
```

Giữ môi trường Python trên khi chạy Playwright vì bài thử tự khởi động backend riêng.

```sh
cd frontend
npm ci
npm run build
npx playwright install chromium
npm test
cd ..
```

Xem [quy trình CI](docs/release.md) để kiểm tra trên PostgreSQL, Chromium và Docker staging. Xem [đánh giá tiếng Việt](docs/vietnamese.md) trước khi dùng mô hình trên tài liệu nghiệp vụ.

## Tài liệu chuyên sâu

- [Bảo mật và quản lý tài khoản](docs/account-security.md)
- [Docker và môi trường phát triển](docs/docker.md) · [Cấu hình production](docs/production.md)
- [Dashboard](docs/dashboard.md) · [Tài liệu](docs/documents.md) · [Gán nhãn và kiểm duyệt](docs/annotations.md)
- [Tập dữ liệu](docs/datasets.md) · [Huấn luyện](docs/training.md) · [Triển khai](docs/deployment.md)
- [Phân loại](docs/classification.md) · [Phản hồi](docs/feedback.md) · [Kiểm thử và hiệu năng](docs/testing.md)
- [Máy chủ và HTTPS](docs/server.md) · [Sao lưu, phục hồi và giám sát](docs/operations.md)

## Nâng cấp lên schema 0020

0020 thêm [kế hoạch có xác nhận](docs/plans.md). Không hạ schema khi còn lịch sử kế hoạch. 0019 thêm bảng đoạn và vector. Hạ về 0018 sẽ xóa chỉ mục có thể dựng lại. 0018 bổ sung ngân sách và bản phân tích được người dùng xác nhận. Không hạ schema khi hai bảng mới có dữ liệu. 0017 bổ sung [hàng đợi và OCR](docs/jobs.md). Cần dựng lại image backend. 0016 thêm thùng rác. Không hạ phiên bản khi còn tệp trong thùng rác. Không chạy API cũ trên dữ liệu mới vì có thể hiển thị lại tài liệu đã ẩn.

Sao lưu và thử trên bản sao trước. 0015 thêm thư mục và yêu thích. Không hạ xuống 0014 khi đã có dữ liệu thư viện. Xem [hướng dẫn](docs/library.md).

> [!WARNING]
> Kiểm tra nguồn database trước khi chạy lệnh. Migration GitHub `0007` tạo bảng `deployment_events`. Bản ZIP Cloud cũ có migration cùng số nhưng cấu trúc khác. Nếu đã chạy bản ZIP đó, hãy đối chiếu schema trên bản sao và lập phương án chuyển đổi riêng trước khi nâng cấp. Không dùng `alembic stamp` để bỏ qua khác biệt.

Tên Compose mặc định là docclassify. Nếu đã chạy phiên bản cũ bằng Docker, dùng cùng tên dự án Compose trước đây để giữ liên kết với volume PostgreSQL. Ví dụ, thêm COMPOSE_PROJECT_NAME=doc-classifier vào .env nếu đó là tên dự án cũ. Kiểm tra bằng docker compose ls -a trước khi khởi động. Giữ nguyên thông tin kết nối và backend/storage.

**Khi nâng lên 0014**, giữ toàn bộ bộ nhãn hiện có ở phạm vi chung. Nếu đã tạo bộ riêng, migration sẽ từ chối hạ xuống 0013 để tránh lộ dữ liệu. Không chạy backend cũ trên schema mới.

**Khi nâng qua 0013**, sao lưu cả database và storage rồi thử trên bản sao. Hệ thống giữ lịch sử, bản gửi có phép và trạng thái duyệt từ 0012. Dataset trước 0012 chưa xác minh vẫn bị cách ly. Đọc [quy trình nâng cấp và rút quyền](docs/privacy.md) trước khi triển khai.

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

Kết quả mong đợi là 0020 (head). Các phiên trước 0011 cần đăng nhập lại.

## Tra cứu kỹ thuật

<details>
<summary>API tài liệu, nhãn và kiểm duyệt</summary>

## Upload và trích xuất text

| Endpoint | Mô tả |
|---|---|
| `POST /api/documents` | Upload `.pdf` / `.docx` / `.txt` (multipart, field `file`). Trả về ngay với `status: "uploaded"` |
| `GET /api/documents/{id}` | Xem trạng thái: `uploaded` → `extracting` → `extracted` / `failed` |
| `GET /api/documents/{id}/content` | Text đã trích xuất, tiêu đề, metadata (409 nếu chưa xong) |
| `GET /api/documents?status=&limit=&offset=` | Danh sách có phân trang |
| `POST /api/documents/{id}/reextract` | Thử lại tài liệu `failed`, `uploaded` hoặc `extracting` quá hạn |
| `DELETE /api/documents/{id}` | Chuyển vào thùng rác |
| `GET /api/documents/{id}/original` | Bản gốc của chủ tài liệu |
| `GET /api/documents/trash` | Thùng rác cá nhân |
| `POST /api/documents/{id}/restore` | Khôi phục |
| `GET /api/documents/{id}/retention` | Kiểm tra dữ liệu còn tham chiếu |
| `DELETE /api/documents/{id}/purge?confirm=true` | Xóa khỏi kho trực tuyến khi không còn tham chiếu |

```bash
curl -X POST http://127.0.0.1:8000/api/documents \
  -H "Authorization: Bearer $TOKEN" -F "file=@sach.pdf"
```

- Tác vụ quá hạn chuyển sang `failed` khi khởi động và khi quét mỗi phút. Đặt `EXTRACTION_TIMEOUT_SECONDS` theo thời gian xử lý thực tế, mặc định 1800. Chủ tài liệu yêu cầu thử lại qua API.
- Worker nhận việc từ cơ sở dữ liệu. Theo dõi qua GET /api/documents/{id}.
- Danh sách, tìm kiếm, hoạt động bảy ngày, thống kê, lịch sử và dự đoán chỉ tính tài liệu của tài khoản đang đăng nhập. Truy cập chéo kho trả về `404`.
- Giới hạn cấu hình qua `.env`: `MAX_UPLOAD_BYTES` (mặc định 10 MB), `MAX_PDF_PAGES` (300), `MAX_TEXT_CHARS` (2 triệu).
- Trang PDF thiếu văn bản dùng OCR tiếng Việt. Xem [nhập theo lô và sửa OCR](docs/jobs.md).
- Production: đặt thêm giới hạn dung lượng ở reverse proxy (vd nginx `client_max_body_size`), vì server phải nhận hết body trước khi kiểm tra.
- File lưu ở `backend/storage/uploads/` dưới tên ngẫu nhiên; tên gốc chỉ lưu trong DB để hiển thị.

## Gán nhãn và kiểm duyệt

Bảng `document_labels` chứa nhãn hiện hành. Dataset mới chỉ dùng bản được chủ kho chia sẻ và được Admin độc lập duyệt, với văn bản còn khớp lần gửi. Nhãn nhập từ CMU và nhãn có trước bản 0006 cần được xác nhận. Xem [hướng dẫn API và ví dụ](docs/annotations.md).

| Endpoint | Mô tả |
|---|---|
| `PUT /api/documents/{id}/labels` | Đặt **toàn bộ** nhãn của tài liệu: `{"label_ids": [1, 3]}`. Gửi `[]` để xóa hết |
| `GET /api/documents/{id}/labels` | Nhãn hiện tại kèm người gán và thời điểm gán |
| `GET /api/documents?labeled=false` | Không có nhãn nào, kể cả kết quả rỗng đã duyệt |
| `GET /api/documents?label_id=1` | Tài liệu có label này |
| `GET /api/labels/stats?label_set_id=2` | Đếm theo bộ 2, bao gồm số tài liệu chưa gán trong bộ này |
| `PUT /api/documents/{id}/labels?label_set_id=2` | Thay thế riêng bộ 2, không ảnh hưởng bộ khác |
| `GET /api/labels/stats` | Đếm tài liệu theo nhãn, gồm cả bản chưa duyệt (chỉ admin) |
| `GET /api/annotations?label_set_id=1&status=completed` | Bản của tôi đang chờ duyệt trong bộ 1 |
| `POST /api/documents/{id}/annotations/{set}/withdraw` | Rút quyền với `expected_revision` hiện tại của chủ kho |
| `GET /api/reviews?label_set_id=1` | Danh sách bản gửi huấn luyện cho Admin độc lập |
| `GET /api/reviews/{id}?label_set_id=1` | Văn bản, nhãn và lần sửa của bản đang chờ duyệt |
| `GET /api/annotations/stats?label_set_id=1` | Thống kê trạng thái theo bộ và quyền truy cập |

Quy tắc:
- Nhãn cá nhân sửa được ở mọi trạng thái. Mỗi bản gửi giữ nguyên nội dung của lần chia sẻ. Xem [cách quản lý đóng góp](docs/privacy.md).
- `PUT` là thay thế toàn bộ, idempotent và nguyên tử: một label sai thì không có thay đổi nào được ghi.
- Nhãn giữ nguyên qua lần `PUT` mới thì giữ người gán và thời điểm gán ban đầu.
- Label đã tắt (`is_active=false`) không gán mới được, nhưng nhãn đã gán từ trước vẫn được giữ.
- Đổi tên hoặc xóa nhãn gắn với tài liệu khác chủ trả về `409`. Với nhãn chỉ dùng trong kho của Admin, xóa liên kết cần `?force=true` và vẫn phải thỏa các ràng buộc trạng thái.
  Nên tắt label thay vì xóa để không mất dữ liệu huấn luyện.
- Chỉ tài liệu `extracted` mới được tính trong thống kê (vì chỉ chúng có text để huấn luyện).

</details>

<details>
<summary>Nhập dữ liệu mẫu CMU và giấy phép</summary>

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

</details>

<details>
<summary>Tạo migration khi phát triển</summary>

## Migration (Alembic)

```bash
# Sau khi sửa model trong app/models/:
docker compose exec backend alembic revision --autogenerate -m "mô tả thay đổi"
# MỞ file mới trong backend/alembic/versions/ để kiểm tra, rồi:
docker compose exec backend alembic upgrade head
docker compose exec backend alembic check     # báo nếu model còn lệch với DB
```

Model mới phải được import trong `app/models/__init__.py` thì Alembic mới thấy.

</details>
