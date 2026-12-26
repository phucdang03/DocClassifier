# Hỏi đáp có nguồn • Sprint 22

## Cách dùng

1. Vào **Tài liệu → Hỏi đáp** để hỏi trên kho cá nhân. Để giới hạn trong một tệp, mở tệp đã trích xuất và chọn tab **Hỏi đáp**.
2. Nhập “Tiền cọc là bao nhiêu?” hoặc chọn mẫu. Mỗi câu trích nguyên văn có nút **Mở nguồn**. PDF có ánh xạ trang sẽ mở tại trang chứa câu. Với TXT, DOCX và PDF thiếu ánh xạ, hộp thoại tô sáng câu trong văn cảnh.
3. Nếu thiếu căn cứ, thử từ khóa cụ thể hơn hoặc mở riêng tài liệu. Nguồn đã đổi phiên bản, bị ẩn hoặc mất quyền sẽ không mở được từ câu trả lời cũ. Hãy hỏi lại.
4. Với câu hỏi “Hợp đồng nào hết hạn tháng tới?”, hệ thống hiển thị danh sách theo ngày đã xác nhận và số hợp đồng chưa rõ ngày. Kiểm tra múi giờ bên cạnh kết quả.

## Hai cách lấy bằng chứng

**Hỏi nội dung.** Máy chủ lọc theo tài khoản, trạng thái trích xuất, thùng rác và tệp được chọn. [E5](semantic.md) nếu được bật sẽ ưu tiên các đoạn gần nghĩa, kết hợp với tìm từ khóa trên văn bản. Khi thiếu chỉ mục vẫn có thể tìm theo từ khóa. Hệ thống xét tối đa 40 tệp ứng viên và trả tối đa 4 câu, mỗi tệp một câu. Kết quả là trích dẫn nguyên văn. Từ khóa trùng có thể dẫn đến câu không phù hợp, cách diễn đạt quá khác có thể bị bỏ sót. Không dùng danh sách này như kết quả thống kê toàn kho.

**Hạn tháng tới.** Truy vấn SQL riêng xét toàn bộ phạm vi đã trích xuất. Dùng loại văn bản đã xác nhận, nếu thiếu thì nhận diện từ “hợp đồng” hoặc “contract” ở tên tệp hoặc 500 ký tự đầu. Đây là quy tắc gần đúng. Cần chọn ngày hết hạn ở tab [Phân tích](analysis.md) và lưu để được tính. Hệ thống đối chiếu phiên bản và dẫn chứng, bỏ ngày ký hoặc ngày chưa xác nhận. Khoảng ngày tính từ đầu tháng kế tiếp đến trước đầu tháng sau đó theo múi giờ IANA của trình duyệt. Không gọi LLM cho truy vấn này. Chưa hỗ trợ suy ra thời hạn từ ngày ký, lọc theo giá trị hợp đồng hay diễn giải mọi khoảng ngày tự do.

## Quyền và chi phí

Hỏi đáp mặc định chạy cục bộ. Khi đã bật cấu hình LLM của Sprint 20, người dùng có thể mở **Nhờ AI chọn lại dẫn chứng**, xem giá dự trù và xác nhận gửi câu hỏi cùng những đoạn đang hiển thị. Không gửi tên tệp hoặc mã tài khoản trong siêu dữ liệu. Đoạn được chọn vẫn có thể chứa thông tin riêng tư. Mỗi xác nhận có hiệu lực 5 phút, dùng một lần, gắn với chủ, câu hỏi, phạm vi, nguồn, phiên bản, mô hình và giá. Dùng chung ngân sách UTC, giới hạn lượt và timeout với Phân tích.

Đầu ra mô hình chỉ được chọn câu có thật từ các đoạn đã gửi. Máy chủ loại chỉ số sai, câu không khớp và bằng chứng không đáp ứng điều kiện. Không có công cụ ghi dữ liệu trong luồng hỏi đáp. Không lưu lịch sử trò chuyện. Các lượt gọi bên ngoài vẫn tạo bản ghi giữ ngân sách như Sprint 20.

## API và kiểm thử

- POST /api/answers nhận question, tùy chọn document_id và timezone. Ví dụ dưới đây tra cứu trong toàn kho cá nhân.
- Trả answer, citations và missing_evidence. Các nguồn có document_id, text_revision, start, end, quote, page và filename. Khoảng ký tự Unicode bắt đầu từ 0 và không gồm end. Khi có preview, gửi lại câu hỏi và phạm vi với approval chứa expires, nonce, token và consent=true sau khi người dùng xác nhận.
- POST /api/answers/source nhận document_id, text_revision, start và end. Kiểm tra quyền và phiên bản mới nhất. Trả 404 nếu nguồn không còn truy cập được hoặc 409 nếu nội dung thay đổi.

```json
{"question":"Hợp đồng nào hết hạn tháng tới?","timezone":"Asia/Ho_Chi_Minh"}
```

| Ca | Bằng chứng tự động |
|---|---|
| TC22.1 | tests/answers.spec.js mở trang 2 của PDF, kiểm tra phần tô sáng TXT và chọn dẫn chứng qua bộ giả lập |
| TC22.2 | tests/test_answers.py kiểm tra khác chủ, thùng rác, OCR thay đổi, chỉ dẫn trong tệp, thiếu căn cứ, nguồn bịa, đổi phạm vi và gửi lặp |
| TC22.3 | tests/test_answers.py kiểm tra giao năm ở hai múi giờ, ranh giới tháng, thiếu ngày và phiên bản cũ |

Chạy python -m pytest -q tests/test_answers.py trong backend và npm test -- answers.spec.js trong frontend. Kiểm tra E5 thật với cấu hình thử nghiệm theo [Sprint 21](semantic.md). Chưa đo độ chính xác trên kho thực của người dùng.
