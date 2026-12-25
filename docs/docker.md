# Docker cho môi trường phát triển DocClassifier

Cấu hình này dùng PostgreSQL 16, FastAPI, React và Vite trên máy cục bộ. Backend tự nâng schema khi khởi động. Frontend chạy Vite dev và backend bật reload. Không dùng bộ cấu hình này để mở dịch vụ ra Internet.

## Trước khi chạy

Cần Python 3.12 cho các script, Docker Engine chạy Linux containers và Docker Compose v2. Trên Windows có thể dùng Docker Desktop với WSL 2. Kiểm tra docker version có thông tin Server.

Nếu đã có dữ liệu, giữ nguyên .env, tên dự án Compose, volume và backend/storage. Sao lưu PostgreSQL và storage cùng thời điểm. Nếu thiếu .env cũ, khôi phục từ bản sao thay vì tạo mật khẩu khác cho volume hiện hữu.

## Cài mới

Tại thư mục gốc của dự án, chạy lần lượt. Dừng nếu có lệnh báo lỗi.

~~~powershell
docker version
docker compose version
python scripts/init_env.py
python scripts/check_docker.py
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
python scripts/check_docker.py --running
~~~

init_env.py tạo .env khi chưa có, dùng một mật khẩu ngẫu nhiên đồng nhất cho PostgreSQL và DATABASE_URL cùng SECRET_KEY độc lập. Không ghi đè tệp có sẵn. Không đưa .env vào Git hay gửi kết quả docker compose config chưa lọc vì chứa thông tin bí mật. Tránh đặt biến POSTGRES_* trong shell khác giá trị ở .env.

check_docker.py kiểm tra cấu hình chính, cấu hình tích hợp, cổng cục bộ, thông tin kết nối và proxy. Tùy chọn --running kiểm tra Alembic 0019, /health, /ready, phần tử gốc dashboard và HTTP 401 khi gọi /api/auth/me qua frontend mà chưa đăng nhập.

| Dịch vụ | Truy cập từ máy cục bộ | Trong mạng Compose |
|---|---|---|
| Dashboard | http://127.0.0.1:5173 | frontend:5173 |
| API | http://127.0.0.1:8000/docs | backend:8000 |
| PostgreSQL | 127.0.0.1:5432 | db:5432 |

## Kiểm tra và vận hành

~~~powershell
python -m unittest discover -s scripts -v
docker compose -p docclassify-it101 -f compose.integration.yml up --build --abort-on-container-exit --exit-code-from tests
docker compose -p docclassify-it101 -f compose.integration.yml down
~~~

Ghi nhận mã thoát bước up trước khi dừng cụm kiểm thử. Cơ sở dữ liệu thử dùng tmpfs riêng. Trong ứng dụng chính, đăng ký tài khoản thử, tải tệp, chờ extracted, sau đó chạy docker compose restart và kiểm tra lại tài liệu sau khi các dịch vụ sẵn sàng. Dừng bằng docker compose stop. Không xóa volume dữ liệu.

Nếu Docker Engine chưa trả lời, mở Docker Desktop và đợi docker version hiển thị Server. Nếu một dịch vụ không healthy, xem docker compose ps và docker compose logs --tail 80 db backend frontend. Che thông tin cá nhân trước khi chia sẻ log. Nếu cổng bận, xác định tiến trình đang sử dụng trước khi đổi cấu hình. Xem hướng dẫn nâng cấp và quản trị tài khoản trong README.

## Khi kết nối PyPI không ổn định

Hai image backend dùng chung lớp phụ thuộc runtime. BuildKit mặc định cài các gói đã khóa từ PyPI. Có thể chỉ định nguồn bổ sung tên wheelhouse trỏ tới thư mục chứa các tệp .whl đã kiểm tra mã băm, phù hợp Python 3.12 và nền tảng Linux của image. Giữ thư mục này bên ngoài kho Git. Khi thư mục có dữ liệu, pip chỉ dùng các tệp trong đó. Nếu thiếu gói, bước build sẽ dừng. Không dùng gói chưa xác minh.

Ví dụ với PowerShell, đặt WHEEL_DIR thành đường dẫn tuyệt đối của bộ gói. Chỉ chạy sau khi đã tạo .env và kiểm tra docker compose config --quiet.

~~~powershell
docker buildx build --load --build-context "wheelhouse=$env:WHEEL_DIR" --target runtime -t docclassify-backend:latest ./backend
docker compose build frontend
docker compose up --no-build -d --wait --wait-timeout 300
python scripts/check_docker.py --running
~~~

Ví dụ dùng tên dự án mặc định docclassify và tag tương ứng. Nếu đổi tên dự án, kiểm tra tên image bằng docker compose config --images trước khi build. Tệp .whl được gắn tạm lúc build, không sao chép vào image cuối.
