# Sprint 37 · Sắp xếp thông minh

Mở **Tài liệu → Sắp xếp thông minh**. Chỉ chủ tài liệu xem được phân tích, kể cả khi tài khoản khác là Admin. Hệ thống tính lại khi mở bảng hoặc bấm **Phân tích lại**. Không tải nội dung lên dịch vụ bên ngoài.

## R37.1 · Nhóm và tệp có thể trùng

So sánh tối đa 80 tài liệu đã trích xuất gần nhất, mỗi tệp tối đa 6.000 ký tự đầu. TF-IDF dùng từ và cặp từ, bỏ từ phổ biến. Tệp có nhiều láng giềng nhất được chọn trước. Mỗi nhóm gồm một tệp đại diện và tối đa chín tệp có cosine từ 0,32 với tệp đó. Các thành viên khác trong nhóm có thể ít giống nhau.

Tối đa 20 cặp từ 0,82 được đưa vào danh sách đối chiếu. Chỉ đánh dấu trùng văn bản khi toàn bộ nội dung nằm trong giới hạn và giống nhau sau chuẩn hóa Unicode, chữ hoa thường và khoảng trắng. Tệp dài có cùng phần đầu vẫn cần kiểm tra. Tên tệp dẫn đến trang chi tiết. Không tự xóa hoặc thay thế tệp.

## R37.2 · Nhãn và thư mục thông minh

Chọn một trong 30 nhãn đang dùng nhiều nhất để lọc cả thư viện theo nhãn đó. Bộ lọc cập nhật theo nhãn đã lưu, không nhân bản tài liệu. Một tài liệu có thể xuất hiện trong nhiều thư mục thông minh.

Tối đa 10 cặp từ 100 nhãn hoạt động đầu tiên trong bộ đang chọn được gợi ý khi tên gần giống sau bỏ dấu, đổi thứ tự từ hoặc có điểm SequenceMatcher từ 0,86 với tên dài ít nhất 5 ký tự. Nếu E5 cục bộ sẵn sàng, hệ thống cũng xét tương đồng tên từ 0,94. Ngưỡng mang tính thử nghiệm. Chỉ đề xuất, không gộp nhãn hay sửa dữ liệu huấn luyện.

## R37.3 · Chuyển thư mục và hoàn tác

1. Chọn nhóm hoặc chọn tối đa 10 tệp, nhập thư mục đích và bấm **Xem trước chuyển thư mục**. Kiểm tra tên và thư mục trước, sau. Tệp đã ở đích không cần chuyển.
2. Chọn các dòng cần áp dụng, xác nhận rồi bấm **Thực hiện kế hoạch**. Các tệp được kiểm tra lại theo [cơ chế kế hoạch](plans.md). Chỉ cập nhật trường thư mục.
3. Trong 15 phút từ lúc tạo bản nháp, bấm **Hoàn tác chuyển thư mục** trên kết quả hoặc trong **Lịch sử kế hoạch**. Áp dụng cho toàn bộ tệp đã chuyển thành công của lô này. Nếu một tệp không còn truy cập được, chưa trích xuất xong hoặc đang ở thư mục khác đích, hệ thống từ chối cả lần hoàn tác. So sánh theo thư mục hiện tại, không phát hiện được tệp từng chuyển đi rồi quay lại cùng đích.
4. Kế hoạch cũ và kế hoạch gắn nhãn ở Trợ lý không có nút hoàn tác. Không thể chạy lại kế hoạch đã hoàn tác. Hạn thực hiện không phải hạn xóa lịch sử. Tên thư mục cũ và mới được giữ trong action_plans. Không có migration mới.

## R37.4 · Chất lượng dự đoán

Thống kê tối đa 100 lần phản hồi ML gần nhất trong bộ nhãn, bỏ tài liệu ở thùng rác. Đếm lượt sửa và liệt kê tối đa 10 nhãn thêm hoặc bỏ thường xuyên nhất. Một tài liệu có thể có nhiều lượt. Số liệu phụ thuộc người gửi phản hồi, không đại diện cho độ chính xác trên toàn thư viện. Chưa tính thao tác gắn nhãn thủ công hoặc gợi ý kết hợp S36.

## API và kiểm tra

- GET /api/documents/organization/{sid} trả nhóm, cặp trùng, thư mục, cặp nhãn và thống kê. Không trả văn bản trích xuất.
- POST /api/plans/organize nhận label_set_id, document_ids và folder. Dùng confirm và execute hiện có. POST /api/plans/{pid}/undo kiểm tra chủ, version, key và hạn, khóa hàng theo thứ tự ID, ghi hoàn tác trong một giao dịch.
- TC37 trong tests/test_plans.py, tests/test_feedback.py và frontend/tests/organization.spec.js kiểm tra phân quyền, giới hạn, xung đột, thời hạn, tải lại trang và lọc theo nhãn. Cần thử ngưỡng nhóm và cặp nhãn trên tài liệu nghiệp vụ có phép.
