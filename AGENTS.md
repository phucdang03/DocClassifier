# DocClassifier

## Tiếp nối trên Desktop và Cloud

- Trao đổi bằng tiếng Việt. Đọc docs/memory/CURRENT_STATUS.md, NEXT_TASKS.md, DECISIONS.md và mục mới nhất trong SESSION_LOG.md. Xem PROJECT_CONTEXT.md và KNOWN_ISSUES.md trước khi thay đổi phạm vi.
- Kiểm tra git status -sb, git log -3 --oneline và nhánh hiện tại. Khi có kết nối, git fetch origin rồi so sánh HEAD với nhánh bàn giao. Nếu có thay đổi chưa commit, bảo toàn chúng. Không tự ghi đè bằng bản ZIP.
- Khi cần đọc thay đổi mới, dùng git pull --ff-only trên nhánh sạch có upstream tương ứng. Nếu phân kỳ, kiểm tra commit hai phía trước khi hợp nhất.
- Dùng mã yêu cầu trong docs/memory/ROADMAP.md để liên kết việc, kiểm thử và PR. Chỉ triển khai phần được yêu cầu.

## Phát triển

- Backend Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL 16. Frontend React và Vite, Node 22. Dùng phiên bản khóa trong backend/requirements-dev.txt và frontend/package-lock.json.
- Trong backend với môi trường kiểm thử riêng, chạy python -m pytest -q và ruff check . Trong frontend chạy npm ci, npm run build và npm test khi có trình duyệt Playwright. Đối chiếu docs/release.md cho kiểm thử PostgreSQL và Docker staging.
- Không dùng DB thật để thử. Không đưa .env, token, dữ liệu người dùng, storage hoặc bản sao lưu lên Git. Không chép migration Cloud 0007 sang lịch sử GitHub.
- Chỉ có User và Admin. Giữ lịch sử, revision và khả năng tái tạo mô hình. Kiểm tra cả API lẫn giao diện khi thay đổi quyền.

## Bàn giao

Khi có thay đổi đáng kể, cập nhật CURRENT_STATUS, NEXT_TASKS, SESSION_LOG và các quyết định hoặc lỗi liên quan. Ghi nhánh, commit cơ sở, tệp, lệnh đã chạy, kết quả, việc chưa kiểm tra và bước kế tiếp. Dùng CHANGELOG.md cho thay đổi sản phẩm. Kiểm tra git diff --check và các tệp chuẩn bị commit. Khi được giao đồng bộ, đẩy đúng nhánh và xác minh SHA từ xa. Báo rõ phần còn cục bộ. Không tự động hợp nhất PR.
