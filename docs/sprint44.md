# Sprint 44 · Nhận diện chủ đề theo ngữ cảnh

## R44.1 · Văn bản mất xuống dòng

Trong **Gợi ý kết hợp** và **Hội thoại tài liệu → Phân loại**, giữ quy tắc hai cụm trên một dòng muộn của Sprint 43. Nếu thiếu xuống dòng, xét thêm câu cuối kết thúc bằng dấu chấm, chấm hỏi hoặc chấm than trong 24.000 ký tự đầu. Chỉ xét văn bản dài ít nhất 300 ký tự, vị trí sau dấu câu trước đó từ 180, độ dài phần cuối 50–240 ký tự kể cả khoảng trắng đầu. Cần ba cụm khác nhau của cùng chủ đề nằm trong cửa sổ 160 ký tự tính theo vị trí bắt đầu. Khi tìm thấy, cũng giữ chủ đề có ba cụm riêng trong 180 ký tự đầu dù E5 bỏ sót.

Quy tắc khôi phục chỉ dùng năm chủ đề có sẵn khi không có mô tả riêng và không có mô hình ML đang hoạt động. Chưa khôi phục các trường hợp OCR mất cả dấu câu hoặc sai chữ. Không sửa văn bản gốc.

## R44.2 · Loại trừ và nhãn thừa

Che phần sau các dấu hiệu như “không đề cập”, “không bao gồm”, “không liên quan”, “không bàn về”, “không xét đến” hoặc “không phải tài liệu về” khi tìm từ khóa. Dừng ở dấu câu kết thúc, chấm phẩy, xuống dòng, từ chuyển ý được hỗ trợ hoặc sau 240 ký tự. Giữ vị trí để trích đúng đoạn gốc. Nếu một chủ đề mặc định chỉ xuất hiện trong phần bị che, hệ thống bỏ qua gợi ý E5 cho chủ đề đó. Mô hình ML và lịch sử riêng vẫn có thể đưa ra đề xuất độc lập.

Giữ các câu thể hiện nghĩa vụ hay trạng thái như “không được vi phạm” và “chưa thanh toán”. Khi một chủ đề có ba cụm khác nhau, lọc nhãn khác chỉ có một cụm xuất hiện sau tín hiệu đầu của chủ đề mạnh. Một nhãn yếu đứng đầu có thể là chủ thể nên được giữ. Quy tắc có thể lọc nhầm chủ đề thật, nhất là câu ghép và phủ định nhiều lớp. Không tự lưu nhãn.

## R44.3 · Đối chứng

So sánh với f33f9ce trên cùng văn bản và cùng bộ nhãn. Không dùng lịch sử riêng hoặc mô hình ML chung. Dùng E5 cục bộ thật. [challenge44](../backend/tests/fixtures/challenge44.jsonl) gồm 20 ca giả lập chốt ở 79206f1 trước khi thay đổi thuật toán. Đây là tập phát triển. [blind44](../backend/tests/fixtures/blind44.jsonl) gồm 15 mẫu khác chốt ở b4250c1 sau khi cố định thuật toán ở ee80c8a. Cả hai do cùng tác giả tạo, chưa có thẩm định độc lập. Tài liệu Wiki41 và Wiki42 được kiểm tra theo mã băm của kho. Tập multi43 có mẫu lặp cấu trúc.

| Tập · chế độ | TP/FP/FN trước → sau | Precision | Recall | Micro-F1 |
|---|---|---|---|---|
| multi43, 15 cặp · E5 | 18/0/12 → 30/0/0 | 100% → 100% | 60% → 100% | 0,7500 → 1,0000 |
| multi43, đủ 25 tệp · E5 | 21/0/14 → 33/0/2 | 100% → 100% | 60% → 94,29% | 0,7500 → 0,9706 |
| challenge44 · E5 | 16/10/4 → 20/1/0 | 61,54% → 95,24% | 80% → 100% | 0,6957 → 0,9756 |
| challenge44 · Từ vựng | 16/12/4 → 20/0/0 | 57,14% → 100% | 80% → 100% | 0,6667 → 1,0000 |
| wiki41 · E5 | 36/2/4 giữ nguyên | 94,74% | 90% | 0,9231 |
| wiki42 · E5 | 21/3/4 giữ nguyên | 87,50% | 84% | 0,8571 |
| vi94 test · E5 | 26/2/6 giữ nguyên | 92,86% | 81,25% | 0,8667 |
| blind44 · E5 | 13/6/2 → 13/3/2 | 68,42% → 81,25% | 86,67% → 86,67% | 0,7647 → 0,8387 |
| blind44 · Từ vựng | 15/6/0 → 15/2/0 | 71,43% → 88,24% | 100% → 100% | 0,8333 → 0,9375 |

Trong 5 mẫu ngoài phạm vi blind44, E5 từ chối đúng 3 mẫu, từ vựng từ chối đúng 4. Vi94 test với từ vựng vẫn có 27/0/5. Không dùng các tỷ lệ này để dự báo hiệu quả trên hồ sơ thật.

## R44.4 · Hiệu chuẩn ngoại tuyến

Chia 75 tài liệu Wiki41 và Wiki42 thành năm phần với hạt giống 44. Toàn bộ gợi ý của một tài liệu cùng thuộc một phần. Với mỗi lượt, ước lượng trên bốn phần rồi tính Brier trên phần còn lại, lấy trung bình theo số gợi ý. So sánh mốc cố định, ước lượng từng mức đã làm trơn của Sprint 43 và hồi quy đẳng điệu có trọng số bằng số mẫu mỗi mức cộng 4. Sau đó dùng cả 75 tài liệu để ước lượng và đo riêng trên blind44. Chỉ chấm nhãn được gợi ý. Brier càng thấp càng tốt.

| Chế độ và tập | Cố định | Làm trơn | Đẳng điệu |
|---|---:|---:|---:|
| Từ vựng · Đánh giá chéo | 0,16045 | 0,16997 | 0,16449 |
| E5 · Đánh giá chéo | 0,07585 | 0,07475 | 0,07512 |
| Từ vựng · blind44 | 0,11104 | 0,09315 | 0,09412 |
| E5 · blind44 | 0,16113 | 0,16886 | 0,16008 |

Cải thiện không nhất quán. Giữ thang căn cứ hiện tại trên website, chưa hiển thị xác suất hiệu chuẩn hoặc tự động gắn nhãn. Tiếp tục nghiệm thu trên tài liệu nghiệp vụ có phép trước khi phát hành.

## Tái lập

Dùng hai thư mục nguồn đã xác minh theo [Sprint 42](sprint42.md) ngoài Git. Trong backend chạy các lệnh sau. Bỏ --e5-dir nếu chỉ đo từ vựng.

```sh
python -m app.scripts.evaluate44 --wiki41 /tmp/wiki41 --wiki42 /tmp/wiki42 --e5-dir /path/to/e5
python -m pytest -q tests/test_sprint44.py
```
