# Tiếp theo

## Sprint 44

Đánh giá riêng trường hợp phủ định nhiều lớp, OCR mất cả dấu câu và tài liệu nhiều chủ đề có phép. Đối chiếu người gắn nhãn độc lập, không dùng blind44 để tuyên bố chất lượng trên hồ sơ thật.

## Sprint 43

Kiểm tra thêm ca mất xuống dòng, nhãn thừa ở văn bản một chủ đề và phủ định trên hồ sơ đa nhãn có phép. Cần đánh giá chéo và bộ kiểm tra mới trước khi áp dụng hiệu chuẩn.

## Sprint 42

Đo lại độ bao phủ trên hồ sơ đa nhãn có phép, có hai người gán nhãn. Phân tích ca bỏ sót và hiệu chuẩn độc lập trước khi dùng mức căn cứ để tự động quyết định. Giữ mở UAT.

## Sprint 41

Đánh giá độc lập nhãn phụ ở Giáo dục và Nhân sự. Đo công sửa nhãn trên tệp có phép, kiểm tra phủ định và bản scan trước khi quyết định triển khai.

## Sprint 40

Ưu tiên giảm 22 nhãn bỏ sót trên vi94. Đo lại trên tập độc lập có phép, kiểm tra PDF scan và câu hỏi thiếu thông tin. Hoàn thiện UAT và hồ sơ máy đích trước khi đề nghị phát hành.

Kiểm tra main có đủ S36–39 sau khi duyệt. Đo chất lượng nhóm bằng chứng trên dữ liệu được phép. Cần ngân sách và xác nhận trước khi thử nhà cung cấp thật.

Đánh giá trích dẫn, tóm tắt và so sánh trên PDF nhiều trang, OCR và hồ sơ nghiệp vụ có phép.

Đo đề xuất nhóm, trùng và gộp nhãn với tài liệu nghiệp vụ có phép.

Thử riêng cấu hình có và không có E5, đo số nhãn bỏ sót khi bật lịch sử trên tập độc lập.

Đo độ chính xác trên hồ sơ nghiệp vụ có phép, thử hội thoại agent thực và kiểm tra yêu cầu nền tảng cho tùy chọn E5 trước khi đăng.

1. Đối chiếu CI S28, tổ chức thử độc lập 5 người và 30–50 tệp có phép. Cần người khác chạy demo, kiểm tra máy đích, hạn lưu bản sao và chi phí. Không tạo tag khi chưa duyệt. TC25–26 trên AWS thật và mục tiêu RTO/RPO chờ duyệt riêng.
2. Kiểm tra nâng 0020 trên bản sao trước khi triển khai. Giữ TC18.1–3 mở và kiểm tra socket lab109 trước khi dùng lại.