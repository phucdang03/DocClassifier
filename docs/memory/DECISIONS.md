# Quyết định
- Giữ tên DocClassifier theo GitHub. Sau 0010 chỉ có user và admin. Guest là trạng thái chưa đăng nhập.
- Dùng chuỗi Alembic của GitHub. 0007 tạo deployment_events. ZIP Cloud cũ dùng cùng mã cho cấu trúc khác. Không dùng stamp để giả lập nâng cấp.
- S11 giới hạn mọi kho theo owner_id. Admin duyệt trên /api/reviews và chỉ nhận văn bản, nhãn, mã và revision đã chia sẻ. Chủ kho được mở lại bản khóa.
- 0012 yêu cầu xác nhận chia sẻ ở mỗi lần gửi thủ công hoặc phản hồi. Đối chiếu dấu kiểm tra văn bản trước khi đọc, duyệt và dựng dataset. Nguồn cũ không tự nhận quyền. Giữ các bản chụp và mô hình để truy xuất nội bộ có kiểm soát.
- Lưu đề xuất riêng, lịch sử đồng ý, rút quyền và xử lý các bản đã phát sinh thuộc S12.
- Giữ TF-IDF và Logistic Regression làm đối chứng. Chỉ thay sau đánh giá độc lập trên tài liệu có phép.
