# Điểm cần theo dõi
- Sau nâng cấp 0012, mô hình cũ có thể vẫn mang trạng thái active nhưng không phục vụ dự đoán do nguồn chưa được xác minh. Cần chuẩn bị mô hình mới theo docs/privacy.md.
- Việc duyệt cho phép đọc toàn văn bản gửi, kể cả thông tin định danh trong văn bản. Chưa tự che nội dung nhạy cảm.
- R12.1–3 • Phản hồi tự chuyển sang chờ duyệt, khóa chỉnh sửa. Không bỏ kiểm tra approved đơn lẻ vì có thể đưa nhãn cá nhân vào huấn luyện.
- R14.1 • Không có mô hình active thì dự đoán chưa phục vụ được tài khoản mới.
- docs/testing.md có số liệu từ mốc cũ. Tra đúng commit và CI trước khi dùng số liệu.
- Dữ liệu Desktop chưa push không thuộc bản đánh giá này.
