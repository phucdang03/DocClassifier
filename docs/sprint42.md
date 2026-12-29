# Sprint 42 · Độ tin cậy của gợi ý và độ chính xác phân loại

**Giữ chế độ người dùng xác nhận.** Trên wiki42, cả hai cách đều từ chối 10/10 bài ngoài năm chủ đề. Với E5, số nhãn thừa giảm từ 19 xuống 2 nhưng số nhãn bị bỏ sót tăng từ 3 lên 6. Hoãn phát hành.

## R42.1 · Căn cứ và quyền quyết định

API gợi ý và hội thoại trả confidence theo từng nhãn. high có từ hai loại căn cứ. medium có một loại đạt ngưỡng (tên nhãn nguyên vẹn, mô hình, ít nhất hai cụm khác nhau, hai ví dụ lịch sử hoặc điểm E5 từ 0,85). low có một tín hiệu yếu. Các nguồn có thể tương quan. Giao diện diễn đạt số loại và độ mạnh căn cứ. Không quy đổi sang xác suất.

Trường abstention là weak khi chỉ khớp một phần hoặc bị lọc hết, none khi không có tín hiệu, null khi có gợi ý. Không lập kế hoạch từ nhãn bị loại. Người dùng vẫn tự chọn và lưu.

## R42.2 · Giảm nhãn phụ

Từ 300 ký tự, ưu tiên tên nhãn hoặc cụm bắt đầu trong 180 ký tự đầu (+0,3). Bỏ tên nhãn đơn độc ở phần sau nếu điểm dưới 0,08. Nhãn bổ sung cần nhiều loại căn cứ, xuất hiện ở đầu, có mô hình hoặc ít nhất hai ví dụ lịch sử. Giữ tối đa ba nhãn. Cụm chủ đề chỉ hỗ trợ nhãn E5 đã chọn khi E5 hoạt động và không bổ sung khi có mô hình ML. Quy tắc có thể bỏ qua chủ đề thứ hai xuất hiện muộn.

## R42.3 · Đối chứng

[Danh mục wiki42](../scripts/fixtures/wiki42.json) khóa ở 77c49ab, quy tắc ở 1e6eb64 trước khi đo. Mỗi chủ đề có 5 bài và thêm 10 bài ngoài phạm vi. Kiểm tra trùng tên, phiên bản và SHA-256 với wiki35, wiki41. Đoạn trích tối đa 1.800 ký tự theo [quy trình Sprint 41](sprint41.md). Nguồn là các tác giả Wikipedia tiếng Việt, liên kết oldid và lịch sử từng bài trong danh mục, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Chỉ lưu siêu dữ liệu trong Git. Một người chọn chủ đề chính, chưa có đối soát độc lập. Nhãn phụ hợp lý vẫn có thể bị tính thừa. wiki41 đã dùng trong phát triển.

Không dùng lịch sử hoặc mô hình ML trên hai bộ công khai. So sánh use_precision tắt và bật với cùng đầu vào. Đúng đầu, đúng trọn bộ và trống chỉ tính trong phạm vi. TP, FP và FN tính theo nhãn trên toàn bộ bài, kể cả gợi ý sai ngoài phạm vi.

| Bộ · phương pháp | Đúng đầu | Đúng trọn bộ | Trống trong phạm vi | Từ chối ngoài phạm vi | TP / FP / FN | Precision | Recall | Micro-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wiki42 · Từ vựng S41 | 21/25 | 16/25 | 0 | 1/10 | 24 / 20 / 1 | 0.5455 | 0.96 | 0.6957 |
| wiki42 · Từ vựng S42 | 20/25 | 18/25 | 2 | 10/10 | 22 / 5 / 3 | 0.8148 | 0.88 | 0.8462 |
| wiki42 · E5 S41 | 20/25 | 17/25 | 0 | 1/10 | 22 / 19 / 3 | 0.5366 | 0.88 | 0.6667 |
| wiki42 · E5 S42 | 19/25 | 18/25 | 5 | 10/10 | 19 / 2 / 6 | 0.9048 | 0.76 | 0.8261 |
| wiki41 · Từ vựng S41 | 33/40 | 26/40 | 0 | — | 37 / 18 / 3 | 0.6727 | 0.925 | 0.7789 |
| wiki41 · Từ vựng S42 | 36/40 | 31/40 | 3 | — | 36 / 8 / 4 | 0.8182 | 0.9 | 0.8571 |
| wiki41 · E5 S41 | 32/40 | 28/40 | 0 | — | 33 / 12 / 7 | 0.7333 | 0.825 | 0.7765 |
| wiki41 · E5 S42 | 32/40 | 32/40 | 8 | — | 32 / 0 / 8 | 1 | 0.8 | 0.8889 |

Trên wiki42, nhãn đúng theo mức high / medium / low lần lượt là 8/11, 14/16, không có mẫu với từ vựng và 15/17, 3/3, 1/1 với E5. Chưa chứng minh mức cao đúng thường xuyên hơn. Cả hai giảm một bài đúng đầu so với Sprint 41. Cần đo thêm trên hồ sơ đa chủ đề, các trường hợp phủ định và bộ nhãn riêng.

vi94 có 20 bài test và 32 lượt nhãn. Trước và sau giống nhau. Từ vựng đúng trọn bộ 16 bài (27/0/5 TP/FP/FN), có lịch sử 15 (27/1/5). E5 đúng 12 (26/2/6), có lịch sử 14 (29/3/3).

## R42.4 · Tái lập

Từ thư mục gốc với lxml, dùng thư mục ngoài Git và E5 đã xác minh. Thay 42 bằng 41 với thư mục riêng để đo lại wiki41. Nếu trang nguồn thay đổi, dừng khi sai mã băm.

```sh
python scripts/fetch_wiki41.py /tmp/wiki42 --sprint 42
cd backend
python -m app.scripts.evaluate42 --folder /tmp/wiki42 --sprint 42 --e5-dir /path/to/e5 --details
python -m app.scripts.benchmark_adaptive --e5-dir /path/to/e5
```

Bỏ --e5-dir để chỉ đo từ vựng. Kiểm thử quy tắc, API và thống kê trong tests/test_sprint42.py, giao diện trong frontend/tests/adaptive.spec.js. UAT nghiệp vụ và hiệu chuẩn trên dữ liệu có phép vẫn mở.
