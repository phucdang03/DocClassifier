# Lịch sử thay đổi DocClassifier

## 1.0.0 — Đang chuẩn bị

Chưa gắn tag hay công bố bản phát hành. Phiên bản trong package.json là phiên bản gói frontend.

### Tính năng

- Nhập tài liệu TXT, PDF có văn bản và DOCX. Quản lý nhiều bộ nhãn, kiểm duyệt độc lập và tạo phiên bản dataset.
- Huấn luyện TF-IDF và hồi quy logistic đa nhãn, quản lý phiên bản mô hình, kích hoạt, quay lui, dự đoán, phản hồi và huấn luyện lại.
- Dashboard cho user và admin. Khóa tài khoản, khôi phục qua admin, làm mới phiên và nhật ký bảo mật.
- Cấu hình Docker Compose, Nginx, HTTPS qua Caddy, sao lưu và diễn tập khôi phục. Bộ mẫu tiếng Việt chỉ dùng cho DEMO.
- GitHub Actions kiểm tra mã nguồn, PostgreSQL, giao diện và môi trường triển khai tạm. Tạo gói ứng viên khi các kiểm tra đạt.

### Nâng cấp và giới hạn

- Dùng Alembic 0011. Sao lưu đồng bộ PostgreSQL và storage trước khi nâng. Các phiên trước 0011 phải đăng nhập lại.
- Từ 0010 chỉ còn user và admin. Tài khoản reviewer cũ chuyển về user.
- Cần nghiệm thu HTTPS và tải trên máy chủ đích, kiểm tra phục hồi và đánh giá dữ liệu nghiệp vụ trước khi công bố cho người dùng thật.
