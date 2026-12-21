# Kho riêng và dữ liệu huấn luyện

Sprint 11 · R11.1–R11.3 · Alembic 0012

## Dành cho chủ kho

**Lưu nhãn** để giữ kết quả riêng. Khi chọn **Gửi duyệt** hoặc xác nhận phản hồi AI, bạn cho phép Admin đọc toàn bộ văn bản trích xuất và nhãn của bộ đang chọn. Sau khi được duyệt độc lập, mẫu có thể được sao chép vào dataset, xuất JSONL và dùng để huấn luyện. Nếu không có quyền chia sẻ văn bản, hãy hủy hộp thoại và lưu nhãn thủ công.

| Nơi truy cập | Chủ kho | Người dùng khác | Admin khác |
|---|---|---|---|
| Tài liệu gốc, tên tệp, nội dung, lịch sử, dự đoán | Có | 404 | 404 |
| Danh sách, hoạt động và tiến độ | Kho của mình | Kho của mình | Kho của mình |
| Bản gửi chờ duyệt | Xem ở tài liệu của mình | Không | Xem bản đã chia sẻ, duyệt hoặc trả lại |
| Bản chụp đã tạo từ mẫu hợp lệ | Chỉ khi là Admin | Không | Xem mẫu và xuất nếu đã đóng băng |

Chủ kho có thể **Mở lại** kèm lý do để sửa nhãn. Việc này đóng quyền xem trong hàng chờ và loại bản đó khỏi những lần dựng mới cho đến khi gửi và duyệt lại. Mở lại không xóa bản chụp đã tạo, bản xuất hay mô hình đã huấn luyện. Việc rút quyền và theo dõi các phiên bản chịu ảnh hưởng thuộc R12.3. Tệp được dataset tham chiếu vẫn có thể bị chặn xóa.

## Dành cho Admin và người tích hợp

1. Chọn đúng bộ nhãn rồi vào **Gán nhãn & duyệt → Bản gửi huấn luyện**. Hàng chờ độc lập nằm ở `GET /api/reviews?label_set_id=1`. Danh sách chỉ trả mã tài liệu và revision. Hàng chờ duyệt không liệt kê các bản do chính Admin đó gửi.
2. Đọc `GET /api/reviews/15?label_set_id=1` cho tài liệu mẫu 15. Chỉ trả văn bản, tên nhãn, mã và revision. Tên tệp, ghi chú cá nhân, các bộ khác, lịch sử và dự đoán vẫn nằm trong kho riêng. Thông tin nhận dạng nằm trong chính văn bản vẫn được chia sẻ.
3. Dùng [API kiểm duyệt](annotations.md) với đúng revision. Quyết định chỉ trả mã, revision và trạng thái. Lý do trả lại là bắt buộc. Tự duyệt bị chặn, kể cả khi người gửi là Admin.
4. Khi gửi qua `/submit` hoặc [phản hồi AI](feedback.md), ứng dụng phải nhận xác nhận của chủ kho trước khi truyền `"share_for_training": true`. Nếu thiếu, sai kiểu hoặc từ chối, API trả 422. Dùng `PUT /api/documents/15/labels?label_set_id=1` để lưu riêng. Đừng tự thêm cờ đồng ý cho các client cũ.

Quyền áp dụng tại API theo tài khoản đã xác thực. Tài khoản vận hành máy chủ, cơ sở dữ liệu, bản sao lưu và quy trình [khôi phục qua Admin](account-security.md) vẫn cần được kiểm soát riêng.

## Nâng cấp từ GitHub 0011

1. Dừng ghi, sao lưu đồng bộ PostgreSQL và storage theo [quy trình vận hành](operations.md). Kiểm tra bản sao trước. So sánh kết quả các truy vấn chỉ đọc dưới đây trước và sau khi nâng.

~~~sql
SELECT version_num FROM alembic_version;
SELECT count(*) FROM documents;
SELECT count(*) FROM document_contents;
SELECT count(*) FROM annotation_events;
SELECT count(*) FROM dataset_items;
SELECT count(*) FROM model_versions;
~~~

2. Nếu revision là `0007`, kiểm tra bảng `deployment_events` và các cột duyệt của `document_annotations`. Bản Cloud cùng số dùng trạng thái `saved` và thiếu cấu trúc này. Alembic trực tuyến dừng trước khi áp dụng migration. Giữ nguyên bản Cloud, lập kế hoạch chuyển đổi riêng trên bản sao. Không dùng `stamp`.
3. Thực hiện [các lệnh nâng cấp](../README.md#nâng-cấp-lên-schema-0012). Kiểm tra `alembic current` trả `0012 (head)`, `alembic check` không phát hiện thay đổi và đối chiếu tệp trong storage. Nâng giao diện và API cùng đợt.
4. Các sự kiện cũ có `annotation_events.shared_text_sha256` rỗng. Chỉ sự kiện gửi mới có xác nhận mới lưu dấu kiểm tra văn bản. Các phiên bản cũ có `dataset_versions.source_verified=false`. API không liệt kê, xuất, huấn luyện hay trả chỉ số từ các phiên bản này. Không gán quyền hàng loạt từ trạng thái `approved`.
5. **Chuẩn bị thay mô hình trước khi chuyển lưu lượng.** Mô hình cũ vẫn có thể mang trạng thái `active` trong lịch sử triển khai nhưng kiểm tra sẵn sàng và dự đoán sẽ trả 409 nếu nguồn bị cách ly. Chủ kho mở lại, gửi mẫu có phép và nhờ Admin độc lập duyệt. Tạo [phiên bản dữ liệu mới](datasets.md), đóng băng, [huấn luyện](training.md), [kích hoạt](deployment.md) và kiểm tra `GET /api/label-sets/1/deployment/readiness` cho từng bộ. Dữ liệu DEMO mới chỉ dùng để thử.
6. Thử đăng nhập với hai chủ kho và một Admin. Kiểm tra 404 khi mở tài liệu khác chủ, kết quả tìm kiếm và lịch sử riêng, sau đó thử một bản gửi có phép. Khi cần phục hồi, dùng cặp database và storage đã kiểm chứng. Hạ về 0011 làm mất dấu chia sẻ và khôi phục cơ chế quyền cũ.

## Kiểm thử

- TC11.1 và TC11.2 có trong `backend/tests/test_privacy.py`, các kiểm thử tài liệu, gán nhãn, dự đoán, phản hồi và `frontend/tests/dashboard.spec.js`.
- TC11.3 dùng `backend/tests/verify_postgres.py` trên PostgreSQL thử nghiệm tách biệt. Một schema đi qua chuỗi GitHub đến 0011 rồi 0012. Schema khác mô phỏng dấu hiệu không tương thích của Cloud 0007 để kiểm tra việc dừng nâng cấp.
