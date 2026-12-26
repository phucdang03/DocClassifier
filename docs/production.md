# DocClassifier • Cấu hình production trên một máy

Bản này dành cho một máy chủ Docker. Nginx phục vụ tệp React đã build và chuyển tiếp /api, /health và /ready. Chỉ 127.0.0.1:8080 được công bố. Backend dùng một tiến trình Uvicorn, không reload. Cả Nginx và FastAPI chạy bằng tài khoản không phải root, với hệ thống tệp gốc chỉ đọc. PostgreSQL và kho tài liệu dùng volume riêng của docclassify-production.

## Cài lần đầu

Từ thư mục gốc, dùng Python 3.12 và Docker Compose v2 trở lên. Kiểm tra tên dự án trước khi chạy. Không đặt COMPOSE_PROJECT_NAME trùng môi trường phát triển. Các biến DC_DB_PASSWORD, DC_SECRET_KEY và DC_PORT từ shell có thể ghi đè tệp. Nếu đã có dữ liệu, khôi phục đúng tệp khóa, không tạo mật khẩu mới cho volume cũ.

~~~powershell
python scripts/init_production.py
python scripts/check_production.py
docker compose --env-file .env.production -f compose.production.yml up -d --build --wait --wait-timeout 300
python scripts/check_production.py --running
~~~

Lệnh đầu tạo .env.production nếu chưa có. Giữ tệp này ngoài Git và sao lưu vào nơi quản lý bí mật. Không chia sẻ kết quả compose config ở dạng đầy đủ. DC_PORT mặc định là 8080. UI và API dùng cùng nguồn. Máy đã có image đúng phiên bản có thể dùng --no-build thay cho --build để khởi động lại. Nếu PyPI chậm, xem hướng dẫn wheelhouse trong docker.md và chọn đúng target production cho backend.

Mở http://127.0.0.1:8080. Đăng ký tài khoản đầu tiên. Chỉ nâng quyền tài khoản đã xác minh, thay địa chỉ ví dụ bằng email cần cấp quyền.

~~~powershell
docker compose --env-file .env.production -f compose.production.yml exec backend python -m app.scripts.make_admin admin@example.org
~~~

## Vận hành

~~~powershell
docker compose --env-file .env.production -f compose.production.yml ps
docker compose --env-file .env.production -f compose.production.yml logs --tail 60 backend frontend
docker compose --env-file .env.production -f compose.production.yml stop
~~~

Không dùng down -v trên môi trường có dữ liệu. Dừng ghi và sao lưu đồng bộ PostgreSQL, volume storage và cấu hình bí mật trước mỗi lần nâng cấp. Backend chạy alembic upgrade head khi khởi động. Schema hiện tại là 0020. Kiểm tra [nguồn dữ liệu và mô hình](privacy.md) trước khi cập nhật. Nếu cần quay lui, dùng bộ image production đã kiểm chứng tương thích với phiên bản dữ liệu. Nếu chưa có bộ trước đó, dừng cụm và thử khôi phục trên máy riêng. Không dùng volume của bản phát triển để thay thế.

## Giới hạn triển khai

Đây là môi trường HTTP trên loopback. Trước khi mở truy cập từ xa cần thiết lập tên miền, HTTPS, kiểm soát truy cập, sao lưu và giám sát. Không đổi địa chỉ nghe thành 0.0.0.0 để thay cho bước này. Nginx cho phép 11 MiB cả phần bao multipart, API giới hạn 10 MiB mỗi tệp. Thời gian chờ đọc từ backend là 600 giây. Theo dõi dung lượng lưu trữ và thời gian huấn luyện đồng bộ trước khi tăng tải.
Các image nền Python, Node và Nginx được cố định bằng SHA-256. Khi cập nhật bản vá, đổi mã băm sau khi kiểm tra nguồn và chạy lại hồi quy. PostgreSQL dùng thẻ pg16. Cần lưu mã image thực tế khi chuyển môi trường.
