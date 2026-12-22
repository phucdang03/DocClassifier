# Đánh giá DocClassifier tại d3b6e5c

**Mốc lịch sử.** Đọc [đánh giá sau S18 và thiết kế đích](../ai-platform.md) trước khi lập kế hoạch mới.

## Kết luận
Ứng dụng đã chạy trọn chu trình huấn luyện và phản hồi. Tình huống người dùng mới tự tổ chức hợp đồng chưa hoàn chỉnh. Ưu tiên quyền riêng tư, sau đó tới nhãn riêng và gợi ý không phụ thuộc mô hình đã kích hoạt.

| Mã | Bằng chứng trong backend/app trừ khi ghi khác | Tác động và xử lý |
|---|---|---|
| R11.1 | services/documents.py dòng 41, 53 và api/routes/documents.py dòng 67, 107 | Admin vượt lọc chủ sở hữu. Dùng chung một chính sách cho đọc, xóa, danh sách và hoạt động. |
| R12.1 | services/feedback.py gọi transition submit, services/annotations.py dòng 24 và frontend/src/classify.jsx dòng 299 | Sau phản hồi người dùng phải chờ mở lại. Tách lưu cá nhân và đóng góp. |
| R12.3 | services/datasets.py dòng 108–109 kiểm tra approved | Thêm điều kiện đồng ý riêng theo phiên bản, giữ lịch sử và kiểm tra quyền trước khi đọc snapshot. |
| R13.1 | api/routes/labels.py dòng 16, label_sets.py dòng 31, frontend/src/workspace.jsx dòng 366 | User chưa tạo danh mục riêng. Thêm phạm vi chủ sở hữu trước khi mở API tạo nhãn. |
| R14.1 | services/model_loader.py hàm load_active và services/predictions.py | Không có mô hình trả 404. Bổ sung khám phá cụm từ riêng, không làm sai hợp đồng dự đoán cũ. |
| R15.1 | api/routes/documents.py dòng 59 và 72 | Chỉ tìm tên và lọc một nhãn. Tìm cả nội dung sau khi áp quyền. |
| R16.2 | services/documents.py hàm delete_document | Xóa tệp sau commit. Cần thùng rác và quy định khi dataset đang tham chiếu. |
| R17.1 | api/routes/documents.py và training.py | Trích xuất dùng BackgroundTasks, huấn luyện trong request. Đo hàng đợi, thử ngắt và xử lý lặp trước khi mở rộng. |

## Điểm nên giữ
Khoá phiên bản khi lưu, kiểm tra hash văn bản trước phản hồi, tách Prediction khỏi nhãn đã gán. services/datasets.py giữ các bản có nội dung chuẩn hóa giống nhau trong cùng tập. services/model_loader.py kiểm tra hash và thứ tự nhãn. Tài khoản đã hỗ trợ thu hồi phiên và nhật ký. Giữ kịch bản sao lưu và CI đang có.

## Bằng chứng
- Cloud, Python 3.12, SQLite, python -m pytest -q đạt 173/173. npm ci --ignore-scripts và npm run build thành công. npm test với cấu hình tạm chọn Chromium hệ thống, Vite dev và DB thử đạt 5/5. Không đưa cấu hình tạm vào Git.
- python -m app.scripts.benchmark_vi dùng 40 câu học, 20 xác thực, 20 thử. F1 micro mặc định 0,900 và ứng viên 0,90625. Cả hai đúng toàn bộ nhãn 14/20. F1 Tài chính giảm từ 0,857 xuống 0,800. Chưa đủ để thay cấu hình mặc định.
- [CI 50625791166](https://github.com/phucdang03/DocClassifier/actions/runs/50625791166) đạt Backend and PostgreSQL, Dashboard and Chromium, Docker staging, Release candidate. Các kết quả này lấy từ GitHub. Chưa kiểm thử máy chủ thật, phục hồi thực tế hoặc dữ liệu nghiệp vụ.
