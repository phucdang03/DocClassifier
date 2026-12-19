# DocClassifier • Hướng dẫn mô hình DEMO tiếng Việt

## Thử phân loại

1. Mở http://127.0.0.1:8080 và đăng ký tài khoản user hoặc đăng nhập.
2. Trong danh sách Bộ nhãn hiện tại, chọn **DEMO · Tiếng Việt 10.4**. Bộ Default vẫn độc lập.
3. Mở **Phân loại AI**. Xác nhận có cảnh báo DEMO trước khi thử.
4. Nhập “Sao lưu cơ sở dữ liệu trên máy chủ” và bấm **Phân loại**. Nhãn dự kiến là Công nghệ. Chế độ xem trước không ghi lịch sử.

Mô hình minh họa chỉ học từ 40 câu. Có thể dự đoán thừa, thiếu hoặc không chọn nhãn. Không dùng kết quả cho quyết định thật.

## Khởi tạo trên một bản cài cục bộ mới

Sao lưu PostgreSQL và storage trước khi thay đổi. Dùng Python 3.11 trở lên và Docker Compose với backend đã dựng từ nhánh Sprint 10.4. Chạy từ thư mục gốc. Lệnh sau dành cho cụm production cục bộ mặc định, tránh chạy trên máy chủ công khai.

~~~sh
python -c "import pathlib,subprocess; subprocess.run(['docker','compose','--env-file','.env.production','-f','compose.production.yml','exec','-T','backend','python','-m','app.scripts.init_demo','--activate-demo','/dev/stdin'],input=pathlib.Path('backend/tests/fixtures/vi94.jsonl').read_bytes(),check=True)"
~~~

Công cụ kiểm tra SHA-256 sau chuẩn hóa xuống dòng và giữ nguyên ba tập 40/20/20. Nhãn lấy từ bộ mẫu gốc và lưu trong phiên bản dữ liệu đóng băng. Các tài liệu TXT thuộc một tài khoản kỹ thuật user không có mật khẩu hợp lệ. Không tạo admin, sự kiện duyệt hay nhãn đã duyệt giả. Thao tác triển khai từ CLI được ghi vào lịch sử với actor trống.

Chỉ dùng cấu hình TrainConfig mặc định. Điều kiện kỹ thuật dành riêng cho bản DEMO gồm F1 micro trên tập kiểm định ít nhất 0,70, không có nhãn hằng hay bộ phân loại chưa hội tụ và dự đoán thử trả về nhãn. Đây không phải tiêu chuẩn nghiệm thu nghiệp vụ.

## Vận hành và dừng DEMO

Chạy lại sẽ tra cứu mô hình đang hoạt động trong bộ nhãn cùng tên và thử phân loại. Nếu bộ đã bị tắt hoặc không có mô hình, công cụ dừng thay vì kích hoạt lại. Khi muốn dừng, quản trị viên chọn đúng bộ DEMO trong trang quản lý mô hình và dùng thao tác ngừng kích hoạt, ghi lý do. Không xóa volume. Giữ bản sao đồng bộ nếu cần khôi phục.

Khi có tài liệu thật, tạo bộ nhãn riêng và thực hiện quy trình gán nhãn, kiểm duyệt độc lập, chia tập, huấn luyện và đánh giá. Không gộp 80 câu DEMO vào tập đánh giá nghiệp vụ.
