# Tìm kiếm và thư viện cá nhân

## Tìm lại hợp đồng

1. Trong **Tài liệu**, tải PDF có lớp chữ, DOCX hoặc TXT. Khi đã trích xuất, nhập “hop dong” rồi nhấn Enter. Kết quả có thể khớp tên hiển thị hoặc nội dung. Chỉ kết quả khớp nội dung có đoạn trích. Kiểm tra đoạn gốc có dấu, ví dụ “Hợp đồng thuê nhà”.
2. Chọn bộ nhãn ở đầu trang, mở **Lọc theo nhãn** và chọn nhiều nhãn. Chế độ **Khớp bất kỳ** lấy tài liệu có ít nhất một nhãn. **Khớp tất cả** yêu cầu đủ nhãn đã chọn. Kết hợp với trạng thái, thư mục hoặc yêu thích. Chọn **Xóa bộ lọc** để xem lại toàn bộ.
3. Nhấn bút chì trong hàng tài liệu. Sửa tên hiển thị, nhập tên thư mục mới hoặc chọn tên có sẵn rồi đánh dấu yêu thích và lưu. Bỏ trống thư mục để chuyển ra ngoài. Thư mục một cấp chỉ xuất hiện khi có tệp. Đổi tên hiển thị không thay đổi định dạng, tệp lưu trữ, mã tài liệu hay liên kết nhãn.

## API

- GET /api/documents?search=hop%20dong&label_id=1&label_id=2&label_mode=all nhận tối đa 100 giá trị label_id, loại trùng, mặc định any. Bộ lọc label_id đơn cũ vẫn dùng được. Lọc trước khi phân trang, sắp theo thời gian tạo rồi mã giảm dần. Offset ổn định khi dữ liệu không đổi.
- GET /api/documents/folders trả các tên thư mục của chủ tài khoản. Lọc bằng folder và favorite=true. Truyền folder rỗng để lấy tài liệu chưa xếp.
- PATCH /api/documents/{id} nhận các trường filename, folder và favorite. Gửi folder bằng null để chuyển ra ngoài. Chỉ chủ tài liệu được sửa, kể cả khi có Admin đang duyệt bản gửi.
- Tên tệp tối đa 255 ký tự, tên thư mục tối đa 100. Từ khóa tối đa 255 ký tự. Tìm theo cụm liên tiếp, chuẩn hóa NFC, khoảng trắng và dấu tiếng Việt. Dấu % và _ được hiểu theo nghĩa đen. Tìm trên văn bản đã trích xuất, kể cả kết quả OCR. Đoạn trích dài tối đa độ dài cụm đã chuẩn hóa cộng 110 ký tự.

## Nâng cấp và giới hạn

Sao lưu đồng bộ DB và storage. Thử trên bản sao riêng theo [README](../README.md#nâng-cấp-lên-schema-0017). Kiểm tra alembic current đạt 0017 và alembic check không có sai khác. Tệp cũ chưa có thư mục và chưa được đánh dấu. Downgrade bị chặn khi có thư mục hoặc yêu thích để tránh mất thông tin. Khi cần khôi phục, dùng bản sao nhất quán và đối chiếu các lần rút quyền.

PostgreSQL UTF-8 dùng normalize, regexp_replace, translate và strpos. SQLite thử nghiệm dùng hàm tương ứng. Không cần cài extension. Tìm cụm từ phải quét nội dung phù hợp với bộ lọc. Đo thời gian trên kho đại diện trước khi cân nhắc chỉ mục pg_trgm. Không lưu thêm bản sao văn bản chuẩn hóa.
