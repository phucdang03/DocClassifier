# DocClassifier · Sprint 26 · Vận hành và phục hồi

Phạm vi được duyệt gồm dữ liệu tổng hợp, Moto và runner GitHub tạm thời. Không triển khai tài nguyên AWS. Giữ schema 0020 và mặc định tắt gửi chỉ số.

## TC26.1 · Phục hồi ngoại tuyến

Chạy `docker compose -p dc26test -f compose.integration.yml up --build --abort-on-container-exit --exit-code-from tests` trên máy thử riêng. Hai máy chủ PostgreSQL 16 dùng tmpfs và pgvector, không công bố cổng. Chỉ dùng project mới trống. Bài diễn tập nằm trong backend/tests/drill26.py.

1. Ngừng ghi, kết thúc các thao tác xóa. Chốt một mốc cho DB, tệp trên S3 và thư mục models. Giữ bản kê trong miền tin cậy độc lập. inventory kiểm tra SHA-256 tệp và mô hình, lập số hàng và dấu vân tay từng bảng ứng dụng. Chỉ dùng cho lab nhỏ vì cần đọc toàn bộ dữ liệu.
2. Khôi phục sang máy chủ, bucket và thư mục sạch. Không nối người dùng hoặc khởi động worker. So sánh bản kê và kiểm tra vector_dims. Sai một nhãn, thiếu tệp hay lệch hàm băm đều phải dừng.
3. Đối chiếu với sổ rút quyền mới nhất ở ngoài bản sao. Bài thử dùng DB nguồn còn hoạt động. Chặn mở khi thiếu sổ, thiếu sự kiện hoặc dataset vẫn cho phép huấn luyện. Phát lại việc rút quyền bằng dịch vụ ứng dụng và kiểm tra cách ly trước khi cho phép truy cập. Nếu có lần cấp lại hoặc thay đổi khác sau mốc phải đối soát riêng. Không tự động đưa bản phục hồi vào sử dụng.
4. Ghi thời gian từ lúc bắt đầu nạp đến khi kiểm tra xong, tuổi bản sao lúc bắt đầu và số tệp mất. Không có mục tiêu RTO/RPO được duyệt. Thời gian lab không bao gồm cấp máy, tải dữ liệu qua mạng thực hay đổi tuyến.

## TC26.2 · Chỉ số và cảnh báo

Chạy pytest -q -s tests/test_telemetry.py trong ảnh tests. Thử hàng đợi trích xuất chậm và timeout nhà cung cấp, kiểm tra thông báo SNS tới hàng đợi ops26 bằng Moto. Việc đánh giá ngưỡng trong bài thử là mô phỏng một phút. Không gửi email thật.

Cấu hình tham khảo aws-ops.yml dùng hai subnet riêng khác AZ, nhóm mạng và vai trò từ aws-lab.yml, DB mã hóa và cổng 5432 từ nhóm ứng dụng. compose.ops.yml ghép sau compose.aws.yml để bỏ DB nội bộ. Cần DSN giới hạn quyền qua DC_RDS_URL, sslmode=verify-full, sslrootcert=/run/rds-ca.pem, DC_CA_FILE và DC_LOG_GROUP. Không ghi DSN vào báo cáo. Phải kiểm tra quyền tạo extension vector và kết nối TLS trong lab được duyệt trước khi dùng. Tạo stack có thể tính phí, kể cả lưu snapshot sau thu dọn.

Chỉ bật LAB_LOG_GROUP khi có image AWS và vai trò phù hợp. [CloudWatch EMF](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format_Specification.html) nhận số đo và ID sinh nội bộ. X-Request-ID nối phản hồi với log. Namespace DocClassifier/Lab dùng một lab mỗi vùng/tài khoản. Cảnh báo theo phút khi p95 từ 1.500 ms, từ 3 lỗi máy chủ, tuổi hàng đợi từ 120 giây hoặc có lỗi nhà cung cấp. Tổng Tokens chỉ ghi khi nhà cung cấp trả usage. ReservedMicroUSD là chi phí dự trù. Hàng đợi log tối đa 512 sự kiện, có thể mất số đo khi đầy, lỗi gửi hoặc tắt máy. Nếu gián đoạn, kiểm tra trạng thái bộ gửi trước khi kết luận hệ thống bình thường.

## TC26.3 · Triển khai thử và quay lui

CI kiểm thử trước, sau đó đóng gói SHA trên main. Trong lab tạm, scripts/rollback26.sh dựng lại backend từ cha thứ nhất, dùng cùng DB schema 0020, kiểm tra bản mới, dừng DB lab để tạo lỗi 503 rồi khởi động DB và quay về image trước. So ID image, schema, /ready và thời gian. Bài thử không thay đổi tuyến Production. Nếu schema không tương thích, dừng và phục hồi bộ dữ liệu đồng nhất theo TC26.1 trước khi chạy bản cũ.

Workflow lab26.yml chỉ nhận SHA đầy đủ trên main cùng ID lần CI push thành công. Cần environment lab26 có người duyệt bắt buộc, cấm tự duyệt và quyền đọc cấu hình. Nếu chưa có điều kiện này, bước xác minh phải dừng. Sau duyệt kiểm tra lại main, manifest và SHA-256 rồi chạy Docker trên runner tạm. Không có quyền AWS, không tự phát hành. Chưa chạy quy trình duyệt thủ công thật.
