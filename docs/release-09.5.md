# DocClassifier • Ứng viên Sprint 09.5

Ngày 17/12/2026. Nhánh release/sprint-09.5 dựa trên 06be780. Giữ Alembic 0010 và hai vai trò user, admin. Không có migration mới, không kích hoạt mô hình mới.

**Đề xuất thử nghiệm nội bộ. Chưa phát hành production.** Máy thử chưa có Docker Engine. Cấu hình mặc định chạy Vite dev, Uvicorn với --reload và ánh xạ cổng PostgreSQL ra máy chủ. Chỉ dùng cấu hình này trong môi trường phát triển cô lập.

## Thay đổi cần kiểm tra

- Tệp đã lưu nhưng chưa được tác vụ trích xuất nhận sẽ chuyển sang failed sau thời hạn chờ và lần quét kế tiếp. Chủ tài liệu hoặc admin có thể bấm Trích xuất lại. Tác vụ mới nhận có thời hạn riêng.
- Công cụ [đánh giá tiếng Việt](vietnamese.md) so sánh 56 cấu hình ngoại tuyến. Dữ liệu tin tức gốc không đi kèm kho mã. Bộ 80 câu tự soạn dùng cho kiểm thử.
- Playwright chờ /ready và hỗ trợ chạy trên frontend đã build. Xem [kết quả kiểm thử](testing.md).

## Kiểm tra lại trên máy có Docker

Từ thư mục gốc, dùng cụm tạm riêng. Sau khi ghi nhận kết quả, dừng đúng dự án kiểm thử này.

~~~sh
docker compose -p docclassify-rc095 -f compose.integration.yml config --quiet
docker compose -p docclassify-rc095 -f compose.integration.yml up --build --abort-on-container-exit --exit-code-from tests
docker compose -p docclassify-rc095 -f compose.integration.yml down
~~~

Chỉ chấp nhận khi mã thoát của bước up bằng 0 và đủ các nhóm kiểm thử. Sau đó kiểm tra ba dịch vụ trên một bản sao độc lập của mã nguồn và storage. Tạo .env riêng theo README với khóa bí mật và mật khẩu mới. Không gắn thư mục dữ liệu đang phục vụ vào bản thử.

~~~sh
docker compose -p docclassify-rc095-app config --quiet
docker compose -p docclassify-rc095-app up -d --build --wait
docker compose -p docclassify-rc095-app exec backend alembic current
curl -f http://localhost:8000/health
curl -f http://localhost:8000/ready
~~~

Xác nhận 0010, API trả HTTP 200, đăng nhập tại localhost:5173, tải tài liệu, duyệt độc lập, thử lại tài liệu lỗi và kiểm tra mô hình theo bộ nhãn. Khởi động lại rồi đối chiếu tệp, nhãn và lịch sử. Lưu log đã che dữ liệu riêng tư trước khi dừng dự án thử.

## Điều kiện đưa vào vận hành

Dùng frontend tĩnh đã build, backend không bật reload, giới hạn truy cập cơ sở dữ liệu, thiết lập HTTPS, quản lý khóa và giám sát. Chạy thử tải theo lưu lượng dự kiến và diễn tập khôi phục. Xác nhận chất lượng mô hình bằng tài liệu nghiệp vụ có quyền sử dụng trước khi đổi mô hình. Kết quả trên tin tức và câu tự soạn chưa đủ cho quyết định này.

## Quay lui

Dừng ghi nếu kiểm tra quyền, tính toàn vẹn tệp hoặc truy cập DB thất bại. Lưu bằng chứng. Phục hồi phiên bản ứng dụng đã được xác minh trước đó. Với 06be780 và ứng viên này cùng ở schema 0010, không hạ migration. Bản cũ có thể gặp lại lỗi tệp kẹt ở uploaded. Nếu cần phục hồi dữ liệu, dùng bản sao PostgreSQL và storage cùng thời điểm trên môi trường riêng, xác minh trước khi chuyển lưu lượng. Không ghi đè dữ liệu phát sinh sau sao lưu khi chưa đối soát.
