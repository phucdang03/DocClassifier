# Sprint 31 · Duyệt nhãn từng tài liệu

Dùng Python 3.12 và môi trường backend như [Sprint 30](sprint30.md). Từ thư mục gốc, chạy trong PowerShell với thư mục tạm riêng. Dữ liệu ví dụ do dự án tự tạo.

~~~powershell
cd backend
$work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$model = Join-Path $work.FullName "model.json"
$digest = python -m app.scripts.local_model tests/fixtures/vi94.jsonl $model
if ($LASTEXITCODE -ne 0) { throw "Không tạo được mô hình" }
$report = Join-Path $work.FullName "review.json"
python -m app.scripts.local_preview ../docs/pilot --model $model --sha256 $digest --review --output $report
Get-Content -Encoding UTF8 $report
~~~

## Đọc kết quả

Với demo28.txt về học bổng, mô hình mẫu đề xuất Tài chính ở mức khoảng 0,54. Đây là gợi ý sai. Nhập n để từ chối. Bộ mẫu chỉ có Tài chính, Nhân sự, Công nghệ và Pháp lý. Để thử đúng chủ đề với cách xếp hạng từ khóa, chạy lệnh dưới đây và chọn 1.

~~~powershell
python -m app.scripts.local_preview ../docs/pilot --label "Học bổng" --label "Hợp đồng" --review
~~~

- R31.1 · local_model dùng lại fit của website. Tệp JSONL UTF-8 tối đa 4 MiB, mỗi dòng gồm text và labels (mảng tên nhãn), trường split mặc định train. Chỉ train được dùng để học. validation và test được bỏ qua. Cần ít nhất hai tập nhãn khác nhau, tối đa 100 nhãn. Ví dụ một dòng hợp lệ là `{"text":"Học bổng toàn phần","labels":["Giáo dục"]}`.
- R31.2 · Mô hình JSON chứa từ vựng, IDF và trọng số hồi quy logistic. Giữ riêng vì từ vựng có thể chứa thông tin cá nhân. Chỉ dùng mô hình tự tạo từ dữ liệu có phép. Giữ SHA-256 gốc ở nơi tin cậy để phát hiện thay đổi. Mã kiểm tra này không xác nhận danh tính tác giả. CLI yêu cầu cùng phiên bản scikit-learn, giới hạn 32 MiB và không đọc joblib của web.
- R31.3 · Không dùng chung --model và --label. Chế độ mô hình xuất probability từ ngưỡng 0,5, không có đặc trưng sẽ trả no_match. Chế độ từ khóa xuất similarity. Khi bỏ --review, kết quả chỉ là đề xuất. Trong --review, nhập 1,3 để chọn hai mục hoặc a để chọn tất cả, n để từ chối, Enter để bỏ qua. Chỉ các tệp có gợi ý mới được hỏi. Trường decision ghi accepted, rejected hoặc skipped. approved_labels chỉ chứa nhãn đã chọn. Hết đầu vào giữa chừng sẽ hủy báo cáo. Tệp gốc giữ nguyên. Không dùng báo cáo làm lệnh di chuyển tệp.

## Kiểm tra

Từ backend chạy `python -m pytest -q tests/test_local_model.py tests/test_local_preview.py`. Kiểm thử so sánh điểm trước và sau khi lưu trên toàn bộ vi94. Với phần test gồm 20 mẫu tổng hợp, 14 mẫu khớp hoàn toàn và 20 mẫu có ít nhất một nhãn đúng. Kết quả chưa đo được chất lượng trên tài liệu thực tế hay chủ đề ngoài bộ nhãn.
