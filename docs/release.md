# DocClassifier • Quy trình chuẩn bị bản phát hành

Xem [biên bản Sprint 18](acceptance.md) trước khi duyệt. CI chạy diễn tập phục hồi tổng hợp và kiểm tra phiên qua Caddy localhost. Bất kỳ lỗi nào ở hai bước này đều chặn đóng gói ứng viên. Chưa đủ điều kiện triển khai công khai nếu chưa kiểm tra trên máy đích hoặc thiếu thử nghiệm người dùng.

## Khi nào pipeline chạy

GitHub Actions chạy trên push tới main, sprint/**, release/** và pull request vào main hoặc release/**. Nút chạy thủ công dùng được khi workflow đã có trên nhánh mặc định. Ba công việc chạy độc lập trên máy ảo tạm.

| Công việc | Điều kiện đạt |
|---|---|
| Backend and PostgreSQL | Ruff, kiểm thử công cụ, toàn bộ pytest trên PostgreSQL, nâng và hạ schema |
| Dashboard and Chromium | Cài theo package-lock, kiểm tra Prettier, build Vite, Playwright trên bản build |
| Docker staging | Kiểm tra Compose, dựng image, khởi động cụm tạm, kiểm tra schema, health, proxy và tài nguyên tĩnh |

Release candidate chỉ chạy sau khi cả ba đạt trên push hoặc chạy thủ công. Quyền GitHub giới hạn ở đọc mã nguồn. Quá trình này không có khóa VPS, không cập nhật Production hay tự tạo tag. Cụm tạm được dọn ở cuối job.

## Kiểm tra gói

Mở Actions, chọn lần chạy đúng SHA và tải artifact DocClassifier-rc tương ứng trong 14 ngày. Giải nén lớp ngoài để lấy manifest.json, SHA256SUMS và gói mã nguồn tar.gz. Đối chiếu commit với SHA đã duyệt và chạy sha256sum -c SHA256SUMS trên Linux. Gói nguồn được tạo từ git archive HEAD. Không chứa image, mô hình huấn luyện thực tế, cơ sở dữ liệu hay tệp môi trường cục bộ. Danh sách loại trừ trong script là kiểm tra bổ sung, không thay thế rà soát bí mật.

Để tạo gói cục bộ, dùng Python 3.11 trở lên tại thư mục gốc và chỉ định đường dẫn mới bên ngoài repo. Ví dụ trên PowerShell.

~~~powershell
python scripts/release_candidate.py "$env:TEMP/DocClassifier-$(git rev-parse --short HEAD)"
~~~

## Trước khi đưa vào main

1. Xác nhận các nhánh cần phát hành đã nằm trong nhánh ứng viên bằng git branch -r --merged HEAD. So sánh git diff origin/main...HEAD và kiểm tra thay đổi schema, quyền và cấu hình.
2. Mở pull request, đọc kết quả ba job và duyệt mã. Nên yêu cầu ba kiểm tra này trong quy tắc bảo vệ main. Khi có commit mới, kiểm tra lại SHA.
3. Sau khi hợp nhất, dùng gói từ chính commit main đã qua CI. Kiểm tra trên staging có tên miền hợp lệ, kiểm tra quyền admin/user, thử khôi phục, đo tải và xác nhận điều kiện sử dụng AI. Không đưa DEMO vào quyết định nghiệp vụ.
4. Chỉ sau khi chủ dự án duyệt phát hành, cập nhật CHANGELOG và gắn tag v1.0.0 cho commit đã nghiệm thu. Ghi lại SHA, checksum và phiên bản image thực tế.

## Quay lui

Nếu CI lỗi, giữ nguyên bản đang phục vụ và sửa trên nhánh riêng. Khi sự cố xảy ra sau triển khai, dừng ghi, lưu dữ liệu hiện tại và xác minh bản trước có tương thích với schema. Thử khôi phục đồng bộ database và storage trên cụm riêng trước khi chuyển lưu lượng. Kiểm tra [quyền đã rút](privacy.md) khi phục hồi từ 0013 trở lên. Không dùng ứng dụng cũ với schema 0014 vì có thể làm lộ bộ riêng. Không tự động hạ 0012 vì sẽ mất thông tin chia sẻ. Không tự động hạ 0011 vì có thể mất trạng thái khóa, phiên và lịch sử bảo mật.
