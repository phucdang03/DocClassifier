# DocClassifier · Sprint 28 · Hồ sơ nghiệm thu

**Quyết định hiện tại là hoãn phát hành 1.0.0.** Có thể trình diễn bằng dữ liệu tự soạn. Còn thiếu bằng chứng nghiệm thu trên máy đích, người dùng độc lập, tệp có phép, giới hạn phục hồi, chi phí và chính sách giữ bản sao. Gộp mã hoặc tạo gói ứng viên không cho phép phát hành.

## Kịch bản demo · TC28.3

Chạy theo [README](../README.md#trình-diễn-trên-dữ-liệu-mẫu) trên bản sao sạch. Playwright tạo hai tài khoản thử ở hai lượt riêng. Có thể chạy chế độ có cửa sổ để trình diễn. Người xem đối chiếu từng bước sau với [bài kiểm tra](../frontend/tests/demo28.spec.js).

1. Đăng ký tài khoản User mới. Tải [demo28.txt](pilot/demo28.txt), đợi hiển thị nội dung trích xuất.
2. Chọn Giáo dục và Lưu nhãn. Tải lại trang, kiểm tra ô chọn vẫn bật. Không chia sẻ để huấn luyện.
3. Mở Tài liệu. Tìm “hoc bong mua thu”, lọc nhãn Giáo dục. Kiểm tra đúng một kết quả của tài khoản mới và mở lại để xác nhận nhãn.
4. Ghi SHA, hệ điều hành, phiên bản trình duyệt và kết quả từng bước khi một người khác tự chạy. Chưa có xác nhận độc lập. Ảnh từ CI hay demo tự động chỉ là bằng chứng kỹ thuật.

## Đối chiếu đóng góp

```mermaid
flowchart LR
    U[User] --> W[React và TypeScript]
    W --> A[FastAPI kiểm tra phiên và chủ sở hữu]
    A --> S[Kho tệp gốc]
    A --> D[(PostgreSQL)]
    S --> X[Trích xuất và OCR]
    X --> D
    D --> T[Khám phá và tìm kiếm]
    T --> W
    W --> P[Xem trước và xác nhận kế hoạch]
    P --> A
    A --> C[Đóng góp có đồng ý]
    C --> R[Admin duyệt]
    R --> M[Dataset và mô hình]
    M --> T
    D -. tùy chọn .-> V[E5 và pgvector]
    A -. có xác nhận .-> L[Nhà cung cấp AI]
    S -. lab .-> B[S3]
```

Sơ đồ mô tả sản phẩm. Demo Playwright thay PostgreSQL bằng SQLite tạm. Trong [CI](https://github.com/phucdang03/DocClassifier/actions/workflows/ci.yml), xem nhóm Dashboard and Chromium cho luồng giao diện và phục hồi TC18, Backend and PostgreSQL cho định dạng, nhãn, kế hoạch và TC26, Docker staging cho HTTPS và quay lui.

| Phạm vi | Dấu vết | Giới hạn |
|---|---|---|
| Tải, tìm, xóa và OCR | [#8](https://github.com/phucdang03/DocClassifier/pull/8), [#9](https://github.com/phucdang03/DocClassifier/pull/9), [#10](https://github.com/phucdang03/DocClassifier/pull/10), [bài thử](../frontend/tests/dashboard.spec.js) | OCR cần môi trường có Tesseract tiếng Việt |
| Tiến độ và gán nhãn | [#14](https://github.com/phucdang03/DocClassifier/pull/14), [giao diện](../frontend/src/classify.jsx) | Nhãn cá nhân và đồng ý đóng góp là hai bước riêng |
| Phân tích, tìm theo nghĩa và hỏi đáp | [#15](https://github.com/phucdang03/DocClassifier/pull/15), [#16](https://github.com/phucdang03/DocClassifier/pull/16), [#17](https://github.com/phucdang03/DocClassifier/pull/17) | Nhà cung cấp mô phỏng, E5 cần mô hình cục bộ và pgvector |
| Kế hoạch và xác nhận | [#18](https://github.com/phucdang03/DocClassifier/pull/18), [#19](https://github.com/phucdang03/DocClassifier/pull/19), [kiểm thử](../frontend/tests/agent.spec.js) | Tác vụ giới hạn và có xác nhận |
| AWS và phục hồi | [#20](https://github.com/phucdang03/DocClassifier/pull/20), [#21](https://github.com/phucdang03/DocClassifier/pull/21) | Cấu hình và diễn tập cách ly. Chưa nghiệm thu AWS thật |
| Bàn phím và sửa theo lô | [#22](https://github.com/phucdang03/DocClassifier/pull/22), [kiểm thử](../frontend/tests/sprint27.spec.js) | Hai khung nhìn mô phỏng |

## Phiếu thử độc lập · TC28.1 và TC18.3

Chuẩn bị 5 phiên riêng với tài khoản trống. Mỗi người nhận cùng mục tiêu tải một tệp được phép, xác nhận nhãn phù hợp và tìm lại sau khi rời màn hình. Không đưa kịch bản demo cho người thử trước lượt đo. Ghi lần trợ giúp ngay khi xảy ra. Phân biệt người không hoàn tất với người hoàn tất có trợ giúp. Mục tiêu là ít nhất 4/5 tự hoàn thành cả ba bước.

Đánh giá riêng 30–50 tệp không trùng, kiểm tra quyền dùng từng tệp và chốt nhãn tham chiếu trước khi xem gợi ý. Ghi SHA, phiên bản mô hình và bộ nhãn của đợt. Xem [quy ước CSV và Hit@3](acceptance.md#tc183--thử-nghiệm-sử-dụng). Sao chép [people.csv](pilot/people.csv), [files.csv](pilot/files.csv) và [review.json](pilot/review.json) sang thư mục riêng ngoài Git. Không điền mẫu trong kho. Không tải lên tên người, tên tệp thực, văn bản, mật khẩu hoặc kết quả từng cá nhân. Giữ bảng tổng hợp ẩn danh.

Đối chứng kỹ thuật bằng `docker compose -p dc28test -f compose.integration.yml up --build --abort-on-container-exit --exit-code-from tests` trên runner dùng một lần. [evaluation28.py](../backend/tests/evaluation28.py) phân 40 câu validation/test vi94 lần lượt vào TXT, DOCX, PDF có chữ và PDF ảnh quét. Mỗi câu chỉ dùng một lần. Trích xuất bằng mã ứng dụng và so tối đa ba gợi ý TF-IDF với nhãn gốc. Ghi lỗi đọc riêng với sai ký tự OCR. Các nhóm chứa nội dung khác nhau nên không dùng để kết luận định dạng nào tốt hơn. Không tính vào UAT thật.

## Quyết định · TC28.2 và TC18.1–2

- Đối chiếu đúng SHA và CI. Chạy [acceptance.py](acceptance.md) chỉ trên máy được phép. Lưu JSON máy đích thành target.json bên cạnh các mẫu đã điền. Kiểm tra DNS, proxy, chuỗi chứng chỉ, phiên, phân quyền giữa hai User và Admin, khối lượng thư viện và ngưỡng p95 cho từng đường dẫn. Không dùng kết quả localhost thay máy đích.
- Thực hiện [diễn tập sạch](ops26.md) với bản sao cùng mốc. Kiểm tra tệp, nhãn, dự đoán, các lần rút quyền, khóa và xóa sau mốc. So giây phục hồi và khoảng dữ liệu mất với RTO/RPO đã thống nhất. Ghi chi phí và ngân sách cùng kỳ theo USD. Duyệt thời hạn giữ bản sao, người chịu trách nhiệm và cách xác nhận xóa. Không tự xóa.
- Điền review.json bằng chứng đã kiểm tra, giữ null nếu chưa biết. Chạy từ gốc kho với SHA đầy đủ. Lệnh chỉ đọc dữ liệu cục bộ và không in tên máy hoặc từng bản ghi.

~~~bash
python scripts/review28.py <SHA> --evidence ../private-uat
~~~

Thiếu mục hoặc vượt ngưỡng trả HOLD và mã 1. Dữ liệu nhập sai cần sửa trước khi xem xét. Khi đủ điều kiện, REQUIRES_OWNER_REVIEW vẫn yêu cầu đối chiếu bản gốc, ý kiến độc lập và phê duyệt của chủ dự án. Công cụ chỉ kiểm tra các giá trị đã khai báo. Không tự xác thực nguồn bằng chứng, tạo tag, mở lưu lượng hay cấp tài nguyên.
