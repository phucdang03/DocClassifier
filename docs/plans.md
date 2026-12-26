# Sprint 24 · Thực thi có xác nhận

## Dùng trên dashboard

Mở Tài liệu → Trợ lý. Điền cụm tìm, nhãn và thư mục dự kiến. Chọn Tìm và xem trước. Thu hẹp số tệp nếu cần, sau đó bấm Tạo bản nháp. Hệ thống đọc lại dữ liệu. Kiểm tra từng dòng trước và sau, đánh dấu đúng các tệp muốn đổi. Mỗi bản nháp có hạn 15 phút kể từ lúc tạo.

1. Xác nhận số tệp đã chọn. Bước này khóa lựa chọn. Có thể hủy khi chưa chạy.
2. Bấm Thực hiện kế hoạch để ghi. Chỉ thêm nhãn và chuyển thư mục. Tạo nhãn mới trong bộ đích nếu được phép và ít nhất một tệp được gán thành công. Thay đổi nhãn dùng quy trình gán thủ công hiện hành, có lịch sử và có thể đưa trạng thái gán nhãn về nháp.
3. Xem số thành công và kết quả từng tệp. Mở Lịch sử kế hoạch để xem 30 bản gần nhất. Nếu mất kết nối, chọn đúng mã kế hoạch đã xác nhận để tiếp tục. Bản nháp chưa xác nhận đã đóng cần tạo lại để xem và duyệt.
4. Tệp đã đổi cần kế hoạch mới. Tệp vào thùng rác hoặc không còn quyền bị bỏ qua. Chỉ thử lại tệp chưa xong và lỗi ghi trong thời hạn. Hủy không hoàn tác thay đổi đã ghi.

## API và lưu trữ

POST /api/plans nhận đầu vào tương tự /api/agent/preview. Máy chủ tính lại các thao tác và chỉ nhận tệp có thay đổi. Bản xem trước không tự ghi. Các URL sau dùng tiền tố /api/plans/{id} của chủ kế hoạch.

- POST /confirm nhận version và document_ids. Máy chủ xác minh phiên bản, phạm vi và hạn. Chỉ xác nhận lại cùng lựa chọn.
- POST /execute nhận version và key trả từ bước xác nhận. Khóa ràng buộc phiên bản, thời điểm và tập tệp. Mỗi lượt khóa hàng kế hoạch trên PostgreSQL, kiểm tra lại chủ, bộ nhãn, tài liệu, nội dung và revision gán nhãn. Cập nhật từng tệp cùng kết quả trong một giao dịch. Lượt trùng không chạy lại tệp đã xong.
- POST /cancel chỉ hủy trước khi chạy. GET theo ID và GET /api/plans trả trạng thái cho chủ. Không đưa khóa thực thi vào báo cáo hoặc nhật ký.

Alembic 0020 tạo action_plans. Bản ghi giữ chủ, đích nhãn và thư mục, mã tệp, dấu kiểm tra, hạn, thời điểm xác nhận và kết quả. Không lưu toàn văn hay trích đoạn trong bảng này. Hết hạn ngăn thực thi và không tự xóa lịch sử. Chưa có lịch dọn tự động. Không hạ schema nếu còn lịch sử. Sao lưu đồng bộ và thử nâng trên bản sao trước khi triển khai.

Kiểm tra với tests/test_plans.py, tests/verify_postgres.py và frontend/tests/agent.spec.js. Hai yêu cầu đồng thời cần PostgreSQL để kiểm tra khóa hàng.

## Sprint 27 · Kiểm tra và sửa theo lô

Trong Tài liệu → Trợ lý, tìm và xem trước, tạo bản nháp. Chọn tất cả hoặc từng tệp. Bỏ những tệp ngoài phạm vi và kiểm tra số lượng. Sau khi xác nhận, kiểm tra lại danh sách trước khi thực hiện. Các tệp bỏ chọn giữ nguyên. Trạng thái thành công, lỗi ghi, thay đổi dữ liệu, mất quyền và hết hạn được ghi bằng chữ.

Với lỗi ghi dữ liệu, nút Thử lại gọi POST /api/plans/{pid}/retry/{document_id} với version và key của kế hoạch. Máy chủ khóa kế hoạch, kiểm tra chủ sở hữu, hạn, chữ ký và kết quả failed của đúng tệp. Nếu tệp đã hoàn tất hoặc ngoài danh sách xác nhận, yêu cầu hợp lệ về quyền sẽ nhận 409. Nội dung thay đổi cần bản nháp mới. Khi bị gián đoạn, thao tác tiếp tục qua execute vẫn xử lý các tệp pending hoặc failed theo cơ chế Sprint 24.

Trong frontend chạy npm ci, npm run typecheck, npm run build và npm test. TC27.1 đổi kiểu document_ids trên bản sao trong bộ nhớ và đòi hỏi TS2322 tại PlanDetail.tsx. TC27.2–3 dùng máy chủ kiểm thử, cố ý gây lỗi ghi lần đầu cho thu-lai-27.txt. Biến DC_SCREEN_DIR tùy chọn lưu ảnh hai kích thước. Không dùng tệp thật.
