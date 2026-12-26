# Điểm cần theo dõi

- Desktop 26/12/2026. Frontend lab109 tự khởi động lặp, nginx báo /run/docclassifier/edge.sock đang được sử dụng. Kiểm tra tiến trình giữ socket trước khi sửa. Hai luồng Playwright chạy riêng với Vite.

- S22 tìm nội dung tối đa 40 tệp ứng viên và trả 4 trích dẫn. Nhận diện hợp đồng khi thiếu loại đã xác nhận có thể sai. Chưa kiểm chứng với nhà cung cấp thật.

- S21 dùng tập tổng hợp nhỏ. E5 cần khoảng 1,3 GiB RAM trong phép đo, quét chính xác và chưa có chỉ mục gần đúng. Chưa đánh giá trên kho lớn. PDF cũ và bản sửa OCR có thể thiếu số trang.

- S20 chỉ kiểm thử bằng nhà cung cấp giả lập. Chi phí là dự trù theo cấu hình. Trích dẫn khớp không bảo đảm diễn giải đúng. Cần đối chiếu thủ công.

- S19 chỉ giữ bản nháp trong hộp lưu hiện tại. Tải lại trang hoặc đổi bộ trên thanh điều hướng sẽ bỏ bản nháp. Chỉ nhận diện dòng đầu chuẩn, chưa bao phủ lỗi OCR hay tiêu ngữ lặp giữa các trang.

- R18.1 chưa có tên miền staging. R18.3 chưa có thử nghiệm người dùng và tệp có phép. Đối chứng vi94 chỉ dùng tên nhãn có 25/40 câu không gợi ý. Xem [báo cáo](../acceptance.md).

- S16 không tự thu hồi bản đã xuất hoặc sao lưu. Tệp xóa dở cần thử lại trong thùng rác. Không dùng API cũ với schema 0016 vì có thể làm lộ lại tệp trong thùng rác.
- R15.1 chưa có chỉ mục cho cụm từ trong nội dung. Cần đo tải kho lớn. R15.3 không lưu thư mục rỗng.
- Không chạy backend trước S13 với dữ liệu 0014 vì mã cũ không lọc chủ bộ nhãn.

- Sau nâng cấp 0012, mô hình cũ có thể vẫn mang trạng thái active nhưng không phục vụ dự đoán do nguồn chưa được xác minh. Cần chuẩn bị mô hình mới theo docs/privacy.md.
- Việc duyệt cho phép đọc toàn văn bản gửi, kể cả thông tin định danh trong văn bản. Chưa tự che nội dung nhạy cảm.
- R12.3 • Chưa đặt thời hạn xóa tự động. Rút quyền chặn sử dụng trong ứng dụng, giữ dữ liệu để đối chiếu và không thu hồi được bản đã xuất ra ngoài. Khi phục hồi từ bản sao cũ, cần đối chiếu các lần rút quyền sau mốc sao lưu.
- R14 • Khám phá giới hạn ở 24.000 ký tự đầu và 600 ký tự mỗi mô tả. TF-IDF dễ bỏ sót từ đồng nghĩa. E5 mới đo trên 16 câu tổng hợp, chưa đánh giá trên tài liệu thật hoặc ngoài chủ đề.
- docs/testing.md có số liệu từ mốc cũ. Tra đúng commit và CI trước khi dùng số liệu.
- Dữ liệu Desktop chưa push không thuộc bản đánh giá này.
