# Sprint 38 · Hội thoại tài liệu

Cập nhật từ [Sprint 39](sprint39.md) bổ sung tổng hợp bằng LLM sau xác nhận riêng. Luồng cục bộ bên dưới vẫn dùng được khi không có khóa.

Mở **Tài liệu → Trợ lý → Hội thoại tài liệu**. Trợ lý dùng tìm kiếm, trích câu, đối chiếu văn bản và gợi ý nhãn cục bộ. Không cần khóa API. Chế độ này nhận một số mẫu câu tiếng Việt và câu hỏi tìm dẫn chứng, chưa hỗ trợ suy luận hội thoại tự do.

## R38.1 · Tìm và hỏi tiếp

1. Nhập “Tìm hợp đồng thuê nhà”. Kiểm tra tên tệp trong nhóm kết quả. Khi có hơn bốn tệp, thu hẹp cụm tìm.
2. Chọn các tệp muốn giữ. Hỏi “Tiền cọc là bao nhiêu?” rồi “Còn tiền thuê thì sao?”. Khi chưa chọn nguồn, câu hỏi đầu tiên tìm trong kho riêng. Những lượt tiếp theo chỉ xét các tệp đã chọn. Hãy tìm lại nếu muốn mở rộng phạm vi.
3. Chọn **Xem nguồn** để xem đoạn gốc và phần trước, sau. Tệp không có dẫn chứng phù hợp sẽ được báo riêng. Nếu nội dung thay đổi, hãy tìm lại.

Trình duyệt giữ tối đa sáu lượt trong bộ nhớ của bảng. Máy chủ chỉ nhận câu mới, bộ nhãn, mã và phiên bản nội dung của tối đa bốn tệp. Ngữ cảnh được giữ ở mức danh sách tài liệu. Không tự suy ra đại từ hoặc dữ kiện chưa nêu. Tìm mới, xóa hội thoại, đổi bộ nhãn, đóng bảng hoặc tải lại trang sẽ xóa lịch sử hiển thị. Kế hoạch đã tạo vẫn có lịch sử riêng.

## R38.2 · Tóm tắt và so sánh

- **Tóm tắt** lấy tối đa ba trích đoạn mỗi tệp, ưu tiên câu mở đầu, từ mới và số liệu.
- **So sánh** cần ít nhất hai tệp. Xem tối đa một câu có ở mọi tệp và hai câu khác ít nhất một tệp. Có thể nhập “So sánh tiền cọc” để lọc theo chủ đề.
- Mỗi tệp xét 24.000 ký tự đầu, chia đoạn tối đa 420 ký tự theo ranh giới trang đã biết. Câu dài có thể bị chia. So sánh dựa vào câu chữ sau chuẩn hóa khoảng trắng, Unicode và chữ hoa thường. Hai câu diễn đạt cùng nghĩa bằng từ khác có thể bị đánh dấu khác nhau. Không dùng kết quả để kết luận pháp lý.

## R38.3 · Đề xuất nhãn và thư mục

**Phân loại** dùng [gợi ý kết hợp](sprint36.md) trên từng tệp, tối đa ba nhãn mỗi tệp. Không tự bật đối chiếu lịch sử cá nhân. Có thể nhập “Gán nhãn Giáo dục” để chọn một nhãn đang hoạt động trong bộ hiện tại. Chỉ đề xuất thêm nhãn còn thiếu.

**Gợi ý quy tắc** dùng nhãn đã lưu để đề xuất chuyển vào thư mục cùng tên, bỏ qua tệp đã ở đúng đích. Mỗi lượt hiển thị tối đa 12 đề xuất. Chọn một đề xuất, bấm **Xem trước đề xuất**, kiểm tra tên tệp, nhãn và thư mục, chọn từng dòng, xác nhận rồi bấm **Thực hiện kế hoạch**. Quy tắc chỉ áp dụng cho lô này. Không tự chạy khi có tệp mới. Có thể [hoàn tác việc chuyển thư mục](sprint37.md) trong 15 phút từ khi tạo nháp. Gắn nhãn không có hoàn tác theo lô.

## R38.4 · API và kiểm thử

- POST /api/agent/conversation chỉ đọc. Cả User và Admin chỉ xem tài liệu riêng. Lệnh được nhận diện từ tin nhắn người dùng. Văn bản trích xuất chỉ dùng làm dữ liệu. Không gửi hội thoại ra dịch vụ AI bên ngoài.
- POST /api/answers/source kiểm tra lại chủ, phiên bản và vị trí trích dẫn.
- POST /api/plans/conversation kiểm tra bộ nhãn, nhãn hoạt động, phiên bản nội dung và điều kiện chuyển. Tạo bản nháp trong action_plans. Các bước xác nhận, thực thi và khóa hàng dùng [quy trình hiện có](plans.md). Không thay đổi schema.
- TC38 nằm trong backend/tests/test_answers.py và frontend/tests/conversation.spec.js. Kiểm tra chéo tài khoản, nguồn cũ, thiếu dẫn chứng, tệp chứa câu lệnh, so sánh theo chủ đề và trạng thái trước, sau khi thực hiện. Cần thử độc lập với hồ sơ có phép, PDF nhiều trang và OCR có lỗi trước khi đánh giá chất lượng thực tế.
