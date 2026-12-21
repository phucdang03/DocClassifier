# Nhật ký bàn giao

## Sprint 11 • Cloud • sprint/11-privacy
Cơ sở main b3a191a sau PR #3. R11.1–3 thay đổi backend/app, backend/alembic, backend/tests, frontend/src, frontend/tests, scripts, README, CHANGELOG và docs/privacy.md. Cập nhật quyền chủ kho, hàng chờ duyệt riêng, xác nhận khi gửi và cách ly nguồn cũ. Xem CURRENT_STATUS và KNOWN_ISSUES trước khi nâng cấp.

- Backend Python 3.12 chạy `python -m pytest -q` trên SQLite và PostgreSQL 16, mỗi môi trường đạt 179 ca. `python -m pytest -q tests/verify_postgres.py` đạt 3 ca. Chạy lại 53 ca PostgreSQL liên quan sau điều chỉnh cuối. Ruff check, format và 19 kiểm thử scripts đạt.
- Thử riêng trên schema dùng một lần dựng từ chuỗi migration gốc của Cloud 0007. Kiểm tra bị chặn trước khi chạy upgrade, revision, danh sách bảng và bản ghi mẫu giữ nguyên. Không sao chép migration đó vào Git.
- Frontend dùng Node 24 cục bộ, npm ci, Prettier, npm run build và 5 kiểm thử Playwright trên bản build với Chromium hệ thống. CI kiểm tra Node 22 và Docker staging. Kiểm tra git diff --check và liên kết tài liệu.
- Không chạy trên dữ liệu thật, chưa diễn tập HTTPS, tải và phục hồi trên máy đích. Không đưa môi trường thử, bản sao DB hay cấu hình trình duyệt cục bộ vào Git. Tiếp theo xem PR, đồng bộ sau khi gộp và làm R12.1.

## Cloud • docs/readme-refresh
Cơ sở dcfc387. Cập nhật README, xác nhận PR #2 đã gộp và đối chiếu hướng dẫn đăng nhập lại sau cấp quyền. Kiểm tra liên kết nội bộ và git diff --check. Chỉ sửa tài liệu. Tiếp theo R11.1.

## Sprint 10.8 • Cloud • docs/sprint-10-8-handoff
Cơ sở d3b6e5c. Đọc mã, đối chiếu CI, chạy lại backend, build, trình duyệt và benchmark. Thêm AGENTS.md cùng docs/memory. Không đổi mã chạy, DB hay cấu hình triển khai. Xem REVIEW.md để biết lệnh và kết quả. Tiếp theo R11.1.

## Mẫu ghi phiên mới
Ngày và môi trường • nhánh và commit cơ sở • mã việc • tệp và quyết định • test đạt hoặc lỗi • phần chưa đẩy • bước tiếp theo.
