# Trợ lý lập kế hoạch · Sprint 23

Mở Tài liệu → Trợ lý. Chọn bộ nhãn trên thanh điều hướng. Thử “Tìm hợp đồng thuê nhà”, chọn một số tệp rồi nhập nhãn và thư mục dự kiến. Bấm xem trước. Kiểm tra tên, đoạn trích, nhãn và thư mục trước và sau. Chưa thay đổi tài liệu khi xem trước. Xem [xác nhận và thực thi](plans.md) khi muốn áp dụng.

Có thể để trống hai ô đích và dùng câu lệnh theo mẫu.

- Chuyển hợp đồng thuê nhà vào thư mục Nhà ở
- Gán nhãn Nhà ở cho hợp đồng thuê nhà
- Gán nhãn Nhà ở rồi chuyển các hợp đồng thuê nhà vào thư mục Nhà ở
- Tạo nhãn Thuê dài hạn và gán cho tệp 11

Số 11 là ID minh họa. Dùng ID trong danh sách của bạn. Nhãn mới chỉ đề xuất khi có tệp phù hợp và người dùng có quyền tạo nhãn trong bộ đang chọn. Đổi sang bộ cá nhân nếu cần. Kiểm tra lại kết quả khi đổi đích.

## Giới hạn và quyền

Bộ phân tích mẫu câu chạy cục bộ, tìm cụm từ trong tên và nội dung, tối đa 10 tệp đã trích xuất mới nhất và 500 nhãn trong bộ. Không gọi dịch vụ AI bên ngoài. Trích đoạn không được diễn giải thành lệnh. Tệp được chọn không còn khớp phải kiểm tra lại. Dữ liệu có thể thay đổi sau khi xem. Sprint 24 bổ sung [xác nhận và thực thi](plans.md).

POST /api/agent/preview nhận query, label_set_id, label, folder và document_ids tùy chọn ngoài query. POST /api/agent/tools nhận calls gồm name và arguments. Chỉ có search_documents (query), get_document_content (document_id, có thể kèm query và revision), list_labels (label_set_id, mặc định 1). Máy chủ lấy chủ tài khoản từ phiên, kiểm tra lại khi đọc. Không ghi toàn văn trong trace. Mã dừng tool, duplicate, step_limit, timeout hoặc cost đi kèm lý do và kết quả rỗng.

AGENT_MAX_STEPS mặc định 12, AGENT_TIMEOUT_SECONDS mặc định 8. Kiểm tra thời gian trước và sau mỗi lệnh, không ngắt SQL đang chạy. AGENT_BUDGET_MICRO_USD mặc định 0. Ba công cụ cục bộ đều có chi phí 0. Kiểm thử dự toán dương dùng giả lập. Giới hạn áp dụng trên từng yêu cầu. API thực thi tách riêng dưới /api/plans.

## Kiểm thử

Trong backend chạy pytest tests/test_agent.py trên DB tạm. Trong frontend chạy Playwright với tests/agent.spec.js. Xem thêm [bộ mẫu](sprint23/PLAN.md). Không cần migration mới.
