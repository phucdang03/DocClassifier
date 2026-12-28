# Sprint 32 · DocClassifier Agent Skill

## Tạo gói thử

Từ thư mục gốc, với Python 3.12, chạy các lệnh sau trong PowerShell. Chọn thư mục mới để tránh lẫn bản cũ.

~~~powershell
$work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$zip = Join-Path $work.FullName "doc-classifier.zip"
python scripts/package_skill.py $zip
Expand-Archive -LiteralPath $zip -DestinationPath $work.FullName
Set-Location (Join-Path $work.FullName "doc-classifier")
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -I -B scripts/run.py preview examples/inbox --label "Học bổng" --label "Hợp đồng"
~~~

- R32.1 · Trình đóng gói lấy danh sách tệp cố định từ skills/doc-classifier và backend/app. Dùng ZIP đã tạo để cài đặt. Thư mục nguồn riêng lẻ thiếu các mô-đun Python. Gói chỉ kèm phiên bản thư viện, cần mạng để cài lần đầu.
- R32.2 · Giải nén vào .agents/skills của dự án Codex hoặc .claude/skills của Claude Code để có doc-classifier/SKILL.md. Tạo môi trường như trên trong thư mục đã cài. Xem [hướng dẫn](../skills/doc-classifier/README.md) và [hành vi](../skills/doc-classifier/SKILL.md). Thử với tài liệu mẫu trước. Tên tệp và kết quả khi in ra phiên agent có thể đến nhà cung cấp. Dùng terminal cục bộ cho tài liệu mật.
- R32.3 · Chạy `python -m unittest discover -s scripts` từ thư mục gốc. Kiểm tra hai bản ZIP giống nhau trong cùng môi trường và loại tệp ngoài danh sách. Ví dụ phải trả về Hợp đồng cho contract.txt và Học bổng cho scholarship.txt. Chế độ mô hình mẫu gợi ý Pháp lý và Nhà ở cho hợp đồng, Giáo dục cho học bổng. Duyệt chỉ ghi báo cáo. Không có thao tác sửa tệp.

## Phạm vi đã xác minh

Codex CLI trên Linux nhận diện skill trong danh sách skills/list. Chạy trình Python đã giải nén trong môi trường ảo riêng, gồm train, preview, review, PDF, DOCX, TXT, liên kết và tệp hỏng. Chưa thử phiên hội thoại thực trên Codex hoặc Claude Code, PowerShell trên Windows hay tác vụ trên Agensi. Sprint 33 cần xác nhận quy cách ZIP, khả năng chạy Python, quyền phân phối và xử lý dữ liệu của nền tảng trước khi đăng.
