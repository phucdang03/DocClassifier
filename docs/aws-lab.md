# DocClassifier · S25 · Môi trường AWS thử nghiệm

## R25.1 · Điều kiện và chi phí

Chỉ dùng dữ liệu tổng hợp và tài khoản thử nghiệm riêng. Chưa tạo tài nguyên. Trước cả bước tạo AMI hoặc stack, ghi nhận phê duyệt tài khoản, vùng, VPC/subnet, người phụ trách, hạn tắt, ngân sách tháng USD và email nhận cảnh báo. Ước tính EC2 t3.medium theo giờ, EBS, snapshot/AMI, S3 theo dung lượng và yêu cầu, mạng, NAT hoặc endpoint theo vùng. Ghi chi phí thực tế sau khi dữ liệu thanh toán cập nhật.

Duyệt change set của aws-lab.yml với CAPABILITY_IAM. Launch=no vẫn tạo bucket và [AWS Budgets](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-budgets-budget.html). Kiểm tra MonthlyUSD và AlertEmail, xác minh email nhận thông báo khi chi phí thực tế cả tài khoản vượt 80% và 100%. Cảnh báo có độ trễ và không tự ngắt chi tiêu. Chỉ cập nhật Launch=yes sau khi kiểm tra ngân sách và phê duyệt mở máy.

## Dựng máy riêng

- LabImage dùng AMI x86_64 với ổ mã hóa, systemd, SSM Agent hiện hành, Docker Engine, Compose ≥2.24.4, Bash, Python 3 và curl. PrivateSubnet thuộc Vpc có DNS và tuyến HTTPS tới S3, SSM và ssmmessages. Không mở SSH, DB hay IP công cộng. Chỉ cấp quyền phiên SSM cho người vận hành đã duyệt.
- Chuẩn bị mã sạch đúng SHA tại /opt/DocClassifier. Trên máy tạo ảnh riêng, dùng biến giả tạm thời để build trước, kiểm tra digest và phiên bản của từng ảnh. Không chạy ứng dụng khi tạo AMI. Loại mọi thông tin đăng nhập, tệp môi trường, dữ liệu, volume và lịch sử phiên trước khi chụp ảnh. Đảm bảo cloud-init chạy lại trên máy mới.

```bash
export DC_BUCKET=dummy DC_REGION=us-east-1 DC_SECRET_KEY=dummy DC_DB_PASSWORD=dummy
dc() {
  docker compose -p dc25 -f compose.production.yml -f compose.https.yml -f compose.aws.yml "$@"
}
dc build --pull backend frontend
dc pull db gateway
unset DC_BUCKET DC_REGION DC_SECRET_KEY DC_DB_PASSWORD
```

UserData tạo bí mật cục bộ và .env.lab với DC_BUCKET và DC_REGION. Máy dùng [IMDSv2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-options.html) hop 2 để backend lấy quyền vai trò EC2. Hạn chế truy cập metadata từ container khác bằng firewall máy chủ và kiểm tra lại. Chỉ chạy ảnh tin cậy. DB và frontend ở mạng nội bộ. Gateway dùng socket và chỉ công bố 127.0.0.1:8443.

Qua SSM, kiểm tra cloud-init và chạy `bash scripts/lab25.sh check` tại thư mục dự án bằng tài khoản vận hành có quyền Docker. Xác minh /health và /ready qua HTTPS với CA cục bộ. Nếu cần mở giao diện, dùng AWS-StartPortForwardingSession chuyển cổng 8443 tới localhost:8443 và xác thực CA riêng trong hồ sơ thử. Stack tạo xong chưa chứng minh ứng dụng chạy được.

## R25.2 · Tệp gốc

Mặc định ngoài lab dùng disk, cần hệ thống tệp hỗ trợ hard link. Overlay AWS mặc định s3. Mô hình vẫn lưu trên đĩa. Bucket bật [Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html), mã hóa AES256 và yêu cầu TLS. Vai trò chỉ đọc, tạo và xóa đối tượng uploads/* trên bucket này. [Ghi có điều kiện](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html) tránh ghi đè. Không dùng khóa tĩnh.

Thử tải tệp mẫu, trích xuất, so SHA-256. POST /api/documents/{id}/download-link trả URL nội bộ dùng trong 60 giây, cần đăng nhập đúng tài khoản khi tải. Kiểm tra người khác bị 404, hết hạn bị 403. Không lưu URL có chữ ký vào log. Với DB trống phải kiểm tra ghi và đọc thực tế để xác nhận quyền bucket. Không chạy nhập dữ liệu demo trên S3.

## R25.3 · Đối soát và quay lại

Dùng bản sao DB và kho tệp đồng nhất, bucket thử riêng. Hoàn tất xóa đang chờ, đóng truy cập ghi, dừng worker và backend, giữ DB chạy. Trên máy lab tại thư mục dự án dùng Bash. Ví dụ chuyển từ DC_ORIGINAL_STORE=disk sang s3.

```bash
dc() {
  docker compose -p dc25 --env-file .env.production --env-file .env.lab \
    -f compose.production.yml -f compose.https.yml -f compose.aws.yml "$@"
}
dc stop backend
copy_files() {
  dc run --rm --no-deps backend python -m app.scripts.copy_originals "$@"
}
copy_files to-s3 --copy
copy_files to-s3
```

Nếu gián đoạn, chạy lại cùng lệnh. Công cụ chỉ tạo tệp thiếu và so từng SHA-256 theo DB. Dừng khi lệch, giữ nguyên nguồn và điều tra. Kiểm tra số verified bằng số tài liệu, lần chạy lại tạo 0 và ID giữ nguyên. Chỉ sau đó đặt DC_ORIGINAL_STORE=s3 trong .env.lab và chạy `bash scripts/lab25.sh start`. Kiểm tra trước khởi động đọc toàn bộ tệp còn hiệu lực, chỉ thích hợp cho lab nhỏ. Thử tải lại trước khi cho phép ghi.

Để quay lại khi đã có ghi mới, đóng ghi, dừng backend, chạy `copy_files to-disk --copy` rồi `copy_files to-disk` và đối soát như trên trước khi đặt disk và khởi động. Nếu nguồn hỏng, dùng bản sao đồng nhất đã kiểm chứng, đánh giá phần phát sinh trước khi khôi phục. Công cụ không xóa tệp dư hay tự đổi kho. Quản lý riêng thời hạn lưu bản sao.

## Dừng và thu dọn

Chạy `bash scripts/lab25.sh stop` để dừng dịch vụ, sau đó dừng EC2 và xác nhận trạng thái. Ổ đĩa, S3, snapshot và mạng vẫn có thể tính phí. Trước khi xóa stack cần duyệt lưu giữ và sao lưu vì ổ gốc có thể mất. Bucket được Retain nhưng policy TLS thuộc stack có thể bị gỡ, cần bảo đảm chính sách thay thế nếu giữ bucket. Kiểm kê và thu dọn tài nguyên riêng đã được duyệt, giữ nguyên hạ tầng dùng chung. Xác nhận cảnh báo thay thế và kiểm tra hóa đơn cuối.
