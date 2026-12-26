# Sprint 18 • Biên bản nghiệm thu trước phát hành

**Biên bản lịch sử.** Xem [Sprint 28](sprint28.md) cho quyết định mới nhất. Máy thử Sprint 18 dùng schema 0017 và dữ liệu tự soạn. CI tạo gói ứng viên. Chỉ chủ dự án mới quyết định phát hành sau khi xem kết quả trên máy đích, ý kiến người dùng và phương án xử lý bản sao.

| Yêu cầu | Bằng chứng trong Cloud | Còn thiếu |
|---|---|---|
| TC18.1 | Caddy 2.11.2, Nginx 1.26.3 và API chạy trực tiếp trên loopback, chứng chỉ CA nội bộ. HTTP 308 giữ truy vấn, HTTPS và HSTS đạt. Health ok, ready ready. User gọi danh sách tài khoản bị từ chối 403. Cookie đổi sau refresh, token bị từ chối 401 sau logout. | DNS công khai, chuỗi tin cậy hệ thống, quyền và tải trên máy đích |
| TC18.2 | PostgreSQL 16, hai cụm tạm, 4,17 giây từ kiểm tra checksum đến đối chiếu dữ liệu. Đủ 80/80 tệp TXT, 1/1 liên kết nhãn, kết quả dự đoán trùng. Không thiếu tệp tại mốc sao lưu. Một bản ghi đánh dấu tạo sau mốc không có trong bản phục hồi. | Diễn tập ở quy mô dự kiến, giới hạn thời gian gián đoạn và dữ liệu mất được chấp thuận |
| TC18.3 | 40 câu tổng hợp riêng cho phép đo kỹ thuật. Có công cụ tổng hợp kết quả thử nghiệm. | 5 người dùng thật và 30–50 tài liệu được phép |

## TC18.1 • Kiểm tra HTTPS và tải

Một tài khoản thử mới, 5 kết nối song song, mỗi luồng 20 lượt cho mỗi đường dẫn. Mỗi lần gọi mở kết nối HTTPS riêng, tính cả kết nối và đọc JSON. P95 dùng thứ hạng làm tròn lên. Thư viện thử chưa có tài liệu.

| Đường dẫn | Yêu cầu thành công | p95 |
|---|---:|---:|
| /ready | 100/100 | 24,32 ms |
| /api/documents?limit=1 | 100/100 | 42,02 ms |

Để thử lại trên máy cá nhân, dùng [hướng dẫn Caddy](server.md) với localhost. Tạo một tài khoản User dành cho kiểm thử. Đặt DC_TEST_EMAIL và DC_TEST_PASSWORD trong môi trường tạm hoặc kho bí mật. Không ghi mật khẩu vào lệnh hay commit chứng chỉ. Chạy từ gốc repo với Python 3.12 và thư mục biên bản riêng ngoài Git.

~~~bash
python scripts/acceptance.py localhost --ca /path/to/root.crt --workers 5 --rounds 20 > ../local.json
~~~

Khi có tên miền thử được phép, thay localhost bằng tên miền và bỏ --ca. Chạy từ mạng của người dùng. Kiểm tra bản ghi DNS có trỏ đúng máy dự kiến. Đối chiếu nhật ký proxy và tải thực tế, ghi SHA triển khai, cấu hình máy, số tài liệu, thời điểm, giới hạn p95 đã thống nhất cùng JSON. Công cụ dừng với mã khác 0 nếu có lỗi TLS, quyền, phiên hoặc yêu cầu đọc. Không phát hành khi gặp lỗi hoặc thiếu bằng chứng. Không suy ra năng lực OCR hoặc tốc độ tải tệp từ tốc độ đọc.

## TC18.2 • Thử phục hồi

Trên Linux dùng tài khoản thường, Python 3.12 với backend/requirements-dev.txt và bộ lệnh PostgreSQL 16 trong PATH, chạy:

~~~bash
python scripts/recovery_lab.py > ../recovery.json
~~~

Công cụ tạo cụm riêng qua socket Unix, chạy migration, dựng mô hình DEMO và gán một nhãn kiểm tra. Sau khi tiến trình ghi kết thúc, công cụ sao lưu DB và storage, ghi checksum, thêm một dấu mốc sau sao lưu rồi dừng cụm nguồn. Cụm thứ hai dùng DB và storage mới. Tiến trình mới đọc từng tệp qua hàm phục vụ bản gốc, kiểm tra SHA-256, liên kết nhãn và so sánh kết quả dự đoán đầy đủ. Công cụ tự dọn thư mục tạm. Thời gian đo không gồm dựng máy chủ, chuyển DNS hay mở lại lưu lượng.

Với dữ liệu thực, làm theo [quy trình sao lưu](server.md) và [diễn tập](operations.md). Dùng bản sao tin cậy và môi trường cách ly. Xác định thời điểm của bản sao và lần ghi cuối trước sự cố, đếm thay đổi thiếu theo nhật ký độc lập. Xử lý lại các yêu cầu xóa, rút quyền, khóa tài khoản và thay đổi văn bản sau mốc sao lưu trước khi mở dịch vụ. Chủ dự án cần duyệt thời hạn giữ bản sao, người phụ trách và cách xác nhận xóa. Chưa bật tự động xóa.

## TC18.3 • Thử nghiệm sử dụng

Mời 5 người độc lập dùng tài khoản mới. Giao mỗi người cùng mục tiêu: tải tệp có phép, xác nhận một nhãn phù hợp, rời màn hình và tìm lại tệp. Ghi nhận các bước hoàn thành trước khi hướng dẫn. Nếu có trợ giúp, ghi independent bằng 0. Mục tiêu tối thiểu 4/5 hoàn thành cả ba bước độc lập.

Đánh giá riêng 30–50 tệp được phép. Gán mã ẩn danh, tránh tệp trùng. Chốt nhãn đúng trước khi xem gợi ý. Dùng cùng phiên bản và bộ nhãn cho cả đợt, ghi ba nhãn đầu trước khi người dùng chỉnh sửa. Không ghi tên thật, tên tệp, văn bản hay token vào CSV. Lưu ngoài Git. Dùng bản sao [mẫu người dùng](pilot/people.csv) và [mẫu tài liệu](pilot/files.csv).

- people.csv dùng 1 cho đạt, 0 cho chưa đạt. Một dòng mỗi người. Ghi số lần trợ giúp ở help_events, kể cả 0. Nếu có trợ giúp, independent phải là 0. Mẫu cũ thiếu cột này vẫn tổng hợp được nhưng chưa đủ bằng chứng cho Sprint 28.
- files.csv dùng permitted bằng 1 sau khi đã kiểm tra quyền. kind nhận pdf, scan, txt hoặc docx. expected chứa một hay nhiều mã nhãn phân cách bằng dấu |. first, second, third là mã theo thứ tự, để trống từ vị trí thiếu. Dùng mã chữ Latin không dấu, số, gạch ngang hoặc gạch dưới.
- Khi có lỗi, để trống ba gợi ý và chọn error trong upload, extraction, ocr, timeout, other. Khi không có gợi ý và không có lỗi, để trống cả bốn trường. Hit@3 tính số tệp có ít nhất một nhãn đúng trong ba vị trí đầu trên tổng số tệp, kể cả tệp lỗi.

~~~bash
python scripts/pilot.py ../people.csv ../files.csv > ../pilot.json
~~~

Chương trình từ chối bộ thiếu quyền hoặc sai kích thước và trả mã khác 0 nếu dưới mục tiêu 4/5. Xem thêm phân bố theo định dạng cùng số lỗi. Kết quả này chưa thay thế phê duyệt của người dùng.

### Đối chứng kỹ thuật

Trong backend, chạy `python -m app.scripts.pilot_baseline`. Trên 40 câu validation và test của vi94, chỉ dùng tên 4 nhãn, không có mô tả. TF-IDF của Khám phá có 11 câu đúng top 3 (27,5%), 4 sai, 25 không có gợi ý. Phép đo không dùng mô hình DEMO, không đánh giá trích xuất, OCR hay chất lượng cụm từ mới. Bộ câu và cách mô tả nhãn khác thử nghiệm Sprint 14. Nên đo lại với mô tả nhãn theo nghiệp vụ trên cùng tập có phép.
