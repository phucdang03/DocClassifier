# Sprint 39 · Tổng hợp nhiều nguồn có xác nhận

Mở **Tài liệu → Trợ lý → Hội thoại tài liệu**. Thử “Tìm hợp đồng thuê nhà”, sau đó “Bạn có thể cho tôi biết khoản đặt cọc là bao nhiêu?” hoặc “So sánh tiền cọc”. Kết quả cục bộ vẫn dùng được khi tắt LLM.

## R39.1 · Tìm dẫn chứng

Với câu hỏi tự do, trợ lý bỏ một số cụm mở đầu và chuẩn hóa cách gọi tiền cọc, đáo hạn và học phí. Nhánh E5 mã hóa câu gốc có dấu một lần mỗi lượt, dùng lại vector khi hỏi tiếp trên tối đa bốn tệp. Với chỉ mục hợp lệ, xếp hạng kết hợp TF-IDF và cosine theo cơ chế tìm kiếm hiện có. Vẫn tìm từ khóa trong tệp chưa có chỉ mục. Không có bộ mã hóa, lỗi mã hóa hoặc vượt ngưỡng quét 5.000 đoạn thì dùng nhánh từ khóa. Kiểm tra bằng chứng theo câu vẫn áp dụng nên có thể bỏ sót từ đồng nghĩa.

Tóm tắt và so sánh dùng các trích đoạn theo [giới hạn Sprint 38](sprint38.md). Việc phân loại, lập kế hoạch và thực hiện thay đổi vẫn tách khỏi tính năng tổng hợp.

## R39.2 · Dữ liệu và chi phí

1. Cấu hình máy chủ theo [hướng dẫn LLM](analysis.md). Cần bật LLM_ENABLED, có khóa hợp lệ, đơn giá đầu vào, đầu ra và cả hai hạn mức ngày. Không đưa khóa vào mã nguồn hoặc trình duyệt.
2. Khi có nguồn phù hợp, mở **Xem trước khi nhờ AI tổng hợp**. Kiểm tra nhà cung cấp, mô hình, dự trù, thời hạn, câu hỏi và từng trích đoạn. Nếu muốn bỏ một tệp, bỏ chọn rồi hỏi lại để có báo giá mới.
3. Chỉ khi bấm **Đồng ý gửi và tổng hợp**, máy chủ mới gửi câu hỏi hiện tại và tối đa 12 đoạn được đánh số kèm số thứ tự tệp tới OpenAI. Không đính kèm tệp gốc, tên tệp, ID tài khoản hoặc các lượt trước. Câu hỏi và đoạn trích vẫn có thể chứa thông tin nhạy cảm. Chỉ gửi khi có quyền.
4. POST /api/agent/conversation kiểm tra lại chủ, phiên bản, câu hỏi, báo giá và bằng chứng. Xác nhận dùng một lần, hết hạn sau 5 phút. Hạn mức ngày UTC dùng chung với phân tích và hỏi đáp. Chi phí dự trù theo byte UTF-8, phần đệm và tối đa 1.024 token đầu ra. Lượt đã đặt ngân sách có thể vẫn bị tính vào hạn mức khi nhà cung cấp lỗi. Đây không phải hóa đơn.

## R39.3 · Kiểm tra đầu ra

Mô hình chỉ chọn tối đa sáu chỉ số trích dẫn và nhóm theo số tiền, thời gian, nghĩa vụ hoặc nội dung khác. Máy chủ lấy nguyên văn từ nguồn đã kiểm tra, chặn trường thừa, chỉ số ngoài danh sách hoặc trùng, kiểm tra lại phiên bản sau cuộc gọi. Bấm **Đối chiếu** để xem văn cảnh. Mô hình có thể chọn sai chủ đề hoặc thiếu đoạn quan trọng. Không tự sinh kết luận, tính toán hay thực hiện lệnh từ văn bản. Khi không đủ căn cứ, kết quả tổng hợp có thể trống.

## R39.4 · Kiểm thử hồi quy

Từ backend chạy `python -m pytest -qs tests/test_rag39.py`. Đặt RAG39_E5_DIR trỏ tới thư mục có mô hình E5 đã kiểm tra và cài phụ thuộc ONNX để chạy thêm nhánh hybrid. Dùng 6 tệp tiếng Việt giả lập, 1 tệp tài khoản khác, 12 câu hỏi có đáp án và 4 câu thiếu dữ kiện. Mỗi trích dẫn phải khớp vị trí trong văn bản và chứa dữ kiện dự kiến của tệp tương ứng.

| Cấu hình | Đúng tập tệp | Trích đúng dữ kiện | Tệp thừa | Tệp thiếu | Không trả lời đúng lúc |
|---|---:|---:|---:|---:|---:|
| Từ khóa với câu gốc | 13/16 | 13/17 | 1 | 4 | 4/4 |
| Từ khóa với câu chuẩn hóa | 16/16 | 17/17 | 0 | 0 | 4/4 |
| Chuẩn hóa và chỉ mục E5 thật | 16/16 | 17/17 | 0 | 0 | 4/4 |

Đây là tập nhỏ thiết kế để kiểm tra các mẫu đã hỗ trợ. Không có chênh lệch giữa hai cấu hình mới. Kết quả không đo khả năng chọn nhóm của LLM hoặc độ chính xác trên hồ sơ doanh nghiệp. tests/test_answers.py và frontend/tests/conversation.spec.js dùng nhà cung cấp giả lập để kiểm tra xác nhận, chi phí và kết quả. Chưa gọi API trả phí. Cần đánh giá độc lập trên tập có phép, gồm cả câu hỏi nhập nhằng và OCR lỗi.
