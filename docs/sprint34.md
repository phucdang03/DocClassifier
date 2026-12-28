# Sprint 34 · Chất lượng gợi ý nhãn tiếng Việt

## Phạm vi sử dụng

Gói Agensi dùng `--match=phrase` mặc định cho nhãn xuất hiện trong tài liệu, ví dụ Học phí hoặc Hợp đồng. Chấp nhận khác dấu với cụm nhiều từ, có thể nhầm những cụm khác nghĩa khi bỏ dấu. Dùng `--match=overlap` để thử khớp từng từ như Sprint 33. Không dùng kết quả làm căn cứ tự động di chuyển tài liệu. Với nhãn chủ đề rộng, ưu tiên mô hình cục bộ Sprint 31 đã được đánh giá trên bộ nhãn tương ứng.

## R34.1 · Báo cáo đo lường

Chạy `python scripts/quality34.py` ở gốc dự án với Python 3.12. So sánh cùng tệp và cùng danh mục nhãn. Khớp toàn bộ đòi hỏi tập nhãn dự đoán giống hệt đáp án, kể cả không có nhãn. Trúng ít nhất một chỉ đếm những tệp có nhãn tham chiếu. Micro-F1 tính trên từng cặp tệp và nhãn.

| Tập tổng hợp | Chế độ | Khớp toàn bộ | Trúng ít nhất một | Micro-F1 |
|---|---|---:|---:|---:|
| vi34 · 44 tệp, 13 tệp không có nhãn | overlap | 16/44 | 19/31 | 0,6292 |
| vi34 | phrase | 40/44 | 27/31 | 0,9474 |
| vi94 · 20 tệp test, 4 chủ đề | overlap | 1/20 | 5/20 | 0,2439 |
| vi94 | phrase | 0/20 | 3/20 | 0,1714 |

vi34 là bộ hồi quy tự soạn và dùng trong phát triển. Số tài liệu bị gợi ý sai trong 13 tệp không có nhãn giảm từ 11 xuống 0. Bốn tệp cuối mô tả ý tương đương mà không có cụm từ đích nên bị bỏ sót. vi94 cho thấy hạn chế với chủ đề rộng. Đây là kết quả của script marketplace, tách biệt với mô hình học có giám sát ở Sprint 31. Chưa đánh giá tài liệu khách hàng.

## R34.2 · Kiểm tra ứng dụng và nền tảng

- [Windows Server 2022](https://github.com/phucdang03/DocClassifier/actions/runs/52304436705) xác nhận sửa lỗi CRLF ở phần đầu SKILL.md. Workflow chạy 7 kiểm thử và đọc PDF, DOCX, TXT UTF-16 trong thư mục tên tiếng Việt. Xem thêm kết quả trên commit mới nhất của PR.
- Linux dùng Python 3.12. Chạy `python -m unittest discover -s scripts` và `python scripts/check_readers34.py` sau khi cài các thư viện trong workflow Windows.
- Codex CLI nhận diện skill qua skills/list. Claude Code 2.1.358 liệt kê doc-classifier khi khởi tạo phiên với .claude/skills. Kiểm tra plugin validate --strict dùng manifest tạm chỉ để kiểm thử. Chưa thử hội thoại có gọi mô hình hoặc mua và chạy qua MCP Agensi.

## R34.3 · Minh họa sản phẩm

Ba tệp TXT tổng hợp gồm fees.txt (Hoa don hoc phi), lease.txt (Gia hạn hợp đồng thuê nhà) và notice.txt (Thông báo lịch nghỉ lễ). Chọn Học phí, Hóa đơn, Hợp đồng và Học bổng. Tệp đầu có hai nhãn, tệp thứ hai có Hợp đồng và tệp cuối không khớp. Video minh họa trình bày lại dữ liệu JSON của script, không phải giao diện Agensi. Logo, hình và video là tài sản giới thiệu riêng, không thuộc ZIP chạy thử.

## R34.4 · Điều kiện thương mại

[Chính sách thanh toán Agensi](https://www.agensi.io/docs/earnings-and-payouts) công bố người tạo nhận 70% giá bán ròng chưa VAT. Việt Nam nằm ngoài nhóm Stripe được liệt kê. Phương thức công bố cho các vùng còn lại là USDC trên Solana qua Zoneless. Thời gian chờ thông thường 14 ngày, ngưỡng 3,50 USD. Chưa xác nhận điều kiện cụ thể của người bán tại Việt Nam, định danh, thuế và khả năng nhận tiền. Kiểm tra lại trước khi định giá. Chưa đăng bán hoặc tạo tài khoản. Xem [điều kiện phát hành](sprint33.md) và [bản nháp tiếng Anh](agensi-listing.md).
