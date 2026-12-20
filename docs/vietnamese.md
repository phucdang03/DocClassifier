# Đánh giá tiếng Việt ngoại tuyến

Từ backend, dùng môi trường requirements-dev.txt, DATABASE_URL=sqlite:// và SECRET_KEY tạm. Chạy riêng từng bộ bằng Python 3.12. Không cần khởi động API. Script chỉ in JSON, không lưu hoặc kích hoạt mô hình.

~~~sh
python -m app.scripts.benchmark_vi
python -m pytest -q tests/test_benchmark_vi.py
python -m app.scripts.benchmark_vi --vntc data/vntc
~~~

Lệnh đầu dùng tests/fixtures/vi94.jsonl. Bộ mẫu gồm 40 câu tự soạn từ Sprint 09.3 để học và 40 câu mới chia đều cho validation và test. Nhãn theo chủ đề gồm Công nghệ, Nhân sự, Pháp lý và Tài chính. Một câu có thể mang nhiều chủ đề. Đây là dữ liệu thử nghiệm, chưa qua duyệt nghiệp vụ. Dùng --vi với tệp JSONL cùng cấu trúc nếu đã có bản xuất được phép sử dụng. Mỗi dòng cần text, labels là danh sách tên nhãn và split thuộc train, validation hoặc test. Phải có đủ ba phân vùng và mọi nhãn được đánh giá đều xuất hiện trong train.

Lệnh cuối cần train.csv và test.csv từ [VNTC-10Topics](https://huggingface.co/datasets/kornwtp/VNTC-10Topics/tree/30b4f927d8c62b130d49621f511d61a84d588d20) trong data/vntc. Kiểm tra SHA-256 trước khi đọc. Chọn văn bản từ 300 ký tự, chỉ giữ lần xuất hiện đầu tiên của mỗi tiền tố 300 ký tự đã chuẩn hóa Unicode, hoa thường và khoảng trắng. Đọc train trước test. Mỗi chủ đề lấy 300 mẫu học và 80 mẫu validation từ train, 150 mẫu từ test. Seed 42. Nhãn tin tức là đơn nhãn, không gộp với nhãn nghiệp vụ.

Cả hai bài thử so sánh TrainConfig mặc định với 56 tổ hợp. Dùng F1 micro trên validation, ưu tiên ngưỡng gần 0,50 khi bằng điểm. Tập test chỉ dùng để báo cáo. Mẫu không có đặc trưng trả tập nhãn rỗng như API. Không áp dụng cấu hình cho miền dữ liệu khác khi chưa kiểm tra độc lập.
