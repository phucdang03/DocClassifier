# DocClassifier • Sao lưu và giám sát Production cục bộ trên Windows

Cần Python 3.11 trở lên, Docker Desktop và ba container docclassify-production-db-1, docclassify-production-backend-1, docclassify-production-frontend-1. Mỗi lần chạy, công cụ đọc cổng thực tế Docker gán cho 8080/tcp của frontend trên 127.0.0.1. Khi đổi DC_PORT, chạy lại Compose để áp dụng. Xem frontend_port trong operations.jsonl. Nếu thiếu ánh xạ hợp lệ, công cụ ghi cảnh báo và không dò cổng khác. Cấu hình này chỉ áp dụng cho máy tính hiện tại.

## Lịch chạy

- DocClassifier-backup chạy mỗi ngày lúc 02:15 giờ hệ thống khi tài khoản đang đăng nhập, máy thức và Docker hoạt động. Tác vụ kiểm tra cả ba dịch vụ, tạm dừng backend để sao lưu nhất quán, rồi khởi động lại kể cả khi lệnh sao chép lỗi. Trong khoảng dừng, API có thể không phản hồi.
- DocClassifier-monitor chạy mỗi 5 phút, bắt đầu theo nhịp 02:17, 02:22 và tiếp tục cả ngày. Khi Docker không phản hồi, hai tác vụ bỏ qua lần chạy. Không tự khởi động Docker hoặc chạy bù đợt đã lỡ.
- Hai tác vụ sử dụng bản sao operations.py trong thư mục người dùng. Chạy lại trình cài đặt khi cập nhật mã. Tác vụ dùng quyền người dùng thông thường.

~~~powershell
$root = Join-Path $env:LOCALAPPDATA 'DocClassifier/backups'
Get-ScheduledTask -TaskName 'DocClassifier-*' | Get-ScheduledTaskInfo
Get-Content "$root/operations.jsonl" -Tail 3
if (Test-Path "$root/alerts.jsonl") { Get-Content "$root/alerts.jsonl" -Tail 5 }
~~~

## Đọc cảnh báo

Kiểm tra khi bất kỳ container nào dùng CPU hoặc RAM từ 90% tại thời điểm lấy mẫu, khi đĩa sao lưu hoặc volume còn dưới 1 GiB, bản sao gần nhất cũ hơn 30 giờ, dịch vụ không healthy hoặc /ready lỗi. CPU do Docker báo có thể vượt 100% trên máy nhiều lõi. Lỗi tác vụ cũng được ghi cục bộ. Không gửi email hay thông báo bên ngoài. Đối chiếu nhật ký vì lần bỏ qua khi Docker tắt không tạo bản sao.

## Kiểm tra khôi phục và đo tải

Chỉ dùng bản sao tin cậy trên máy này. Mỗi thư mục backup-* chứa database.dump, storage.tar và manifest.json. SHA-256 phát hiện thay đổi nội dung so với manifest. Tránh dùng thư mục partial-*. Không có lịch tự xóa. Theo dõi dung lượng và lưu thêm bản mã hóa ở nơi độc lập. Bản sao không chứa .env.production, chứng chỉ TLS hay image. Bảo quản cấu hình riêng và giữ phiên bản image tương thích.

~~~powershell
$root = Join-Path $env:LOCALAPPDATA 'DocClassifier/backups'
$snapshot = Get-ChildItem $root -Directory -Filter 'backup-*' | Sort-Object Name -Descending | Select-Object -First 1
python scripts/drill.py $snapshot.FullName
~~~

Chạy từ gốc repo với cổng 8105 trống. Công cụ cần bộ DEMO Sprint 10.4 và image production sẵn có. Nó tạo dự án Compose có tên ngẫu nhiên và volume mới, đối chiếu tệp với PostgreSQL, nạp mô hình active, thử đăng ký và đăng nhập 10 tài khoản tạm. Các yêu cầu chỉ gửi tới loopback. Khi kết thúc, công cụ dọn cụm thử và volume của cụm đó. Không tự động ghi đè Production. Nếu cần phục hồi thật, ngừng ghi, giữ bản dữ liệu hiện tại và xác nhận phiên bản, số lượng bản ghi, tệp, quyền và mô hình trên cụm riêng trước khi chuyển lưu lượng.

## Cài lại hoặc tạm ngưng

~~~powershell
$pythonw = Join-Path (Split-Path (python -c "import sys; print(sys._base_executable)")) pythonw.exe
./scripts/install-operations.ps1 -Pythonw $pythonw
~~~

Để tạm ngưng, dùng Disable-ScheduledTask -TaskName DocClassifier-backup hoặc Disable-ScheduledTask -TaskName DocClassifier-monitor. Dùng Enable-ScheduledTask với cùng tên để bật lại.
