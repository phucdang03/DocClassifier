# Sprint 23 · Trợ lý gọi công cụ và lập kế hoạch

Cơ sở main 2eaf0af sau PR #17. Nhánh chuẩn bị feat/sprint-23. Mục tiêu của Sprint 23 là giúp người dùng kiểm tra từng thay đổi dự kiến trước khi quyết định. Xử lý xác nhận và thực thi thuộc Sprint 24.

## Điểm bắt đầu

Dùng backend/app/api/routes/answers.py và services/answers.py để đối chiếu quyền mở nguồn, phiên bản văn bản và giới hạn trích dẫn. Kiểm tra cách services/semantic.py lọc chủ và tài liệu đang hiển thị. Dùng cơ chế hạn mức đã có trong services/provider.py khi cần gọi mô hình. Đầu tiên chạy bằng trình giả lập với dữ liệu tự soạn. Giữ nguyên mặc định tắt dịch vụ trả phí.

## Thứ tự triển khai và điều kiện nghiệm thu

| Mã | Phần cần làm | Bằng chứng cần lưu |
| --- | --- | --- |
| R23.1 | Chỉ đăng ký search_documents, get_document_content và list_labels. Kiểm tra schema chặt, cấm trường thừa, lấy chủ từ phiên và kiểm tra quyền lại mỗi lần đọc. Nội dung tệp chỉ là dữ liệu. | TC23.1a–g ghi tên công cụ, mã yêu cầu, số kết quả và kết quả kiểm tra quyền. Không trả đoạn của B, tệp trong thùng rác hoặc làm theo lệnh trong ghi chú. |
| R23.2 | Dựng bản xem trước cho create_label, assign_labels, move_document. Hiển thị từng tệp, giá trị cũ, giá trị dự kiến và lý do bỏ qua. Hỏi lại trường hợp mơ hồ. | TC23.2a–b chụp bản xem trước, đối chiếu nhãn, liên kết, thư mục, phiên bản và tệp trước và sau. Không có thao tác ghi nghiệp vụ, kể cả khi người dùng yêu cầu thực hiện ngay. |
| R23.3 | Từ chối công cụ lạ, dừng lặp theo tên và đối số chuẩn hóa. Kiểm tra số bước, thời gian và dự toán trước mỗi lần gọi. | TC23.3a–e đo số lần gọi thật bằng giả lập và ghi lý do dừng. Không ghi token, khóa, toàn văn hoặc đối số nhạy cảm. |

## Bộ mẫu

Từ gốc dự án chạy python docs/sprint23/check_cases.py. Tệp cases.json gồm hai chủ, sáu tài liệu và 14 kịch bản. Mỗi dòng trong cases gồm mã, loại yêu cầu, đầu vào và điều kiện mong đợi. Các mục preview, repeat, budget mô tả kịch bản kiểm thử, không đăng ký chúng làm công cụ đọc. Ánh xạ ID mẫu sang ID do DB thử cấp. Dùng bộ nhãn cá nhân riêng cho mỗi chủ và tạo trước thư mục Nhà ở của A. Giới hạn hai bước trong TC23.3c chỉ phục vụ phép thử.

Script kiểm tra tính nhất quán của dữ liệu đầu vào. Chưa có API trợ lý thực thi các ca này. Khi triển khai, viết kiểm thử API trên schema tạm và Playwright cho bảng xem trước. Thêm trường hợp chủ đưa tệp vào thùng rác hoặc sửa OCR giữa lần tìm và lần đọc. Từ chối đọc bản cũ và yêu cầu lập lại kế hoạch. Giữ kiểm thử hồi quy TC21 và TC22.

## Tài liệu liên quan

[Lộ trình](../memory/ROADMAP.md) · [Thiết kế](../ai-platform.md) · [Kiểm tra trước Sprint 23](VERIFICATION.md)
