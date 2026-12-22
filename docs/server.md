# DocClassifier • Triển khai HTTPS trên một máy chủ

Lệnh backup tạo manifest.json cho hai tệp sao lưu. Đối chiếu checksum trước khi diễn tập. Xem [kiểm tra phiên, quyền và tải](acceptance.md).

Dùng một bản checkout riêng cho máy chủ Linux, Docker Compose hiện đại hỗ trợ !reset và Python 3.10 trở lên. Cụm docclassify-server có volume riêng. Không sao chép .env.production của máy phát triển. Dùng cùng tài khoản vận hành trong suốt vòng đời cụm.

## Chuẩn bị

- Tạo bản ghi A của tên miền trỏ tới IPv4 máy chủ. Cấu hình này chỉ mở IPv4. Xử lý các bản ghi AAAA trỏ sai trước khi cấp chứng chỉ.
- Kiểm tra cổng TCP 80 và 443 còn trống. Chỉ cho phép hai cổng này từ Internet, giới hạn SSH ở IP quản trị và giữ phiên SSH dự phòng khi sửa firewall. Kiểm tra cả firewall nhà cung cấp và quy tắc Docker. Không công bố 5432, 8000, 8080 hay 2019.
- Xem [Docker và firewall](https://docs.docker.com/engine/network/packet-filtering-firewalls/) và [HTTPS tự động của Caddy](https://caddyserver.com/docs/automatic-https). Đảm bảo máy chủ truy cập được DNS và dịch vụ cấp chứng chỉ.
- Xác nhận chính sách đăng ký tài khoản trước khi cho phép người ngoài truy cập. Cụm mới có dữ liệu trống. Chỉ cấp quyền admin cho tài khoản đã xác minh.

## Địa chỉ khách và hạn mức

Caddy ghi đè X-Real-IP bằng địa chỉ kết nối mà nó nhận được. Nginx chỉ tin giá trị này qua socket trong volume edge_socket dùng chung với gateway. Kết nối TCP trực tiếp giữ địa chỉ nguồn của nó. Khi nâng từ bản cũ phải dựng lại frontend và tạo lại gateway cùng cấu hình mới. Không gắn volume socket vào dịch vụ khác. Nếu có NAT hoặc proxy khác đứng trước Caddy, nhiều khách vẫn có thể xuất hiện dưới cùng một địa chỉ.

## Triển khai

Thay docs.example.org bằng tên miền thật đã kiểm soát. Khi chỉ định tên miền khác localhost, lệnh up mở hai cổng trên mọi giao diện IPv4. Chạy từ thư mục gốc.

~~~sh
umask 077
python3 scripts/server.py up --domain docs.example.org
python3 scripts/server.py status
python3 scripts/check_https.py docs.example.org
~~~

Caddy lưu khóa và chứng chỉ ở volume tls_data. Giữ volume này qua các lần cập nhật. Nếu quá trình cấp chứng chỉ chưa xong, xem log trước khi thử lại. Kiểm tra lại từ máy ngoài mạng bằng check_https.py với kho tin cậy hệ thống. Trạng thái healthy của gateway chỉ xác nhận tiến trình phản hồi.

~~~sh
docker compose -p docclassify-server --env-file .env.production -f compose.production.yml -f compose.https.yml logs --tail 60 gateway
~~~

## Thử riêng trên máy cục bộ

Trên bản checkout thử độc lập, bỏ --domain để chỉ nghe loopback. Không chạy lệnh này trên cụm đã công khai. Chỉ truyền chứng chỉ CA công khai cho tiến trình kiểm thử.

~~~sh
python3 scripts/server.py up
docker compose -p docclassify-server --env-file .env.production -f compose.production.yml -f compose.https.yml cp gateway:/data/caddy/pki/authorities/local/root.crt /tmp/docclassify-root.crt
python3 scripts/check_https.py localhost --ca /tmp/docclassify-root.crt
~~~

## Sao lưu và giám sát

Tạo trước thư mục riêng ngoài repo, quyền 0700. Lệnh backup dừng backend trong lúc sao lưu, nên chọn giờ ít tải và chờ tác vụ huấn luyện hoàn tất. Tránh chạy đồng thời với nâng cấp. Chỉ dùng thư mục backup-* hoàn tất. Các thư mục partial-* là bản chưa hoàn chỉnh.

~~~sh
python3 scripts/server.py backup --directory /srv/backups/docclassify
~~~

Ví dụ crontab trên Linux khi repo nằm ở /srv/DocClassifier. Điều chỉnh đường dẫn, PATH và cấu hình nhận cảnh báo khi lệnh thất bại. Dòng thứ hai nên chạy từ máy giám sát bên ngoài có bản sao mã nguồn.

~~~cron
15 2 * * * cd /srv/DocClassifier && flock -n /srv/backups/docclassify/job.lock python3 scripts/server.py backup --directory /srv/backups/docclassify
*/5 * * * * cd /srv/DocClassifier && python3 scripts/check_https.py docs.example.org
~~~

Sao lưu riêng .env.production và dữ liệu TLS vào nơi quản lý bí mật. Mã hóa bản sao trước khi chuyển ra ngoài máy chủ, giới hạn thời gian lưu và theo dõi dung lượng. Diễn tập trên cụm cô lập với volume mới, tạo database rỗng có pgvector rồi dùng pg_restore --exit-on-error cho database.dump. Giải nén storage.tar từ nguồn tin cậy vào volume storage trống với quyền ghi của UID 10001. Đối chiếu phiên bản Alembic, đăng nhập và đọc lại tài liệu mẫu trước khi chuyển lưu lượng.

## Dừng và quay lui

Dùng python3 scripts/server.py stop khi cần ngừng phục vụ. Giữ các volume, không dùng down -v. Ghi lại commit và image trước mỗi lần nâng cấp. Nếu cần quay lui, chạy lại bản đã xác minh với chính tên miền cũ sau khi kiểm tra tương thích schema. Nếu schema không tương thích, khôi phục đồng bộ hai kho dữ liệu trên cụm cô lập trước.
