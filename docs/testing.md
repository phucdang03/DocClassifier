# Tích hợp, kiểm thử và tối ưu

[Ứng viên Sprint 09.5](release-09.5.md) dùng schema 0010. Không thay đổi mô hình đang phục vụ hoặc tự phê duyệt nhãn nhập từ corpus.

## Kết quả trên máy phát triển

| Hạng mục | Kết quả |
|---|---|
| Python 3.12.16, SQLite | 164/164 ca đạt |
| PostgreSQL 16.16 độc lập trên Windows | 164/164 ca đạt |
| PostgreSQL, kiểm tra riêng | 2/2 ca đạt gồm migration, kiểm duyệt và kích hoạt đồng thời. Nhập CMU là kết quả lịch sử, chưa chạy lại trong 09.5 |
| Chrome, React, Vite, FastAPI và PostgreSQL nâng cấp bằng Alembic | 4/4 luồng đạt với Vite dev và 4/4 với bản build, gồm thử lại sau gián đoạn |
| Ruff | 94 tệp đạt |
| Docker Compose CLI 2.39.4 | Cả hai cấu hình hợp lệ. Chưa build hoặc chạy container vì máy thiếu Docker Engine |

Các ca trình duyệt dùng dữ liệu thử, đăng ký và điều hướng ở chiều rộng 375 px, gửi phản hồi, duyệt bằng tài khoản khác, huấn luyện lại, kích hoạt, phân loại, tạo và khóa dataset, huấn luyện mới và tìm tài liệu. Kiểm tra đồng thời dùng hai yêu cầu cùng revision, một thành công và một nhận 409. Các ca PostgreSQL dùng schema riêng, dọn sau khi hoàn tất. Không dùng database thật cho kiểm thử.

## Đánh giá CMU

Nguồn [CMU Movie Summary Corpus](https://www.cs.cmu.edu/~ark/personas), Bamman, O’Connor và Smith, ACL 2013. Dữ liệu tiếng Anh và nhãn nguồn được dùng riêng cho đánh giá ngoại tuyến. Không suy rộng các chỉ số này sang tài liệu tiếng Việt. File gốc không nằm trong ZIP. SHA-256 của archive nằm trong từng báo cáo JSON.

Trong 40.042 phim ghép được metadata và có tóm tắt từ 200 ký tự, có 34.584 phim sau khi loại trùng và yêu cầu ít nhất một trong 12 thể loại mặc định. Dùng seed 42, gom nội dung giống nhau khi chia tập, TF-IDF từ đơn và cặp từ, tối đa 30.000 đặc trưng, Logistic Regression cân bằng theo lớp. Chỉ học từ train. Không có cảnh báo hội tụ. Duyệt 13 ngưỡng từ 0,20 đến 0,80 theo bước 0,05 để tối đa hóa F1 micro trên validation. Với toàn bộ mẫu đủ điều kiện, ngưỡng được chọn là 0,50, trùng mặc định.

| Tập đánh giá | Train | Validation | Test | Ngưỡng | Precision micro | Recall micro | F1 micro | F1 macro | Khớp toàn bộ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mẫu 5.000 | 4.000 | 500 | 500 | 0,50 | 59,73% | 62,41% | 61,04% | 56,32% | 19,80% |
| Mẫu 5.000 | 4.000 | 500 | 500 | 0,45 | 53,21% | 71,91% | 61,16% | 56,09% | 14,80% |
| Toàn bộ đủ điều kiện | 27.668 | 3.458 | 3.458 | 0,50 | 55,77% | 72,97% | 63,22% | 59,69% | 19,17% |

Hai quy mô có tập test khác nhau nên không thể quy chênh lệch điểm chỉ cho lượng dữ liệu. Trên toàn bộ mẫu, Drama đạt F1 khoảng 76,4%, Horror 72,6%, Fantasy 47,0% và Mystery 42,7%. Nên giữ duyệt độc lập và ưu tiên kiểm tra hai nhãn cuối. Đo offline dùng quy tắc tính điểm của bước 4. API bước 6 còn từ chối chọn nhãn nếu không có đặc trưng.

Chi tiết từng nhãn và từng ngưỡng nằm trong [báo cáo 5.000 phim](cmu5000.json) và [báo cáo toàn bộ](cmu-all.json). Thử nhập riêng 5.000 phim trên PostgreSQL mất 5,96 giây cho lượt ghi đầu tiên, chưa tính đọc archive. Lần hai bỏ qua đủ 5.000 phim trùng. Mọi bản gán nhãn đều giữ trạng thái in_progress.

## Hiệu năng

- Phiên bản trước giải tuần tự joblib ở mỗi lượt dự đoán. Phiên bản này lưu tối đa hai mô hình trong mỗi tiến trình, chỉ áp dụng với tệp nén không quá 16 MiB. Vẫn đọc và kiểm tra SHA-256, phiên bản, ánh xạ nhãn, ngưỡng và chạy thử khi nạp qua dịch vụ. Khóa cache là nội dung tệp. Dung lượng RAM sau giải nén có thể cao hơn kích thước tệp.
- Đo 30 văn bản test đầu tiên với mô hình từ 34.584 phim, sau một lần làm nóng mỗi chế độ. Trung vị giảm từ 118,85 ms xuống 6,17 ms, p95 từ 129,73 ms xuống 7,24 ms. Xác suất từng nhãn giống hệt giữa hai chế độ. Phép đo gồm đọc tệp, băm, nạp và suy luận cục bộ. Không bao gồm HTTP, database, kiểm tra metadata và dự đoán thử của dịch vụ. Sprint 09.3 đã đo riêng trên localhost với một tài khoản, 1, 4 và 12 kết nối. Chưa đo tải production nhiều tài khoản.
- Huấn luyện và xuất JSONL duyệt theo ID cuối của lô trước để tránh bỏ qua ngày càng nhiều hàng bằng OFFSET. API xem từng trang giữ nguyên. Huấn luyện vẫn đồng bộ và cần RAM cho toàn bộ tập.
- GET /health cho biết tiến trình chạy. GET /ready kiểm tra kết nối và khả năng truy vấn cột prediction_id của bước 7. Nếu thất bại trả 503. Compose chờ backend sẵn sàng rồi mới chạy frontend. Trạng thái mô hình kiểm tra riêng tại GET /api/label-sets/{id}/deployment/readiness.

## Chạy lại

Tại thư mục gốc, dùng cấu hình kiểm thử tách biệt. Database test chỉ lưu tạm và không công bố cổng ra máy chủ. Không cần .env cho cấu hình này.

```bash
docker compose -f compose.integration.yml config --quiet
docker compose -f compose.integration.yml up --build --abort-on-container-exit --exit-code-from tests
docker compose -f compose.integration.yml down
```

Với ứng dụng chính, tạo .env theo README và sao lưu trước khi nâng cấp dữ liệu cũ. Chạy `docker compose config --quiet`, sau đó `docker compose up -d --build --wait`. Biến DOC_ENV_FILE mặc định là .env. Có thể đặt DOC_ENV_FILE=.env.example cùng với --env-file .env.example để chỉ kiểm tra cấu hình mẫu.

Để kiểm tra trực tiếp, dùng Python 3.12 đã cài requirements-dev.txt. Từ backend chạy `python -m pytest -q` khi chưa đặt TEST_POSTGRES_URL để dùng SQLite. Đặt TEST_POSTGRES_URL dạng `postgresql+psycopg://user:password@127.0.0.1:5432/doc_test` vào môi trường với tài khoản tạo được schema trong database thử nghiệm riêng. Chạy lại pytest rồi chạy `python -m pytest -q tests/verify_postgres.py`. Giữ biến đó để chạy `npm test` từ frontend sau khi cài môi trường [bước 8](dashboard.md). Playwright sẽ tạo schema mới và chạy Alembic thay cho SQLite.

Tải corpus theo README vào backend/data. Để đánh giá, đặt DATABASE_URL=sqlite:// và SECRET_KEY tạm trong phiên shell riêng vì module đọc cấu hình khi import. TEST_POSTGRES_URL chỉ cần cho bài nhập thử. Đặt OPENBLAS_NUM_THREADS=1 và OMP_NUM_THREADS=1 để lặp lại cấu hình đo. Chạy từ backend.

```bash
python -m pytest -q -s tests/verify_cmu.py
python -m app.scripts.benchmark_cmu --limit 5000 --seed 42
python -m app.scripts.benchmark_cmu --limit 0 --seed 42
```

Tùy chọn --limit 0 dùng mọi phim đủ điều kiện. Kết quả benchmark được in dưới dạng JSON. Script không lưu mô hình vào registry.

## Kiểm thử bản frontend đã build

Trong frontend, cài dependencies theo dashboard.md, dùng môi trường Python của backend và Chrome. Giữ TEST_POSTGRES_URL trong phiên nếu kiểm tra trên PostgreSQL thử nghiệm. Mặc định dùng SQLite. Đặt UI_TEST_BUILD thành 1 để chạy Vite Preview với dist thay cho máy chủ phát triển.

~~~powershell
npm run build
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
$env:BROWSER_CHANNEL = "chrome"
$env:UI_TEST_BUILD = "1"
try { npm test } finally { Remove-Item Env:UI_TEST_BUILD }
~~~
