# Khám phá nhãn khi chưa có mô hình

## Dùng thử với tài khoản mới

1. Tải tệp TXT chứa hai dòng “HỢP ĐỒNG THUÊ NHÀ” và “Tiền đặt cọc được thanh toán”. Mở tài liệu khi trích xuất xong. Trong **Gán nhãn**, chọn **Khám phá**.
2. Đọc đoạn nguồn. Chọn cụm từ đầu tiên, sửa thành “Thuê căn hộ”. Bỏ chọn các cụm khác. Nếu đang ở bộ chung, nhập tên bộ cá nhân mới, ví dụ “Nhà ở”. Chọn **Tạo bộ và lưu nhãn**. Trang sẽ chuyển sang bộ vừa tạo.
3. Để dùng lại bộ riêng đã có, chọn tên trong **Lưu vào bộ cá nhân** sau khi sửa cụm từ ở bộ chung, rồi bấm **Lưu gợi ý đã chọn**. Không cần đổi bộ ở đầu trang. Có thể chọn cả nhãn có sẵn lẫn cụm từ mới trong bộ cá nhân. Trong bộ chung, lưu nhãn có sẵn và tạo bộ riêng là hai thao tác tách biệt.
4. Chọn **Bỏ qua tất cả** để đóng gợi ý. Nếu văn bản hoặc bộ nhãn bị sửa ở tab khác, máy chủ từ chối lưu và ô nhập vẫn giữ tên đã sửa. Kiểm tra lại bộ đích. Nếu cần tải lại trang để xem văn bản mới, hãy sao chép tên trước vì bản nháp chỉ nằm trong trang hiện tại.

## Hoạt động và quyền riêng tư

- R14.1 lấy tối đa ba cụm 2–5 từ, ưu tiên đầu văn bản, ranh giới cụm và số lần lặp. Khi tìm cụm từ, bỏ qua quốc hiệu và tiêu ngữ chuẩn ở đầu văn bản. Giữ nguyên nội dung nguồn và đầu vào TF-IDF. Các cụm được kèm trích đoạn. Văn bản ít thông tin có thể không có gợi ý. Kiểm tra lại tên riêng và thông tin nhạy cảm trước khi lưu.
- R14.2 dùng TF-IDF và cosine trên từ đơn và cặp từ. Tên nhãn được lặp hai lần để tăng trọng số so với mô tả. Chỉ xếp hạng nhãn đang bật trong bộ được phép. Trả tối đa ba nhãn có điểm dương. Điểm thể hiện mức trùng từ vựng, không phải xác suất đúng. Giao diện bỏ qua nhãn đã gán. Chỉ phân tích 24.000 ký tự đầu và 600 ký tự đầu mỗi mô tả, nên có thể bỏ sót nội dung hoặc từ đồng nghĩa.
- R14.3 không lưu nội dung gợi ý khi xem. Khi xác nhận, hệ thống giữ các liên kết cũ và thêm lựa chọn vào lịch sử gán nhãn. Tên mới chỉ tạo trong bộ cá nhân. Khi một tên bị trùng, toàn bộ lần lưu bị hủy. Không gửi dữ liệu cho dịch vụ bên ngoài hoặc vào tập huấn luyện.

## API

GET `/api/documents/{document_id}/discovery/{label_set_id}` trả `version`, `revision`, `phrases`, `matches`, `truncated`. Lấy revision hiện hành từ chi tiết gán nhãn. POST cùng đường dẫn với dữ liệu đã xác nhận, ví dụ khi đang ở bộ chung chưa có nhãn phù hợp.

```json
{
  "version": "<giá trị version vừa nhận>",
  "expected_revision": 0,
  "label_ids": [],
  "names": ["Thuê căn hộ"],
  "new_set": "Nhà ở"
}
```

Để lưu cụm từ từ bộ chung sang bộ cá nhân đã có, gọi GET cùng tài liệu với ID bộ đích. Thay `new_set` bằng `destination` gồm `id`, `version` và `revision` của bộ đích. POST đến bộ nguồn với `version` và `expected_revision` của nguồn. Chỉ gửi `names`, không chuyển ID nhãn giữa các bộ.

Bỏ cả hai trường đích nếu đang lưu vào bộ đã chọn. POST trả label_set_id đích. Máy chủ khóa tài liệu và đối chiếu revision, dấu kiểm tra toàn văn cùng danh mục nhãn đang bật. Trả 409 khi dữ liệu cũ, 404 khi tài liệu hoặc bộ không thuộc phạm vi truy cập. Riêng Khám phá không thêm migration. Thư viện yêu cầu 0015.

## TC14.2 · Đo trên Linux CPU

16 câu tự soạn, mỗi câu có một nhãn đúng trong 8 nhãn. Có 8 câu gần với mô tả và 8 câu diễn đạt khác. Mỗi phương pháp chạy một lần trong tiến trình riêng. Độ phủ là tỷ lệ câu có ít nhất một kết quả. Hit@3 là tỷ lệ câu có nhãn đúng trong ba kết quả đầu, tính cả câu bỏ trống.

| Phương pháp | Độ phủ | Hit@3 | CPU cho 16 câu | RAM đỉnh | Khởi tạo |
|---|---:|---:|---:|---:|---:|
| TF-IDF | 13/16 | 12/16 | 42,43 ms | 104,4 MiB | 1,155 s |
| multilingual-e5-small ONNX | 16/16 | 16/16 | 302,34 ms | 1.226,3 MiB | 2,094 s |

CPU chỉ tính vòng truy vấn. Khởi tạo tính thời gian thực, gồm tạo trước vector nhãn E5. TF-IDF tính lại theo từng văn bản. RAM gồm cả khởi tạo. E5 luôn trả ba nhãn, chưa có ngưỡng từ chối. Mẫu nhỏ, không có tài liệu ngoài chủ đề và chưa đánh giá độ chính xác trên kho thực. TF-IDF được dùng mặc định vì dùng lại thư viện hiện tại và cần ít bộ nhớ. E5 chỉ dùng trong phép đo riêng.

### Chạy lại

Từ backend trên Linux với môi trường dev đã khóa phiên bản, chạy lệnh đầu tiên để đo TF-IDF. Để đo E5 dùng môi trường thử độc lập có thêm onnxruntime 1.22.1 và tokenizers 0.21.4. Tải [model.onnx](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/model.onnx) và [tokenizer.json](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/tokenizer.json) vào cùng thư mục ngoài Git.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
python -m app.scripts.benchmark_discovery
python -m app.scripts.benchmark_discovery --e5 /path/to/e5
```

SHA-256 của hai tệp đã đo

```text
ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665  model.onnx
0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39  tokenizer.json
```

Đối chiếu TC14.1–3 trong `backend/tests/test_discovery.py` và `frontend/tests/dashboard.spec.js`.
