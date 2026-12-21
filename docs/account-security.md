# DocClassifier • Quản lý tài khoản và phiên đăng nhập

## Người dùng

Mở mục Đổi mật khẩu, nhập mật khẩu hiện tại và xác nhận mật khẩu mới. Yêu cầu từ 8 ký tự đến 72 byte UTF-8. Khi thay đổi thành công cần đăng nhập lại trên tất cả thiết bị.

Nếu quên mật khẩu, chọn Quên mật khẩu ở màn hình đăng nhập và nhập email. Liên hệ admin qua kênh riêng đã được xác minh. Chọn Tôi đã có mã nếu cần mở lại biểu mẫu. Mã có hiệu lực 15 phút và chỉ dùng một lần. Yêu cầu mới sau khi mã hết hạn. Chưa gửi email tự động.

## Quản trị viên

Chọn Người dùng để tìm theo email, xem trạng thái, khóa hoặc mở khóa tài khoản user. Khóa sẽ hủy các phiên và mã khôi phục. Mở khóa không khôi phục phiên cũ. Không khóa admin trên giao diện. Tài khoản kỹ thuật DEMO không nằm trong danh sách.

Yêu cầu khôi phục được ưu tiên trong danh sách. Trước khi bấm Cấp mã khôi phục, xác minh danh tính theo thông tin có sẵn từ nguồn độc lập. Chỉ chuyển mã qua kênh riêng đã xác nhận. Không ghi mã vào báo cáo hoặc nhật ký. Ẩn mã ngay sau khi chuyển. Cần admin khác xử lý yêu cầu của admin.

Chọn Nhật ký bảo mật để xem sự kiện tài khoản, thời gian, ID người thực hiện và đối tượng nếu có. Nhật ký không bao gồm toàn bộ thao tác tài liệu. Lịch sử kiểm duyệt và triển khai mô hình vẫn nằm ở các phân hệ tương ứng.

## Cấp quyền lần đầu

Không có admin mặc định. Đăng ký và xác minh chủ tài khoản trước khi cấp quyền. Thay email ví dụ bằng tài khoản đã được phê duyệt. Chạy đúng một lệnh cho môi trường tương ứng, sau đó đăng nhập lại.

~~~sh
docker compose exec backend python -m app.scripts.make_admin admin@example.org
docker compose --env-file .env.production -f compose.production.yml exec backend python -m app.scripts.make_admin admin@example.org
~~~

## Chính sách vận hành

- Năm lần xác thực sai trên cùng tài khoản trong cửa sổ 5 phút sẽ tạm giới hạn đến hết cửa sổ. Nginx Production giới hạn nhóm đăng nhập, đăng ký, yêu cầu và đặt lại mật khẩu ở 5 yêu cầu/giây theo địa chỉ kết nối, cho phép 20 yêu cầu vượt ngưỡng tức thời. Với overlay HTTPS, Nginx chỉ nhận địa chỉ khách do Caddy ghi qua Unix socket. Các máy dùng chung địa chỉ NAT vẫn có thể dùng chung hạn mức.
- Access token mặc định 60 phút. Cookie làm mới HttpOnly và SameSite Strict, giới hạn đường dẫn /api/auth/refresh, bật Secure với tên miền công khai. Mỗi lần làm mới sẽ thay giá trị cookie. Phiên tối đa 7 ngày. Phía máy chủ lưu mã băm của giá trị làm mới và mã đặt lại. Dùng HTTPS khi truy cập từ xa.
- Sao lưu trước khi chạy alembic upgrade head. Schema 0011 bổ sung cột ở users, bảng login_sessions và security_events. Token cũ cần đăng nhập lại. Dùng scripts/check_docker.py --running và scripts/check_production.py --running sau khi cập nhật. Khi quay lui, dừng ghi và thử trên bản sao. Hạ schema sẽ mất thông tin khóa, phiên và nhật ký mới. Không hạ khi đang phục vụ người dùng.
- Các phiên hết hạn được dọn khi tài khoản đăng nhập lại. Chưa có tác vụ tự xóa lịch sử. Hạn chế quyền đọc backup và xác định thời hạn lưu phù hợp trước khi dùng dữ liệu thật.
