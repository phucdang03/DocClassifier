# Phân tích một đoạn tài liệu • Sprint 20

## Người dùng

Mở tài liệu đã trích xuất và chọn **Phân tích**. Khi tích hợp tắt, chọn **Gán nhãn cục bộ** để tiếp tục với Khám phá hoặc gán thủ công.

1. Bôi đen tối đa 4.000 ký tự. Chọn **Xem trước chi phí**. Máy chủ đọc đoạn từ văn bản hiện hành, chưa gọi dịch vụ bên ngoài.
2. Kiểm tra đoạn trích, nhà cung cấp, mã mô hình và số USD dự trù. Nếu có thông tin không được phép gửi, bấm **Hủy**. Chỉ bấm **Đồng ý gửi đoạn này** khi có quyền xử lý bên ngoài.
3. Đối chiếu từng trích dẫn. Chọn các trường muốn giữ rồi bấm **Lưu trường đã chọn**. Số tiền và đơn vị tiền tệ đi cùng nhau. Bản mới thay thế bản đã lưu. Nhãn đề xuất nằm trong bản phân tích riêng. Muốn gán nhãn cho tài liệu, dùng tab Gán nhãn.
4. Khi hết hạn, bị giới hạn hoặc dịch vụ lỗi, chuyển sang xử lý cục bộ. Lần thử mới cần xem trước lại.

Mỗi tài liệu có tối đa một bản đã lưu. Đổi nội dung sẽ ẩn kết quả cũ cho đến khi khớp phiên bản hoặc được thay thế. Xóa vĩnh viễn tệp sẽ xóa bản phân tích tương ứng. Không tự bật chia sẻ huấn luyện.

## Cấu hình cho người vận hành

Dựng lại backend, chạy Alembic đến 0019. Docker Compose phát triển đọc biến từ .env theo mẫu .env.example. Khi chạy API riêng, truyền các biến vào tiến trình backend. Không đặt khóa trong Vite, Git, log hay ảnh chụp. Compose production mặc định không truyền biến LLM. Nếu được phép thử, cấp biến riêng cho backend qua cấu hình triển khai bảo mật rồi khởi động lại.

| Biến | Ý nghĩa |
|---|---|
| LLM_ENABLED | Mặc định false |
| LLM_API_KEY | Khóa riêng của backend |
| LLM_INPUT_USD_PER_MILLION, LLM_OUTPUT_USD_PER_MILLION | Giá USD cho một triệu token vào và ra, cần kiểm tra với nhà cung cấp |
| LLM_DAILY_CALLS | Tổng lượt mỗi ngày UTC cho toàn hệ thống |
| LLM_DAILY_MICRO_USD | Ngân sách mỗi ngày UTC tính bằng phần triệu USD. 100000 tương ứng 0,10 USD |
| LLM_TIMEOUT_SECONDS | 1–60 giây, mặc định 15 |

Tích hợp chỉ hoạt động khi bật cờ, có khóa, cả hai giá và hai giới hạn đều dương. Bộ kết nối dùng OpenAI Chat Completions với gpt-4.1-mini-2025-04-14, store=false. Chỉ có chỉ dẫn cố định và đoạn đã xác nhận trong thông điệp gửi đi. Không đính kèm tệp, tên tệp, ID người dùng hoặc bộ nhãn. Cần kiểm tra chính sách lưu giữ, quyền dùng mô hình và giá thực tế trước khi bật. store=false không bảo đảm nhà cung cấp không lưu nhật ký vận hành.

Dự trù bằng số byte UTF-8 của chỉ dẫn và đoạn trích cộng 512 đơn vị đầu vào, tối đa 1.024 token đầu ra, nhân đơn giá và làm tròn lên phần triệu USD. Đây là giới hạn theo cấu hình nội bộ. Cần đặt giới hạn chi tiêu tại nhà cung cấp để kiểm soát hóa đơn thực. PostgreSQL tuần tự hóa bước giữ ngân sách. Mỗi lần gửi kể cả lỗi đều chiếm một lượt và toàn bộ dự trù, không tự thử lại.

## Hợp đồng API

Các đường dẫn dưới /api/documents/{document_id}/analysis chỉ dành cho chủ tệp ngoài thùng rác. GET trả trạng thái, giới hạn và bản đã lưu còn hiệu lực. POST /preview nhận start, end theo chỉ số Unicode tính từ 0, không gồm end. Báo giá được ký theo người dùng, phiên bản toàn văn, đoạn trích, mô hình, chi phí và thời hạn 5 phút.

POST tại đường dẫn gốc nhận start, end, nonce, expires, token và consent=true. Mỗi báo giá chỉ được dùng một lần. Kết quả gồm result và signature. PUT nhận hai trường này cùng selected là danh sách khóa được duyệt. Máy chủ xác minh chữ ký và kiểm tra lại văn bản trước khi lưu.

Các khóa gồm document_type, labels, amount, currency và expiry. Mỗi giá trị có quote, source_id, start và end. Thiếu dữ kiện trả null. Nhãn gồm tối đa ba mục. Số tiền giữ chuỗi gốc, ngày hết hạn chuẩn hóa về YYYY-MM-DD. Kiểm tra trích dẫn không đảm bảo đúng ngữ nghĩa. Người dùng cần xác minh trước khi lưu.

## Bằng chứng kiểm thử

- TC20.1 kiểm tra tắt, từ chối, sai chủ, sai đoạn, văn bản thay đổi và gửi lặp. Kiểm tra thân yêu cầu qua transport giả lập.
- TC20.2 kiểm tra hợp đồng có tiền cọc, ngày ký, ngày hết hạn, JSON sai, trích dẫn không khớp và thay đổi trước khi lưu.
- TC20.3 mô phỏng 429, lỗi mạng, 500, timeout, vượt lượt và ngân sách. Bảng analysis_calls chỉ giữ mã xác nhận đã dùng, ngày, dự trù và trạng thái. Truy vấn sau tổng hợp mà không xuất mã xác nhận.

```sql
SELECT day, outcome, count(*) AS calls, sum(micro_usd) AS reserved_micro_usd
FROM analysis_calls GROUP BY day, outcome ORDER BY day DESC;
```

Chạy python -m pytest -q tests/test_analysis.py trong backend và npm test -- -g TC20 trong frontend kiểm thử. Các ca này không gọi dịch vụ thật. Chưa kiểm chứng độ chính xác, chi phí hoặc độ trễ thực tế.
