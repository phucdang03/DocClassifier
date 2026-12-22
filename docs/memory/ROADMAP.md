# Kế hoạch sau Sprint 10.8

Các sprint sau là đề xuất. Mã R là yêu cầu, TC là ca thử tương ứng. Ưu tiên P0 trước thử nghiệm hoặc trước phát hành theo từng mốc, P1 theo phản hồi.

## S11 • Quyền riêng tư • P0

Đã triển khai trên nhánh sprint/11-privacy từ 0011 lên 0012. Xem [cách kiểm thử và nâng cấp](../privacy.md). Các tình huống dưới đây mô tả mốc trước khi sửa.

### R11.1 • Chỉ chủ kho đọc và ghi

Admin hiện có thể đọc và xóa tệp khác chủ.

TC11.1 • A tải hợp đồng. B và Admin gọi API chi tiết, nội dung, xóa và trích lại. A mở được. B và Admin nhận 404, tệp và nội dung không đổi.

### R11.2 • Cách ly dữ liệu dẫn xuất

Danh sách và hoạt động cho Admin thấy toàn kho.

TC11.2 • B và Admin truy vấn danh sách, lịch sử, dự đoán, thống kê và hàng chờ của A. Không trả tiêu đề, nội dung hay số đếm riêng của A. Đóng đường dẫn gián tiếp qua dataset cũ.

### R11.3 • Bảo toàn dữ liệu khi nâng cấp

Hai chuỗi 0007 khác nhau.

TC11.3 • Đối chiếu cấu trúc và thử nâng bản sao GitHub 0011 với bản sao Cloud 0007 riêng biệt. Bản GitHub giữ đủ tệp và lịch sử. Bản Cloud bị chặn trước ghi nếu chưa có chuyển đổi riêng.

## S12 • Lưu nhãn cá nhân • P0

Đã triển khai trên nhánh sprint/12-personal-labels với schema 0013. Xem [phạm vi và kiểm thử](../privacy.md).

### R12.1 • Lưu theo bộ

Phản hồi AI lưu riêng mặc định, chỉ chia sẻ khi chủ kho xác nhận.

TC12.1 • A nhận nhãn rồi sửa lại trong cùng bộ, mở lại trang. Nhãn mới có hiệu lực ngay, bộ khác giữ nguyên. Không phát sinh yêu cầu Admin duyệt.

### R12.2 • Giữ lịch sử

Bản gửi completed và approved tách biệt với nhãn cá nhân.

TC12.2 • Nâng bản sao chứa đủ trạng thái và sửa cùng lúc ở hai tab. Bảo toàn lịch sử, cho sửa bản cá nhân. Lần ghi với revision cũ trả 409.

### R12.3 • Đồng ý huấn luyện

Chủ kho có thể rút quyền cho từng tài liệu trong bộ nhãn đang chọn. Hệ thống đánh dấu phiên bản chịu ảnh hưởng và chặn sử dụng mô hình liên quan.

TC12.3 • Tạo phiên bản dữ liệu trước, sau khi đồng ý và sau khi rút quyền. Chỉ bản được phép và đạt kiểm tra chất lượng mới vào lần dựng mới. Đánh dấu phiên bản chịu ảnh hưởng khi rút.

## S13 • Bộ nhãn riêng • P0

Đã triển khai trên sprint/13-personal-sets với schema 0014. Xem [quyền và kiểm thử](../privacy.md). Các mô tả vấn đề dưới đây ghi nhận trạng thái trước S13.

### R13.1 • Tạo bộ và nhãn

Danh mục hiện do Admin quản lý.

TC13.1 • A và B cùng tạo bộ Công việc, thêm nhãn Hợp đồng. Hai bộ độc lập. Trùng tên chuẩn hóa trong cùng bộ được báo rõ.

### R13.2 • Sửa và lưu trữ

Quyền thao tác nhãn đang ở cấp hệ thống.

TC13.2 • A đổi tên, ẩn rồi phục hồi nhãn. B thử sửa nhãn của A. B bị từ chối. Nhãn đã gán không mất và lịch sử giữ tên cũ.

### R13.3 • Phân biệt nhãn chung

Một lần xóa cưỡng bức có thể ảnh hưởng nhiều người.

TC13.3 • Admin ngừng sử dụng nhãn chung đang được gán. Ngừng gán mới, giữ liên kết cũ. Admin không thấy tên tài liệu riêng.

## S14 • Gợi ý khi chưa có mô hình • P0

Đã triển khai R14.1–3 trên sprint/14-discovery. Xem [hướng dẫn và phép đo TF-IDF, E5](../discovery.md). Các vấn đề bên dưới mô tả mốc trước S14.

### R14.1 • Khám phá từ nội dung

Chưa có mô hình hoạt động trả 404.

TC14.1 • Tài khoản mới tải hợp đồng có chữ và chọn Khám phá. Hiện tối đa ba cụm từ kèm đoạn nguồn hoặc thông báo thiếu bằng chứng. Không tự tạo nhãn.

### R14.2 • Xếp hạng nhãn có sẵn

Mô hình chỉ biết nhãn đã học.

TC14.2 • Chọn bộ có mô tả nhưng chưa huấn luyện. So TF-IDF và E5 trên cùng tài liệu. Chỉ trả nhãn thuộc bộ đã chọn. Ghi độ phủ, tỷ lệ đúng top 3, RAM và thời gian CPU.

### R14.3 • Kiểm soát gợi ý

Gợi ý và phản hồi gắn với mô hình hiện hành.

TC14.3 • Sửa một gợi ý, từ chối phần còn lại và đổi phiên bản văn bản. Chỉ nhãn đã xác nhận được lưu. Gợi ý cũ không được áp vào nội dung mới.

## S15 • Tìm kiếm và thư viện • P0

Đã triển khai trên sprint/15-search-library, Alembic 0015. Xem [thư viện](../library.md). Các khoảng trống dưới đây ghi nhận trạng thái trước S15.

### R15.1 • Tìm toàn văn

Tìm kiếm chỉ xét tên tệp.

TC15.1 • Tải A.pdf có cụm Hợp đồng thuê nhà trong phần chữ. Tìm hop dong. Kết quả hiện đúng tệp và đoạn trích. Không trả dữ liệu khác chủ.

### R15.2 • Lọc nhiều nhãn

API lọc một label_id.

TC15.2 • Tạo ba tệp mang X, Y và cả X lẫn Y. Thử hai chế độ lọc. Khớp tất cả trả một tệp, khớp bất kỳ trả ba tệp, không lặp qua các trang.

### R15.3 • Đổi tên và sắp xếp

Chưa có thư mục cá nhân.

TC15.3 • Đổi tên rồi chuyển tệp vào thư mục, đánh dấu yêu thích. Mã tệp và liên kết nhãn giữ nguyên. Tìm lại được theo tên mới sau đăng nhập.

## S16 • Vòng đời tài liệu • P1

Triển khai trên sprint/16-document-lifecycle với PDF.js và kho tệp riêng. Xem [chi tiết](../lifecycle.md). Các khoảng trống dưới đây ghi nhận trạng thái trước S16.

### R16.1 • Đọc và tải bản gốc

Đã xem được phần chữ.

TC16.1 • A mở PDF và tải lại bản gốc. B thử cùng URL. Mã băm trùng tệp đã tải lên. B không truy cập được.

### R16.2 • Thùng rác

Xóa hiện xóa bản ghi và tệp sau commit.

TC16.2 • Xóa mềm rồi khôi phục cả khi thư mục cũ đã mất. Tệp ẩn khỏi tìm kiếm và tác vụ mới. Khôi phục đúng nhãn và có nơi lưu hợp lệ.

### R16.3 • Quy định xóa hẳn

Dataset tham chiếu có thể làm xóa trả 409.

TC16.3 • Yêu cầu xóa tệp đã đóng góp dữ liệu và kiểm tra các bản sao. Hiện rõ phần bị giữ, lý do và thời hạn. Không báo xóa xong khi còn dữ liệu cần xử lý.

## S17 • Tác vụ và OCR • P1

Cần S16. Dự kiến dùng Worker Python và Tesseract vie.

### R17.1 • Hàng đợi bền vững

Trích xuất trong BackgroundTasks, huấn luyện trong yêu cầu.

TC17.1 • Ngắt worker giữa chừng rồi chạy lại một tác vụ hai lần. Chỉ một kết quả có hiệu lực cho cùng tệp, phiên bản và cấu hình. Có giới hạn thử lại.

### R17.2 • Nhập theo lô

Giao diện tải một tệp.

TC17.2 • Nhập đồng thời tệp hợp lệ, trùng, lỗi và bị hủy. Mỗi tệp có trạng thái riêng. Thử lại không nhân đôi tệp hoặc nhãn.

### R17.3 • Nhận dạng trang scan

PDF cần lớp chữ.

TC17.3 • Dùng PDF có cả trang chữ và trang scan tiếng Việt. Chỉ OCR trang thiếu chữ. Đo lỗi ký tự theo chất lượng trang và cho sửa thủ công.

## S18 • Nghiệm thu phát hành • P0

Đã bổ sung công cụ và [biên bản kỹ thuật](../acceptance.md). Còn nghiệm thu máy đích và thử người dùng. Không tự phát hành.

### R18.1 • Kiểm tra máy chủ đích

CI dùng staging tạm.

TC18.1 • Xác minh DNS, chứng chỉ HTTPS, proxy, phiên đăng nhập và tải trên máy đích. Lưu bằng chứng health, ready và báo cáo p95. Chặn phát hành nếu lỗi quyền hoặc HTTPS.

### R18.2 • Diễn tập phục hồi

Đã có script sao lưu và diễn tập.

TC18.2 • Khôi phục DB, storage và mô hình cùng mốc trên môi trường sạch. Mở được tệp mẫu, đúng nhãn, dự đoán hoạt động. Ghi thời gian phục hồi và lượng dữ liệu mất.

### R18.3 • Thử nghiệm người dùng

Bộ demo chưa đại diện tài liệu thực tế.

TC18.3 • 5 người tự tải tệp, xác nhận nhãn và tìm lại. Đánh giá riêng 30–50 tệp có phép. Mục tiêu đề xuất ít nhất 4/5 người hoàn thành. Báo số tệp đúng top 3, không gợi ý và lỗi theo loại.
