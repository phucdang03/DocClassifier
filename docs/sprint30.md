# Sprint 30 · Xem trước nhãn trên máy cá nhân

Từ thư mục gốc của nhánh Sprint 30, dùng Python 3.12 trong môi trường ảo. Nếu đã cài thư viện backend thì bỏ qua bước cài đặt. Không cần Docker, tài khoản web, khóa API hay tệp .env.

~~~powershell
python -m pip install -r backend/requirements.txt
cd backend
python -m app.scripts.local_preview ../docs/pilot --label "Học bổng" --label "Hợp đồng"
~~~

Với demo28.txt, kết quả dự kiến có nhãn Học bổng. Để kiểm tra thư mục cá nhân trên Windows, thay đường dẫn và tên nhãn trong ví dụ sau. Tệp JSON phải chưa tồn tại. Chọn nơi lưu riêng tư ngoài kho mã nguồn.

~~~powershell
python -m app.scripts.local_preview "$HOME\Documents\TaiLieuMau" --label "Học bổng" --label "Hợp đồng" --label "Thuê nhà" --output "$HOME\Documents\goi-y-30.json"
~~~

## Cách đọc kết quả

- R30.1 · Chỉ đọc một cấp. Chấp nhận PDF có chữ, DOCX và TXT. Bỏ qua tên bắt đầu bằng dấu chấm hoặc ~$ và đuôi khác. Tối đa 2.000 mục, 100 tên có đuôi phù hợp, 10 MiB mỗi tệp, 50 trang PDF và 24.000 ký tự. PDF có cả ảnh và chữ chỉ dùng phần chữ. truncated cho biết đã cắt văn bản hoặc trang.
- R30.2 · Nhập 1–100 nhãn. Bộ xếp hạng discovery tính độ tương đồng cosine TF-IDF giữa văn bản và tên nhãn. suggestions chứa tối đa ba nhãn có điểm dương. Điểm thấp có thể chỉ do trùng một từ. Không diễn giải điểm thành xác suất. Chưa dùng mô hình đã huấn luyện hay bộ nhãn tài khoản.
- R30.3 · Mỗi phần tử items có tên tệp và trạng thái. suggested có đề xuất, no_match không tìm thấy từ phù hợp. actions chỉ mô tả thao tác dự kiến. Không ghi nhãn, đổi tên hay di chuyển tài liệu. JSON không có toàn văn hoặc đường dẫn tuyệt đối nhưng tên tệp và nhãn có thể nhạy cảm.
- Mã thoát 0 khi hoàn thành, gồm cả danh sách rỗng. Mã 1 vẫn có báo cáo khi gặp skipped (liên kết hoặc tệp đặc biệt), too_large, unreadable hoặc no_text_or_invalid. Mã 2 khi tham số, thư mục, giới hạn số lượng hoặc đầu ra không hợp lệ.

Chỉ chạy trên thư mục cục bộ tin cậy, không có chương trình khác sửa trong lúc quét. Tránh ổ mạng, thư mục đồng bộ và tệp không rõ nguồn gốc. Kiểm tra liên kết và kích thước không thay thế môi trường cô lập cho trình đọc PDF và DOCX.

Từ backend với thư viện phát triển, chạy `python -m pytest -q tests/test_local_preview.py tests/test_extraction.py`. Để kiểm thử OCR của web cần Poppler và Tesseract có dữ liệu vie.
