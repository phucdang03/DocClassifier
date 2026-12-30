# Quyết định

## Sprint 44

Giữ tín hiệu mở đầu và không loại phủ định nghĩa vụ. Hiệu chuẩn đẳng điệu chỉ dùng ngoại tuyến vì kết quả đánh giá chéo chưa nhất quán. Không tự lưu nhãn.

## Sprint 43

Tách hiệu chuẩn cho vi94 bốn nhãn và Wikipedia năm nhãn. Brier trên wiki42 tăng khi dùng mức căn cứ, nên tiếp tục chỉ đo ngoại tuyến. Không tự lưu nhãn.

## Sprint 42

Mức căn cứ phản ánh số loại tín hiệu và ngưỡng. Nhiều căn cứ vẫn có thể sai. Không hiển thị xác suất, không tự lưu và không dùng kết quả wiki42 để chỉnh ngưỡng trong Sprint 42.

## Sprint 41

Giữ nguyên đường chạy ML và E5. Văn bản công khai gắn một nhãn chính, không thay thế UAT. Chỉ lưu metadata và SHA-256 lên Git.

## Sprint 40

Tách ngưỡng chống hồi quy trên dữ liệu mẫu khỏi phê duyệt phát hành. Gói CI chỉ chứa số liệu tổng hợp cùng SHA và giữ HOLD cho đến khi đối chiếu bằng chứng riêng.

- S39 bổ sung tùy chọn gửi câu hỏi và đoạn trích sau khi xác nhận từng lần. Mô hình chỉ chọn và nhóm chỉ số nguồn. Kiểm tra nội dung ở máy chủ, dùng lại ngân sách chung. Giữ chế độ cục bộ khi tắt LLM.

- S38 giữ tối đa sáu lượt trong bộ nhớ giao diện. Kiểm tra chủ và phiên bản nguồn mỗi lượt. Chỉ tin nhắn người dùng quyết định thao tác. Không gửi tài liệu ra ngoài hoặc tự thực thi đề xuất.

- S37 tái sử dụng action_plans, chỉ hoàn tác lô chuyển thư mục từ bảng sắp xếp. Kiểm tra thư mục đích hiện tại trước khi trả cả lô. Thư mục thông minh là bộ lọc nhãn. Không tự gộp hay xóa.

- S36 chỉ so sánh lịch sử khi người dùng bật tùy chọn. Dùng nhãn hiện hành và thao tác lưu có revision. Không cập nhật trọng số mô hình chung.

- S35 giữ phrase mặc định, thêm E5 cục bộ theo yêu cầu, không tải mô hình trong thời gian chạy. Dùng nguồn công khai và mã băm để đối chiếu, không đưa văn bản thật vào gói.

- S34 tách đánh giá gợi ý theo cụm từ với phân loại chủ đề. Giữ --match=overlap vì cụm từ bỏ sót chủ đề rộng. Chuẩn hóa xuống dòng trước khi tạo ZIP.

- S33 giữ ZIP cài cục bộ. Tạo biến thể marketplace riêng vì mỗi script được thực thi độc lập. Không đưa mô hình hoặc tài liệu thật vào gói.

- S32 dùng trình đóng gói theo danh sách cho phép. Chỉ ghép mã backend khi tạo ZIP. CLI chạy với -I -B. Không đưa mô hình hay môi trường ảo vào ZIP.

- S31 dùng JSON dữ liệu, SHA-256 gốc và cùng phiên bản scikit-learn. Tách mô hình cá nhân khỏi joblib web. Chỉ ghi quyết định trong báo cáo. Chưa có cơ chế thực thi hoặc phục hồi tệp vật lý.

- S30 dùng rank của discovery và preview_changes mà không cần tệp mô hình. CLI tắt OCR, tách cấu hình máy chủ khỏi đường đọc byte. Giới hạn một cấp và chỉ tạo JSON mới khi chỉ định.

- S29 tách suy luận và lập kế hoạch trong app/docclassifier_core để Docker hiện tại vẫn đóng gói đủ mã. Kiểm tra quyền, xác nhận và giao dịch thuộc lớp ứng dụng.

- S28 phân biệt CI, thử nghiệm tổng hợp và nghiệm thu thật. Không quy đổi phiên Playwright thành số người thử. Mọi kết quả review28 đều không cấp quyền tự tạo tag.

- S27 chuyển dần sang TSX. Kiểm tra kiểu trước Vite, giữ mã JS chưa chuyển. Retry chỉ nhận một ID đang lỗi thuộc kế hoạch được xác nhận, kiểm tra lại chủ, hạn, phiên bản và quyền. Tên tệp chỉ hiển thị từ bản xem trước của phiên hiện tại, lịch sử dùng ID.

- S26 theo yêu cầu chỉ chạy CI và dữ liệu giả, không cấp tài nguyên tính phí. Không tự đặt mục tiêu RTO/RPO. Giữ triển khai thủ công ở runner tạm, cần duyệt độc lập.

- S25 chỉ dùng vai trò EC2 cho kho S3. Liên kết qua API kiểm tra lại chủ sở hữu. Chỉ chuyển sau đối soát ngoại tuyến, giữ nguồn để quay lại. Không tự tạo tài nguyên tính phí.

- Sprint 24 lưu kết quả theo ID tệp trong cùng hàng kế hoạch. Khóa hàng PostgreSQL và ghi riêng mỗi tệp. Hạn 15 phút, chỉ chủ được duyệt. Không lưu trích đoạn vào lịch sử.

- R23.1–3 sử dụng schema chặt và mẫu câu tiếng Việt cục bộ. Tách ba công cụ đọc khỏi kế hoạch tạm, lấy quyền từ phiên. Không lưu hay thực thi đề xuất trong Sprint 23.

- S22 trả trích dẫn nguyên văn. LLM tùy chọn chỉ chọn bằng chứng, không thực hiện chỉ dẫn trong tệp. SQL tính ngày xác nhận theo múi giờ người dùng, tách khỏi truy xuất theo điểm.

- S21 giữ tìm chuỗi mặc định. E5 tùy chọn chạy cục bộ, không tự tải trọng số. So sánh cosine bằng pgvector, giới hạn thử nghiệm 5.000 đoạn. [Kết quả đo](../semantic.md).

- S20 dùng OpenAI làm bộ kết nối tùy chọn, mặc định tắt. Giữ hạn mức chung theo ngày UTC trong PostgreSQL, không tự thử lại. Lưu riêng kết quả đã duyệt, không sửa nhãn hay quyền huấn luyện.

- Hồ sơ 3.0 giữ TF-IDF và gán thủ công. Thử tích hợp bên ngoài sau khi có đồng ý theo phạm vi. Tách truy xuất, lập kế hoạch chỉ đọc và thực thi có xác nhận. Kiến trúc đích được mô tả trong [thiết kế](../ai-platform.md). Chưa phê duyệt nhà cung cấp hoặc chi phí AWS.

- S18 tách bằng chứng localhost và dữ liệu tổng hợp khỏi nghiệm thu trên máy đích và tài liệu thật. Chỉ phát hành khi có phê duyệt. Giữ schema 0017.

- S16 giữ tài liệu khi dataset hoặc mô hình còn tham chiếu để đối chiếu. Chưa có ngày xóa, không tự xóa bản sao lưu. Thùng rác không thay thế rút quyền. Xác nhận riêng trước khi xóa trực tuyến.
- S15 lưu thư mục một cấp và yêu thích trên tài liệu. Dùng phép tìm cụm từ trong DB, không yêu cầu unaccent hoặc lưu thêm bản sao văn bản. Lọc nhãn bằng truy vấn con để mỗi mã tài liệu chỉ xuất hiện một lần.
- S14 dùng TF-IDF cục bộ với nhãn đang bật và trích cụm từ theo quy tắc. E5 chỉ dùng trong [thử nghiệm](../discovery.md). Xác nhận kiểm tra toàn văn, danh mục và revision, chỉ thêm lựa chọn và giữ lịch sử. Không thay đổi dự đoán có mô hình.

- HTTPS dùng socket Unix riêng giữa Caddy và Nginx để xác định địa chỉ khách. Giám sát đọc cổng loopback thực tế của frontend từ Docker. Khi không xác định được cổng, báo lỗi thay vì thử cổng mặc định.
- S13 dùng owner_id trống cho bộ chung. Bộ riêng chỉ chủ sở hữu quản lý, ẩn thay vì xóa. Tách tên theo chủ và bộ. Không hạ 0014 khi có bộ riêng.

- Giữ tên DocClassifier theo GitHub. Sau 0010 chỉ có user và admin. Guest là trạng thái chưa đăng nhập.
- Dùng chuỗi Alembic của GitHub. 0007 tạo deployment_events. ZIP Cloud cũ dùng cùng mã cho cấu trúc khác. Không dùng stamp để giả lập nâng cấp.
- S11 giới hạn mọi kho theo owner_id. Admin duyệt trên /api/reviews và chỉ nhận văn bản, nhãn, mã và revision đã chia sẻ. Chủ kho được mở lại bản khóa.
- 0012 yêu cầu xác nhận chia sẻ ở mỗi lần gửi thủ công hoặc phản hồi. Đối chiếu dấu kiểm tra văn bản trước khi đọc, duyệt và dựng dataset. Nguồn cũ không tự nhận quyền. Giữ các bản chụp và mô hình để truy xuất nội bộ có kiểm soát.
- 0013 lưu phản hồi AI riêng mặc định. TrainingContribution tham chiếu sự kiện chia sẻ bất biến. Mỗi cặp tài liệu và bộ nhãn có tối đa một bản gửi đang chờ hoặc đã duyệt. Sửa nhãn cá nhân giữ nguyên bản gửi.
- Rút quyền áp dụng cho mọi lần gửi của cặp tài liệu và bộ nhãn, kể cả mẫu cũ chưa lưu revision. Giữ lịch sử và cách ly toàn bộ phiên bản dataset có chứa mẫu, chặn sử dụng mô hình liên quan. Gửi lại không khôi phục các phiên bản cũ.
- Giữ TF-IDF và Logistic Regression làm đối chứng. Chỉ thay sau đánh giá độc lập trên tài liệu có phép.

## Sprint 17

Dùng DB để giữ hàng đợi và token theo lượt nhận việc, tránh thêm broker. Hai worker dùng chung tiến trình API. OCR theo trang để giữ văn bản gốc.
