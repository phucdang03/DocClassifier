# Kiểm tra trước Sprint 23 · 26/12/2026

Main 2eaf0af sau PR #17. PostgreSQL 16.16 và pgvector 1.0.0 trong container thử riêng trên loopback, dữ liệu tự tạo. Không nâng cấp DB Development hoặc Production.

## Kết quả

- Tạo extension vector trong public. Khoảng cách cosine của hai vector đơn vị vuông góc bằng 1. Chạy alembic upgrade 0018, upgrade 0019, current, check, downgrade 0018, upgrade head và check. Cả hai lần check đều khớp. Có bảng document_chunks và chỉ mục ix_chunks_scope. Hạ phiên bản xóa chỉ mục đoạn và cần lập lại sau nâng cấp.
- Ruff đạt. pytest tests/test_semantic.py tests/test_answers.py tests/verify_postgres.py đạt 16 ca, gồm 6 tìm kiếm, 6 hỏi đáp và 4 kiểm tra PostgreSQL. Hồi quy pytest --ignore=tests/test_ocr_quality.py đạt 235 ca, có trùng với lượt trước. Hai ca OCR yêu cầu image Linux chưa chạy trong đợt này.
- npm ci và vite build đạt. Playwright chạy tests/e5.spec.js và tests/answers.spec.js trên Chrome với E5 và pgvector thật, đạt 2/2. Kiểm tra tìm bằng cách diễn đạt khác, mở tệp, số tiền trong TXT và PDF, vùng đánh dấu, trang 2, hợp đồng thiếu ngày và từ chối câu hỏi ngoài phạm vi. Chọn bằng chứng qua LLM dùng giả lập. Backend kiểm tra thêm truy cập chéo, rác, thay đổi phiên bản, đồng ý gửi, gọi lặp và biên tháng.
- Container PostgreSQL thử đã dọn. Lỗi riêng trên frontend lab109 khi Docker tự khởi động lại là nginx không thể bind /run/docclassifier/edge.sock. Không thay đổi cấu hình lab.

## Đo top 1 trên search21.json

| Phương án | Ngưỡng | Đúng / đã trả lời | Bao phủ | Từ chối đúng | p95 ms | RAM đỉnh MiB |
| --- | --- | --- | --- | --- | --- | --- |
| TF-IDF | 0,38 | 5/5 | 5/16 | 8/8 | 0,49 | 102,7 |
| E5 | 0,85 | 9/9 | 9/16 | 8/8 | 11,08 | 1230,5 |
| Kết hợp | 0,40 | 9/10 | 10/16 | 8/8 | 10,46 | 1219,2 |

Chạy app.scripts.benchmark_search từng tiến trình riêng với một luồng OMP và OpenBLAS trên Windows. Thay phép đo resource của Linux bằng PeakWorkingSetSize qua GetProcessMemoryInfo trong trình chạy tạm. Không sửa mã chấm điểm. Đã đối chiếu dữ liệu Git sau chuẩn hóa CRLF và SHA-256 của tokenizer, model ONNX theo app/services/e5.py. Chọn ngưỡng từ 12 câu phát triển. Đánh giá trên 16 câu có đáp án và 8 câu ngoài phạm vi. Thời gian chỉ đo truy vấn trong bộ nhớ. Bộ mẫu nhỏ, chưa đủ để chọn mặc định cho dữ liệu thật.
