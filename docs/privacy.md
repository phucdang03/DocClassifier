# Kho riêng và dữ liệu huấn luyện

**Sprint 14** · [Khám phá](discovery.md) xử lý tại máy chủ ứng dụng. Không lưu gợi ý khi xem. Xác nhận chỉ thêm nhãn vào kho riêng và giữ lịch sử, không tự gửi duyệt.

## Bộ cá nhân và bộ chung

Từ 0014, các bộ cũ giữ phạm vi chung. GET /api/label-sets trả các bộ chung và bộ của tài khoản hiện tại. POST nhận `scope` bằng `personal` hoặc `shared`. Khi bỏ qua trường này, User tạo bộ riêng và Admin tạo bộ chung để tương thích ứng dụng cũ. Máy chủ xác định chủ sở hữu. Kể cả Admin cũng không được đọc danh mục riêng của tài khoản khác.

Tên bộ duy nhất trong từng phạm vi chủ sở hữu, tên nhãn duy nhất trong từng bộ. Khi tạo hoặc đổi tên, hệ thống chuẩn hóa Unicode NFKC, gộp khoảng trắng và so sánh không phân biệt hoa thường. Nhãn đã ẩn vẫn giữ tên và liên kết. Khôi phục để dùng lại. Bộ riêng không gửi duyệt hoặc dùng cho huấn luyện chung.

Dừng tất cả phiên bản ứng dụng cũ trước khi nâng cấp. Không hạ schema nếu có bộ riêng. Khi cần khôi phục, dùng bản sao đồng bộ đã xác minh và đối chiếu các thay đổi sau mốc sao lưu.

TC13.1–3 nằm trong `backend/tests/test_personal_sets.py`, `backend/tests/verify_postgres.py` và `frontend/tests/dashboard.spec.js`.

Sprint 11–13 · Quyền riêng tư · Alembic 0014

## Dành cho chủ kho

Dùng **Lưu nhãn** khi tự chọn nhãn hoặc **Lưu nhãn vào kho riêng** sau khi xem gợi ý AI. Các thao tác chỉ thay thế nhãn trong bộ đang chọn. Bạn có thể chỉnh sửa tiếp ngay cả khi có bản đang chờ duyệt hoặc đã được duyệt.

| Nơi truy cập | Chủ kho | Người dùng khác | Admin khác |
|---|---|---|---|
| Tài liệu gốc, tên tệp, nội dung, lịch sử, dự đoán | Có | 404 | 404 |
| Danh sách, hoạt động và tiến độ | Kho của mình | Kho của mình | Kho của mình |
| Bản gửi chờ duyệt | Xem ở tài liệu của mình | Không | Xem bản đã chia sẻ, duyệt hoặc trả lại |
| Bản chụp đã tạo từ mẫu hợp lệ | Chỉ khi là Admin | Không | Xem mẫu và xuất nếu đã đóng băng |

## Chia sẻ và rút quyền

1. Trong **Gán nhãn**, lưu các thay đổi rồi chọn **Chia sẻ để huấn luyện**. Đọc lại văn bản, các nhãn và phạm vi sử dụng trước khi chọn **Đồng ý và gửi duyệt**. Mỗi tài liệu có tối đa một bản gửi đang chờ hoặc đã duyệt trong mỗi bộ.
2. Ví dụ, bạn chia sẻ bản có nhãn *Hợp đồng* rồi thêm *Nhân sự* vào kho riêng. Admin chỉ thấy *Hợp đồng*. Bản được duyệt giữ nhãn này ngay cả khi bạn tiếp tục sửa kho riêng.
3. Để dừng chia sẻ, chọn **Rút quyền huấn luyện → Xác nhận rút quyền**. Quyết định áp dụng cho mọi lần gửi của tài liệu trong bộ đó, kể cả các bản đã mở lại ở 0012. Hàng chờ và lần tạo dữ liệu tiếp theo loại bỏ mẫu. Những bộ nhãn khác vẫn giữ nguyên.
4. Khi muốn đóng góp lại, hãy gửi bản mới và chờ duyệt độc lập. Phiên bản cũ vẫn bị cách ly.

**Giới hạn.** Rút quyền giữ lại nhãn cá nhân, lịch sử, bản chụp dữ liệu và tệp mô hình để đối chiếu. Hệ thống chưa tự xóa theo thời hạn. Các tệp đã tải ra ngoài và bản sao lưu ngoài ứng dụng cần được xử lý riêng. Tài liệu còn được dataset tham chiếu bị chặn [xóa hẳn](lifecycle.md).

## Dành cho Admin và người tích hợp

1. Chọn đúng bộ nhãn rồi vào **Gán nhãn & duyệt → Bản gửi huấn luyện**. Hàng chờ độc lập nằm ở `GET /api/reviews?label_set_id=1`. Danh sách chỉ trả mã tài liệu và revision. Hàng chờ duyệt không liệt kê các bản do chính Admin đó gửi.
2. Đọc `GET /api/reviews/15?label_set_id=1` cho tài liệu mẫu 15. Chỉ trả văn bản, tên nhãn, mã và revision. Tên tệp, ghi chú cá nhân, các bộ khác, lịch sử và dự đoán vẫn nằm trong kho riêng. Thông tin nhận dạng nằm trong chính văn bản vẫn được chia sẻ.
3. Dùng [API kiểm duyệt](annotations.md) với đúng revision. Quyết định chỉ trả mã, revision và trạng thái. Lý do trả lại là bắt buộc. Tự duyệt bị chặn, kể cả khi người gửi là Admin.
4. Với [phản hồi AI](feedback.md), bỏ `share_for_training` hoặc đặt `false` để lưu riêng. Chỉ gửi `true` sau khi chủ kho đã xác nhận. API `/submit` vẫn yêu cầu `true`. Dùng PUT để lưu nhãn thủ công theo bộ.
5. Đọc `GET /api/documents/15/annotations/1` để lấy `revision` cá nhân, `contribution` và `can_withdraw`. Gọi `POST /api/documents/15/annotations/1/withdraw` với `{"expected_revision":5}` nếu 5 là lần sửa mới nhất. Nếu đã có thay đổi, API trả 409. Đọc lại trước khi quyết định tiếp. API `/reopen` cũ chỉ dừng dùng bản gửi cho lần dựng mới, không cách ly dataset cũ. Dùng `/withdraw` để rút quyền.
6. Sau khi rút, `GET /api/datasets/{id}/versions` trả `withdrawal_affected=true` trên các phiên bản liên quan. Không thể đọc mẫu, xuất, đóng băng hoặc huấn luyện các phiên bản đó. Admin cần tạo phiên bản mới từ nguồn hợp lệ, huấn luyện và kích hoạt mô hình thay thế. Mô hình đang có tên trong lịch sử triển khai sẽ bị chặn dự đoán và báo trạng thái tạm ngừng. Nếu quyền bị rút trong khi huấn luyện, hệ thống kiểm tra lại trước khi lưu mô hình.

Quyền áp dụng tại API theo tài khoản đã xác thực. Tài khoản vận hành máy chủ, cơ sở dữ liệu, bản sao lưu và quy trình [khôi phục qua Admin](account-security.md) vẫn cần được kiểm soát riêng.

## Nâng cấp từ GitHub 0012 hoặc cũ hơn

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
3. Thực hiện [các lệnh nâng cấp](../README.md#nâng-cấp-lên-schema-0017). Kiểm tra `alembic current` trả `0017 (head)`, `alembic check` không phát hiện thay đổi và đối chiếu tệp trong storage. Nâng giao diện và API cùng đợt.
4. Migration 0013 liên kết bản gửi với sự kiện có xác nhận từ 0012 và quyết định duyệt tương ứng. Bản đã mở lại hoặc bị trả lại không tự quay lại hàng chờ. Các sự kiện trước 0012 thiếu dấu xác nhận và dataset chưa xác minh vẫn bị cách ly. Không tự cấp quyền dựa trên trạng thái duyệt.
5. Kiểm tra `GET /api/label-sets/1/deployment/readiness` cho từng bộ. Nếu mô hình dùng dữ liệu trước 0012 chưa xác minh, hãy tạo [dataset hợp lệ](datasets.md), [huấn luyện](training.md) và [kích hoạt](deployment.md) mô hình mới.
6. Thử bằng hai chủ kho và một Admin. Xác minh sửa riêng, duyệt đúng bản gửi và rút quyền trên dữ liệu mẫu. Khi cần phục hồi, kiểm tra quyền đã rút kể từ lúc sao lưu trước khi mở lưu lượng. Hạ về 0012 sẽ mất lịch sử quyền trong bảng mới và bỏ liên kết giữa mẫu với lần gửi. Migration hạ cấp giữ các dataset bị ảnh hưởng ở trạng thái chưa xác minh.

## Kiểm thử

- TC11.1 và TC11.2 có trong `backend/tests/test_privacy.py`, các kiểm thử tài liệu, gán nhãn, dự đoán, phản hồi và `frontend/tests/dashboard.spec.js`.
- TC11.3 dùng `backend/tests/verify_postgres.py` trên PostgreSQL thử nghiệm tách biệt. Một schema đi qua chuỗi GitHub đến 0011 rồi 0014. Schema khác mô phỏng dấu hiệu không tương thích của Cloud 0007 để kiểm tra việc dừng nâng cấp.
- TC12.1 và TC12.2 có trong `tests/test_feedback.py`, `tests/test_annotations.py` và `tests/verify_postgres.py` của backend. Ca nâng 0012 giữ lịch sử đủ trạng thái và kiểm tra hai giao dịch sửa cùng revision.
- TC12.3 có trong `backend/tests/test_withdrawal.py` và `frontend/tests/dashboard.spec.js`, gồm rút quyền khi đang chờ, sau khi duyệt, khi huấn luyện và sau khi có mô hình.
