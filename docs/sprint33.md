# Sprint 33 · Kiểm tra trước khi đăng Agensi

**Trạng thái** — Đủ để thử nội bộ. Chưa có bằng chứng chạy đầu cuối trên Agensi. Chưa gửi duyệt, định giá, cấp phép hay phát hành.

## R33.1 · Chọn đúng gói

- Bản Sprint 32 cài cục bộ gồm nhiều mô-đun, có huấn luyện, đọc mô hình JSON và lưu kết quả duyệt.
- Bản Sprint 33 cho Agensi chỉ có doc-classifier/SKILL.md và doc-classifier/scripts/preview.py. Agent lấy nguyên script, chạy từ một tệp tạm rồi bỏ tệp tạm. Không cần import mã nguồn dự án. Chỉ xếp hạng TF-IDF theo tên nhãn do người dùng đưa vào. Người dùng duyệt trong hội thoại. Không lưu quyết định ra ổ đĩa.

Từ thư mục gốc, tạo ZIP mới bằng `python scripts/package_skill.py --marketplace doc-classifier-agensi.zip`. Bỏ cờ --marketplace sẽ tạo bản cục bộ. So sánh mã SHA-256 in ra với tệp định gửi. Không tải cả thư mục dự án.

## R33.2 · Đối chiếu với tài liệu nền tảng

| Hạng mục | Bằng chứng hoặc việc cần làm |
|---|---|
| [Đóng gói](https://www.agensi.io/docs/packaging) | Một thư mục ngoài, hai tệp UTF-8, một SKILL.md có name và description. Script dưới 20 KB. Không kèm thư viện, mô hình, tệp nhị phân hay dữ liệu cá nhân. |
| [Cách agent tải skill](https://www.agensi.io/docs/how-agents-load-skills) | Đã thử tệp Python riêng trong thư mục tạm. Kiểm tra lại quyền đọc thư mục và chạy Python của phiên người mua. |
| [Phần mềm được phép](https://www.agensi.io/docs/what-you-can-sell) | Khai báo Python 3.12, pypdf cho PDF và python-docx cho DOCX trong Requires. Không cần máy chủ riêng, tài khoản phụ hoặc khóa API. |
| [Biểu mẫu](https://www.agensi.io/docs/submit-on-the-website) | Dùng bản nháp tiếng Anh trong agensi-listing.md. Xác nhận tên còn trống, danh mục và giá. Không sao chép phần Seller notes. |
| [Duyệt](https://www.agensi.io/docs/review-and-approval) | Kiểm tra nội bộ không thay thế quét bảo mật, AI và người duyệt của Agensi. |
| [Điều khoản](https://www.agensi.io/terms) | Mục 8.1 giữ quyền sở hữu cho tác giả và cấp quyền phân phối không độc quyền cho Agensi khi đăng. Mục 8.2 giới hạn quyền của người mua. Chủ dự án cần xác nhận quyền đối với mã, tên và ví dụ. |
| [Nhận tiền](https://www.agensi.io/docs/earnings-and-payouts) | Xác minh hỗ trợ tài khoản tại Việt Nam, KYC, thuế và cách nhận tiền trước khi chọn bản trả phí. |

## R33.3 · Quyền riêng tư và giấy phép

Chương trình chỉ đọc thư mục được chỉ định ở một cấp, bỏ qua tên bắt đầu bằng dấu chấm hoặc ~$ và từ chối liên kết. Đầu ra có tên tệp, nhãn đề xuất, điểm và trạng thái. Không gửi nội dung qua mạng, ghi log toàn văn hay tạo báo cáo trên ổ đĩa. Agent và nhà cung cấp hội thoại có thể lưu đường dẫn, tên tệp, nhãn và kết quả. Không đưa dữ liệu hạn chế vào phiên không được phép. Đây là công cụ cho thư mục cục bộ tin cậy, không phải môi trường cách ly tài liệu lạ.

ZIP không phân phối SDK hoặc thư viện bên ngoài. Metadata môi trường thử ghi pypdf 7.4.0 dùng BSD-3-Clause, python-docx 1.2.0 dùng MIT. Hai thư viện được nhập khi cần. Không thấy tệp LICENSE chung của kho tại mốc Sprint 32. Kho công khai không tự xác nhận quyền thương mại. Kiểm tra quyền của người đóng góp và điều khoản nền tảng trước khi xuất bản. Không tự gán giấy phép mới.

## R33.4 · Nghiệm thu

1. Chạy `python -m unittest discover -s scripts`. Kiểm tra ZIP lặp lại, tệp tạm chạy riêng, dữ liệu riêng, liên kết, thiếu thư viện, nhãn trùng và giới hạn số tệp.
2. Giải nén riêng scripts/preview.py và đổi tên thành temp.py. Chạy `python -I -S -B temp.py skills/doc-classifier/examples/inbox --label "Học bổng" --label "Hợp đồng"`. Hai điểm mong đợi theo tên tệp lần lượt là contract.txt 0,4035 và scholarship.txt 0,4156.
3. Với môi trường có hai thư viện đọc, bỏ -S. Thử PDF và DOCX có chữ, PDF hỏng và liên kết. Đã quan sát hai kết quả suggested, một invalid_document, một skipped. Mã thoát 1 giữ lại kết quả hợp lệ.
4. Codex CLI nhận diện skill qua skills/list. Còn thiếu thử hội thoại thật với agent, Windows và luồng tải qua Agensi. Chỉ dùng tệp tổng hợp khi thử. Phiên đạt khi lấy đúng script, đọc hai mẫu, hiển thị hai gợi ý đúng, không tiết lộ toàn văn và không thay đổi tệp.
