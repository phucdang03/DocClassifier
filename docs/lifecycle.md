# Bản gốc và thùng rác

## Đọc và tải bản gốc

Chủ tài liệu mở chi tiết và chọn **Đọc PDF** để chuyển trang trong PDF.js hoặc **Tải bản gốc** cho PDF, TXT và DOCX. API dùng phiên đăng nhập, đối chiếu SHA-256 trước khi trả dữ liệu và yêu cầu không lưu cache. Bản PDF được vẽ từng trang trong trình duyệt. Với tệp mã hóa hoặc lỗi hiển thị, tải bản gốc để mở bằng phần mềm thích hợp. Xem [OCR khi nhập PDF](jobs.md).

## Chuyển vào thùng rác và khôi phục

- Chọn biểu tượng thùng rác trong chi tiết. DELETE /api/documents/{id} trả 204. Tệp gốc, nội dung, dự đoán, nhãn và lịch sử vẫn còn. Chưa có thời hạn tự xóa. Tải trùng nội dung khi còn trong thùng rác trả 409.
- Danh sách thông thường, thống kê, tìm kiếm, hàng đợi duyệt và tạo dataset mới bỏ qua tài liệu trong thùng rác. Trích xuất đang chạy mất quyền ghi. Sau khôi phục, chọn trích xuất lại nếu cần. Huấn luyện mới từ phiên bản có tệp đang trong thùng rác bị chặn.
- Chọn **Tài liệu → Thùng rác → Khôi phục**. Giữ mã, nhãn và yêu thích. Nếu không còn thư mục cùng tên trong kho đang dùng của chủ tài liệu, tệp trở về mục chưa xếp thư mục.
- Chuyển vào thùng rác không rút quyền chia sẻ. Bản chụp cũ và mô hình đã có không bị tự động thu hồi. Để rút quyền, khôi phục tệp và thực hiện [rút quyền](privacy.md) theo từng bộ nhãn.

## Kiểm tra trước khi xóa hẳn

Chọn **Xóa hẳn** để xem số lần đóng góp, phiên bản dữ liệu và mô hình liên quan. Máy chủ kiểm tra lại khi xác nhận. Quyền Admin không cho phép thao tác trên kho người khác.

| Tình huống | Xử lý |
|---|---|
| Còn tham chiếu, kể cả nháp hoặc phiên bản bị cách ly | Trả 409 và giữ bản gốc, nội dung, lịch sử và các bản chụp để đối chiếu. Chưa có ngày xóa. Không tự xóa mô hình. |
| Không còn tham chiếu | Chỉ sau xác nhận riêng, xóa tệp và dữ liệu trực tuyến của tài liệu. Không xóa định nghĩa nhãn trong danh mục. Không thể khôi phục từ thùng rác. |
| Gián đoạn sau xác nhận | Trạng thái chưa xóa xong chặn khôi phục. Kiểm tra ổ đĩa và quyền kho lưu trữ, sau đó chọn **Kiểm tra lại → Thử xóa lại**. |
| Bản sao lưu, bản đã xuất hoặc bản tải xuống | Ứng dụng không kiểm kê hay tự xóa các bản ngoài kho đang chạy. Chưa có ngày xóa. Không cam kết đã xóa mọi bản sao. |

## Vận hành

Sao lưu đồng bộ DB, storage và cấu hình, thử nâng trên bản sao theo [README](../README.md#nâng-cấp-lên-schema-0019). 0016 thêm trashed_at và purge_pending, không di chuyển tệp cũ. Kiểm tra alembic current và alembic check. Không hạ khi thùng rác còn dữ liệu. Khôi phục bản sao cũ có thể làm xuất hiện lại dữ liệu đã xóa. Đối chiếu các lần xóa, rút quyền và tệp đang chờ xử lý trước khi cho phép truy cập lại.
