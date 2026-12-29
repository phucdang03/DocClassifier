# Sprint 40 · Tích hợp, chất lượng AI và điều kiện phát hành

**Hoãn phát hành.** Bộ kiểm thử kỹ thuật dùng dữ liệu tự soạn. Năng lực gán nhãn còn hạn chế và chưa có bằng chứng nghiệm thu trên máy đích cho ứng viên này.

## R40.1 · Kiểm tra qua API

[TC40](../backend/tests/test_sprint40.py) tạo hai tài khoản, tải tệp và mở lại đoạn trích. Người khác không thể xem nguồn, dùng lại phiên hỏi đáp hoặc thực thi kế hoạch. Chủ tệp xác nhận lô trước khi chuyển. Sau khi hoàn tác, hai tệp trở về thư mục ban đầu. Đưa một tệp vào thùng rác làm mất hiệu lực liên kết cũ và loại tệp khỏi kết quả mới. Một PDF hai trang kiểm tra trích dẫn ở trang hai với văn bản gốc, không qua OCR.

## R40.2 · Hai phép đo độc lập

Trên 10 văn bản giả lập và một tài liệu thuộc tài khoản khác, có 10 câu có đáp án và 6 câu cần từ chối. Trước khi sửa, hệ thống trả thừa hai nguồn do năm 2028 và số hồ sơ 731 trong thông báo chưa chốt tiền. Sau sửa, câu hỏi về tiền có dấu hiệu chưa xác định cần thêm dấu hiệu đơn vị. Quy tắc này có thể bỏ sót giá trị không ghi đơn vị. Nó chưa giải quyết mọi trường hợp phủ định, thay đổi giá hoặc OCR sai.

| Tập Sprint 40 | Đúng tập nguồn | Đúng dữ kiện | Nguồn thừa | Từ chối đúng |
| --- | ---: | ---: | ---: | ---: |
| Trước sửa | 14/16 | 12/12 | 2 | 6/6 |
| Sau sửa | 16/16 | 12/12 | 0 | 6/6 |

Đây là tập hồi quy đã dùng để sửa lỗi. Cần kiểm tra lại trên dữ liệu độc lập trước khi suy rộng. Bộ Sprint 39 riêng đạt 16/16 câu, 17/17 dữ kiện và 4/4 câu thiếu căn cứ.

Bộ vi94 dùng 20 tệp test với 32 lượt nhãn. Lịch sử lấy tối đa 40 ví dụ từ train. Không chạy E5 hoặc mô hình trả phí. Micro-F1 tính bằng 2TP / (2TP + FP + FN).

| Chế độ | Đúng toàn bộ | Không gợi ý | TP | FP | FN | Micro-F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Khám phá | 1/20 | 13 | 5 | 4 | 27 | 0,244 |
| Từ khóa | 1/20 | 13 | 5 | 2 | 27 | 0,256 |
| Từ khóa và lịch sử | 4/20 | 10 | 10 | 2 | 22 | 0,455 |

CI chặn hồi quy nếu chế độ có lịch sử thấp hơn 4 tệp đúng, ít hơn 10 nhãn đúng hoặc thừa quá 2 nhãn. Đây là mốc hiện tại. Chưa có ngưỡng nghiệp vụ cho phát hành.

## R40.3 · Tái hiện và kiểm tra ứng viên

Chạy từ thư mục gốc trên checkout sạch, với Python 3.12, phụ thuộc backend/requirements-dev.txt và Git. Dùng thư mục tạm mới ngoài kho. Mọi bước phải trả mã 0. CI chạy lại kiểm thử backend trên PostgreSQL, kiểm tra giao diện, Docker và tạo ứng viên sau khi gộp.

```bash
set -eu
out=$(mktemp -d)
export GITHUB_SHA=$(git rev-parse HEAD)
export TC40_METRICS="$out/metrics.json"
(cd backend && DATABASE_URL=sqlite:// python -m pytest -qs tests/test_sprint40.py)
python scripts/release_candidate.py "$out/candidate"
python scripts/review40.py "$out/candidate" "$GITHUB_SHA" "$TC40_METRICS"
```

[review40.py](../scripts/review40.py) kiểm tra SHA của số liệu, manifest, SHA-256, commit trong Git archive và nội dung bắt buộc. So khớp nội bộ không chứng minh nguồn gốc gói. Tải ứng viên từ lượt CI tin cậy. Tệp readiness.json ghi số liệu tổng hợp và trạng thái HOLD theo review28 khi chưa nạp bằng chứng thực tế. Mã 0 xác nhận gói qua kiểm tra kỹ thuật. Không tự tạo tag.

Để xét phát hành, thực hiện lại [quy trình Sprint 28](sprint28.md) cho đúng SHA bằng review28.py với hồ sơ riêng ngoài kho. Cần UAT độc lập, tệp có quyền sử dụng, xác nhận HTTPS và tải trên máy đích, phục hồi sạch, ngân sách, lưu giữ và phê duyệt của chủ dự án. Không đưa bằng chứng cá nhân vào CI.
