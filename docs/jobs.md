# Tác vụ nền và OCR tiếng Việt

## Nhập tài liệu

Chọn nhiều tệp, bỏ từng dòng bằng Hủy rồi bấm Tải lên. Cửa sổ theo dõi tối đa ba tệp cùng lúc. Đóng cửa sổ sẽ bỏ phần chưa gửi. Tìm lại tài liệu đã nhận trong thư viện. Khi lô hoàn tất, thử lại từng dòng lỗi hoặc đã hủy. Dòng trùng không tạo tài liệu mới.

GET /api/documents/{id} trả trạng thái. POST thêm /cancel thu hồi quyền ghi khi việc chưa xong, trả trạng thái failed với lý do Đã hủy. Nếu xử lý đã xong trước yêu cầu hủy, kết quả được giữ. POST thêm /reextract để thử lại trên cùng tài liệu.

## Đọc bản scan

PDF giữ văn bản có sẵn. Poppler và Tesseract với gói vie xử lý trang thiếu chữ. Đối chiếu các trang OCR với PDF gốc trước khi dùng. Mở Sửa văn bản OCR, kiểm tra toàn văn và lưu. PATCH /api/documents/{id}/content nhận text và expected_revision từ metadata.text_revision. Nếu bản đã thay đổi, tải lại trước khi sửa. Giữ nguyên PDF gốc. Không sửa khi còn ràng buộc dữ liệu huấn luyện. Đây là OCR cho PDF, chưa nhận tệp ảnh rời.

## Vận hành

Sao lưu đồng bộ, dựng lại image backend và thử alembic upgrade head, current và check trên bản sao. Mốc cần đạt là 0020. Chạy ngoài Docker cần pdftoppm và tesseract với vie trên PATH. Không bật INLINE_EXTRACTION trong môi trường vận hành. Hai vòng xử lý trong mỗi tiến trình API nhận việc từ documents và training_jobs. Không có tiến trình worker độc lập. Dừng toàn bộ API sẽ tạm dừng hàng đợi.

EXTRACTION_TIMEOUT_SECONDS mặc định 1800, áp dụng cả huấn luyện. Chọn lớn hơn thời gian xử lý dài nhất dự kiến. Sau gián đoạn, lượt quá hạn có thể được nhận lại. Token cũ mất quyền công bố khi bị thu hồi. Tối đa ba lượt tự động. Việc hủy không buộc tiến trình tính toán dừng ngay.

Admin gửi POST thêm /jobs sau đường dẫn train hoặc retrain, nhận 202, tra GET /api/training-jobs/{id}. Gửi lại cùng nguồn và cấu hình sẽ dùng lại tác vụ, kể cả khi đã xong. Sau lỗi cuối cùng, gửi lại để bắt đầu đợt thử mới. Thay đổi tập đóng góp khi huấn luyện lại có thể tạo khóa mới. API đồng bộ cũ vẫn hoạt động và không dùng khóa hàng đợi. Không kích hoạt mô hình tự động.

Không hạ schema khi còn lịch sử huấn luyện hoặc công việc mới chưa hoàn tất. Nếu cần, phục hồi đồng bộ trên máy riêng và đối chiếu các lần rút quyền, xóa và sửa nội dung.
