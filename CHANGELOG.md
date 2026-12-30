# Lịch sử thay đổi DocClassifier

## Sprint 44

Lọc chủ đề bị loại trừ và khôi phục nhãn ở câu cuối khi mất xuống dòng. [Đánh giá trên các bộ đối chứng](docs/sprint44.md).

## Sprint 43

Phục hồi nhãn phụ khi nhiều cụm từ cùng chủ đề xuất hiện gần nhau trên một dòng muộn. Thêm [đánh giá hiệu chuẩn ngoại tuyến](docs/sprint43.md).

## Sprint 42

Gợi ý và hội thoại hiển thị căn cứ theo nhãn, báo khi khớp yếu và giảm đề xuất phụ trong tài liệu dài. Xem [đối chứng](docs/sprint42.md).

## Sprint 41

Gợi ý thêm nhãn từ cụm từ tiếng Việt khi không có ML và E5. Hiển thị căn cứ trên giao diện và giữ bước xác nhận.

## Sprint 40

Bổ sung kiểm tra tích hợp, kết quả chất lượng AI và readiness.json cho ứng viên. Hạn chế nhận nhầm số hồ sơ hoặc năm là số tiền chưa công bố.

Sprint 39 thêm [tổng hợp có xác nhận và đánh giá RAG](docs/sprint39.md). Tìm kiếm kết hợp trong nhóm tệp và kiểm tra đầu ra theo chỉ số trích dẫn.

Sprint 38 thêm [hội thoại cục bộ](docs/sprint38.md) trên tối đa bốn tệp, tóm tắt, so sánh theo chủ đề và kế hoạch có xác nhận.

Sprint 37 thêm [sắp xếp thông minh](docs/sprint37.md), nhóm theo nội dung, kiểm tra trùng, đề xuất gộp nhãn, thư mục theo nhãn, phản hồi ML và hoàn tác lô chuyển thư mục.

Sprint 36 thêm [gợi ý kết hợp](docs/sprint36.md) từ từ khóa, mô hình, E5 và lịch sử riêng. Người dùng chủ động lưu nhãn.

Sprint 35 thêm --alias và --match semantic với E5 có kiểm tra SHA-256. [Phạm vi và kết quả đo](docs/sprint35.md).

Sprint 34 lọc theo cụm từ tiếng Việt, thêm tùy chọn overlap, sửa lỗi đóng gói CRLF và thêm kiểm tra Windows. [Kết quả và giới hạn](docs/sprint34.md).

Sprint 33 thêm [bản xem trước cho Agensi](docs/sprint33.md) chạy bằng một script tạm và không cần mô hình. Chưa phát hành.

Sprint 32 thêm [gói skill](docs/sprint32.md), trình chạy Python, thư viện khóa phiên bản và dữ liệu tổng hợp. Chưa đăng lên marketplace.

Sprint 31 thêm [mô hình JSON và duyệt từng tệp](docs/sprint31.md). Có thể chọn một phần, từ chối hoặc bỏ qua. Không di chuyển tệp.

Sprint 30 thêm [CLI gợi ý nhãn](docs/sprint30.md) cho PDF có chữ, DOCX và TXT. Đọc trong bộ nhớ và tạo báo cáo JSON theo yêu cầu.

Sprint 29 tách [dự đoán và xem trước](docs/sprint29.md) để dùng độc lập trong Python. API và cơ sở dữ liệu giữ nguyên.

Sprint 28 thêm [hồ sơ nghiệm thu](docs/sprint28.md), demo lặp lại, đối chứng 40 tệp tổng hợp, báo cáo trợ giúp và rà soát bằng chứng trước phát hành.

Sprint 27 thêm chọn nhiều tệp và thử lại từng tệp lỗi trong kế hoạch. Cải thiện menu, hộp thoại bàn phím và thư viện màn hình hẹp. Thêm TypeScript cho các thành phần đã tách.

Sprint 26 thêm diễn tập phục hồi PostgreSQL và S3, chỉ số CloudWatch tùy chọn và quay lui theo SHA trong lab tạm.

Sprint 25 thêm [lab AWS](docs/aws-lab.md), kho S3 tùy chọn, liên kết tải 60 giây và đối soát hai chiều. Đĩa vẫn là mặc định. Không đổi schema.

Sprint 24 thêm [xác nhận, hủy và tiếp tục kế hoạch](docs/plans.md). Cần Alembic 0020.

Sprint 23 thêm [trợ lý lập kế hoạch](docs/agent.md) để đọc, xem trước nhãn và thư mục, giới hạn bước và từ chối lệnh ghi.

## Sprint 22

[Hỏi đáp có nguồn](docs/answers.md), mở PDF tại trang dẫn chứng, tô sáng văn bản và tra hợp đồng hết hạn tháng tới. Dùng chung hạn mức với Phân tích, giữ Alembic 0019.

## Sprint 21

Thêm [tìm kiếm ngữ nghĩa cục bộ](docs/semantic.md) với E5 và pgvector, lập chỉ mục theo lô, tìm kết hợp và báo cáo so sánh. Nâng Alembic đến 0019. Mặc định giữ tìm kiếm từ khóa.

## Sprint 20

Thêm [phân tích có xác nhận](docs/analysis.md), kiểm tra bằng chứng và giới hạn theo ngày. Mặc định tắt. Nâng backend và Alembic đến 0018.

## Sprint 19

- Đếm tệp có nhãn theo bộ hiện tại, độc lập với duyệt huấn luyện.
- Lưu cụm từ đã sửa từ bộ chung vào bộ cá nhân có sẵn. Kiểm tra quyền và phiên bản hai bộ trước khi ghi.
- Bỏ qua quốc hiệu và tiêu ngữ chuẩn đầu văn bản khi tìm cụm từ.

## Tài liệu kế hoạch

Hồ sơ 3.0 bổ sung [thiết kế đích](docs/ai-platform.md) và [Sprint 19–28](docs/memory/ROADMAP.md) dựa trên Sprint 18. Chưa thay đổi chức năng hoặc schema.

## 1.0.0 — Đang chuẩn bị

Sprint 18 bổ sung [kiểm tra nghiệm thu](docs/acceptance.md), cookie Secure trên lớp HTTPS, manifest sao lưu máy chủ và phép thử phục hồi độc lập. Chưa phát hành.

Sprint 17 bổ sung [tác vụ nền, nhập theo lô và OCR tiếng Việt](docs/jobs.md). Dựng lại backend và nâng Alembic lên 0017.

Sprint 14 (R14.1–3) bổ sung [Khám phá](docs/discovery.md), gợi ý có trích đoạn, xếp hạng nhãn theo bộ và lưu lựa chọn sau khi kiểm tra phiên bản. Giữ schema 0014.

Sprint 16 (R16.1–3) bổ sung [đọc bản gốc và thùng rác](docs/lifecycle.md). DELETE tài liệu chuyển vào thùng rác. Xóa hẳn cần xác nhận riêng. Yêu cầu Alembic 0016.

Sprint 15 (R15.1–3) bổ sung [thư viện cá nhân](docs/library.md), tìm không dấu kèm đoạn trích, lọc nhiều nhãn và sắp xếp tài liệu. Yêu cầu Alembic 0015.

Sprint 13 (R13.1–3) bổ sung bộ nhãn theo tài khoản, kiểm tra tên trùng, đổi tên, ẩn và khôi phục nhãn. Bộ cá nhân tách khỏi danh mục và huấn luyện chung. Nâng lên 0014 theo [hướng dẫn](docs/privacy.md).

Chưa gắn tag hay công bố bản phát hành. Phiên bản trong package.json là phiên bản gói frontend.

### Sprint 12 • Nhãn cá nhân và đồng ý huấn luyện

- R12.1 lưu nhãn AI riêng theo bộ. R12.2 bảo toàn lịch sử, kiểm tra revision và cho sửa trong khi Admin duyệt bản gửi độc lập.
- R12.3 hỗ trợ rút quyền theo tài liệu và bộ nhãn. Cách ly các phiên bản dữ liệu và mô hình liên quan, lưu dấu lần gửi cho mẫu mới. Xem [các giới hạn](docs/privacy.md).

### Sprint 11 • Quyền riêng tư

- R11.1 và R11.2 giới hạn tài liệu, thống kê và lịch sử theo chủ kho. Admin duyệt các bản gửi được xác nhận qua hàng chờ riêng. Chủ kho tự mở lại để sửa.
- R11.3 chặn schema Cloud 0007 không tương thích. Migration 0012 giữ dữ liệu cũ và cách ly các nguồn chưa có xác nhận, kể cả mô hình liên quan. Xem [hướng dẫn nâng cấp](docs/privacy.md).

### Tính năng

- Nhập tài liệu TXT, PDF có văn bản và DOCX. Quản lý nhiều bộ nhãn, kiểm duyệt độc lập và tạo phiên bản dataset.
- Huấn luyện TF-IDF và hồi quy logistic đa nhãn, quản lý phiên bản mô hình, kích hoạt, quay lui, dự đoán, phản hồi và huấn luyện lại.
- Dashboard cho user và admin. Khóa tài khoản, khôi phục qua admin, làm mới phiên và nhật ký bảo mật.
- Cấu hình Docker Compose, Nginx, HTTPS qua Caddy, sao lưu và diễn tập khôi phục. Bộ mẫu tiếng Việt chỉ dùng cho DEMO.
- GitHub Actions kiểm tra mã nguồn, PostgreSQL, giao diện và môi trường triển khai tạm. Tạo gói ứng viên khi các kiểm tra đạt.

### Sửa lỗi Sprint 10.9

- Tách hạn mức xác thực theo địa chỉ khách đến Caddy khi dùng HTTPS.
- Giám sát đúng cổng loopback mà Docker công bố, kể cả khi đổi DC_PORT.

### Nâng cấp và giới hạn

- Dùng Alembic 0013. Sao lưu đồng bộ PostgreSQL và storage trước khi nâng. Các phiên trước 0011 phải đăng nhập lại.
- Từ 0010 chỉ còn user và admin. Tài khoản reviewer cũ chuyển về user.
- Cần nghiệm thu HTTPS và tải trên máy chủ đích, kiểm tra phục hồi và đánh giá dữ liệu nghiệp vụ trước khi công bố cho người dùng thật.
