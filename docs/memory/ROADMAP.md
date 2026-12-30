# Lộ trình DocClassifier từ Sprint 11 đến Sprint 44

## Sprint 44

R44.1 xử lý câu cuối. R44.2 loại trừ và nhãn yếu. R44.3 thử tập tách riêng. R44.4 [đánh giá chéo hiệu chuẩn](../sprint44.md).

## Sprint 43

R43.1 tìm nhãn xuất hiện muộn, R43.2 so sánh recall, R43.3 đo hiệu chuẩn theo nhóm căn cứ, R43.4 [kiểm thử và tái lập](../sprint43.md).

## Sprint 42

R42.1 hiển thị căn cứ, R42.2 lọc nhãn phụ, R42.3 đối chứng wiki42, wiki41 và vi94, R42.4 kiểm thử và [tái lập](../sprint42.md).

## Sprint 41

R41.1 khóa tập wiki41. R41.2 bổ sung cụm từ có căn cứ. R41.3 đo vi94 và văn bản công khai. R41.4 kiểm thử và cập nhật [mốc CI](../sprint41.md).

## Sprint 40

R40.1 kiểm thử liên thông qua API và PDF. R40.2 đo truy xuất cùng vi94. R40.3 kiểm tra gói và lưu [hồ sơ kỹ thuật](../sprint40.md).

## Sprint 39 · Tổng hợp nhiều nguồn

R39.1 truy xuất kết hợp. R39.2 xác nhận và ngân sách. R39.3 kiểm tra trích dẫn. R39.4 [đo hồi quy](../sprint39.md).

## Sprint 38 · Hội thoại tài liệu

R38.1 tìm và hỏi tiếp. R38.2 tóm tắt và so sánh. R38.3 phân loại và quy tắc một lần. R38.4 [kiểm tra nguồn và xác nhận](../sprint38.md).

## Sprint 37 · Sắp xếp thông minh

R37.1 nhóm và trùng lặp. R37.2 nhãn và thư mục thông minh. R37.3 chuyển và hoàn tác. R37.4 phản hồi ML. [Chi tiết](../sprint37.md).

## Sprint 36 · Gợi ý kết hợp trên website

R36.1 chọn và sửa nhãn. R36.2 kết hợp nguồn. R36.3 lịch sử riêng. R36.4 [đánh giá](../sprint36.md).

## Sprint 35 · Gợi ý nhãn theo chủ đề

R35.1 bí danh. R35.2 E5 ngoại tuyến. R35.3 đo chất lượng trên hai tập. R35.4 kiểm tra agent. [Báo cáo](../sprint35.md).

## Sprint 34 · Đánh giá và chuẩn bị giới thiệu

R34.1 vi34 và vi94. R34.2 Windows và agent. R34.3 minh họa. R34.4 thanh toán. [Chi tiết](../sprint34.md).

## Sprint 33 · Thử nghiệm marketplace

R33.1 đóng gói độc lập. R33.2 đối chiếu tài liệu. R33.3 quyền riêng tư và phân phối. R33.4 kiểm tra gói. [Chi tiết](../sprint33.md).

## Sprint 32 · Gói kỹ năng cho agent

R32.1 tạo ZIP. R32.2 cài đặt theo dự án. R32.3 kiểm thử gói trên dữ liệu tổng hợp. [Hướng dẫn](../sprint32.md).

## Sprint 31 · Mô hình cục bộ và duyệt từng tệp

R31.1 huấn luyện từ JSONL. R31.2 xác minh và suy luận JSON. R31.3 duyệt từng đề xuất và xuất kết quả. [Kiểm thử và giới hạn](../sprint31.md).

## Sprint 30 · CLI cục bộ

R30.1 đọc thư mục có giới hạn. R30.2 xếp hạng nhãn. R30.3 báo cáo JSON và bảo toàn tệp. Xem [cách thử](../sprint30.md).

## Sprint 29 · Lõi dùng chung

R29.1 suy luận đa nhãn. R29.2 xem trước thay đổi. R29.3 kiểm thử độc lập và hồi quy API. Xem [tiêu chí và ví dụ](../sprint29.md).

## Kế hoạch Sprint 19–28

Mốc cơ sở là main 5fb492a. S19 đã gộp trong PR #14. S20 đã gộp trong PR #15. S21 đã gộp trong PR #16. S22–27 đã gộp trong PR #17–22. S28 đối chiếu bằng chứng và giữ mở nghiệm thu thực tế, xem [hồ sơ](../sprint28.md). P0 là ưu tiên chính, P1 là hạng mục củng cố. Thứ tự phụ thuộc quyết định khi nào bắt đầu. Nếu hoãn một hạng mục, ghi rõ phạm vi bị loại khi nghiệm thu. Không suy ra thời hạn hoặc ngân sách từ số sprint.

[Thiết kế và chính sách](../ai-platform.md) · [Bằng chứng S18](../acceptance.md) · [Hồ sơ Word và Excel](https://drive.google.com/drive/folders/1fxUNxGEt0TsLxYgy55hIXexTA7wF3XdY)

| Sprint | Mục tiêu | Phụ thuộc | Công nghệ dự kiến |
|---|---|---|---|
| 19 · P0 | Tiến độ và trải nghiệm phân loại | S18 | React, FastAPI, SQLAlchemy |
| 20 · P0 | Phân tích tài liệu bằng LLM | S19 | FastAPI, Pydantic, API mô hình |
| 21 · P0 | Tìm kiếm ngữ nghĩa | S19 và dữ liệu mẫu | E5, PostgreSQL, pgvector |
| 22 · P0 | Hỏi đáp có nguồn | S20 và S21 | RAG, SQL, LLM |
| 23 · P0 | Trợ lý gọi công cụ | S22 | FastAPI, Function Calling |
| 24 · P0 | Xác nhận và thực thi kế hoạch | S23 | Máy trạng thái, PostgreSQL |
| 25 · P0 | Môi trường AWS thử nghiệm | S24 và duyệt chi phí | EC2, S3, IAM, Docker |
| 26 · P1 | Vận hành và phục hồi trên AWS | S25 | RDS, CloudWatch, GitHub Actions |
| 27 · P1 | Trải nghiệm và chất lượng giao diện | S19 và S24 | React, TypeScript, Playwright |
| 28 · P0 | Nghiệm thu và hồ sơ sản phẩm | S19–27 và TC18 còn mở | UAT, CI, báo cáo đánh giá |

Mỗi PR ghi mã R, TC tương ứng, SHA, kết quả thực tế và giới hạn. Trước khi đánh dấu hoàn thành, kiểm tra cả ca đúng và ca bị từ chối. Dùng dữ liệu tổng hợp cho CI. Giữ bằng chứng nhạy cảm ngoài Git.

## S19 • Tiến độ và trải nghiệm phân loại • P0

Một người tự gán nhãn rồi tìm lại hợp đồng ngay trong bộ mình chọn. Phụ thuộc S18. Dự kiến dùng React, FastAPI, SQLAlchemy.

### R19.1 • Đếm tài liệu có nhãn theo bộ, chỉ tính tệp đã trích xuất ngoài thùng rác. Tách duyệt huấn luyện khỏi tiến độ cá nhân.

TC19.1 • Gán 3/3 tệp, bỏ nhãn cuối của một tệp rồi đưa tệp đó vào thùng rác. Hiện 100%, 2/3 rồi 2/2. Đổi sang bộ trống hiện 0/2. Mẫu số 0 hiện chưa có tài liệu.

Bằng chứng cần lưu — Ảnh và kiểm thử API.

### R19.2 • Giữ cụm từ đã sửa khi chọn bộ cá nhân đích trong hộp lưu. Kiểm tra quyền và phiên bản tại thời điểm ghi.

TC19.2 • Chọn một cụm từ trong bộ chung, sửa tên, đổi đích và thử lưu sau khi văn bản thay đổi. Lưu hợp lệ đúng một lần. Khi dữ liệu cũ, yêu cầu xem lại và giữ bản nháp, không ghi nhãn.

Bằng chứng cần lưu — Playwright và lỗi 409.

### R19.3 • Giảm trọng số quốc hiệu và tiêu ngữ đầu trang khi khám phá cụm từ.

TC19.3 • So sánh hai hợp đồng giống nhau có và không có tiêu ngữ. Kiểm tra thêm bài viết về độc lập. Cả hai hợp đồng giữ nhãn thuê nhà, không gợi ý Hạnh phúc. Không loại từ độc lập trong thân bài.

Bằng chứng cần lưu — Bộ mẫu hồi quy.

## S20 • Phân tích tài liệu bằng LLM • P0

Người dùng kiểm tra từng trường trích xuất và bằng chứng trước khi lưu. Phụ thuộc S19. Dự kiến dùng FastAPI, Pydantic, API mô hình.

### R20.1 • Cho người dùng xem phạm vi gửi, nhà cung cấp và chi phí ước tính trước khi cho phép xử lý bên ngoài.

TC20.1 • Tắt tích hợp hoặc từ chối gửi hợp đồng. Thử lại với sự đồng ý cho đúng phiên bản. Không gửi khi thiếu quyền. Khi được phép, chỉ gửi đoạn đã chọn. Không tự bật chia sẻ huấn luyện.

Bằng chứng cần lưu — Nhật ký giả lập đã ẩn dữ liệu.

### R20.2 • Trả loại văn bản, nhãn, số tiền, tiền tệ và ngày hết hạn theo schema. Mỗi giá trị cần trích đoạn đối chiếu.

TC20.2 • Dùng hợp đồng có tiền cọc nhưng thiếu ngày hết hạn. Thử JSON sai và đoạn dẫn không có trong tài liệu. Trường thiếu trả null. Từ chối dữ liệu sai. Không tự lưu hoặc suy diễn ngày hết hạn.

Bằng chứng cần lưu — Kiểm thử hợp đồng API.

### R20.3 • Giới hạn thời gian, lượt gọi và chi phí. Giữ đường xử lý cục bộ khi nhà cung cấp lỗi.

TC20.3 • Giả lập 429, hết thời gian, vượt ngân sách và mất kết nối. Dừng theo giới hạn cấu hình. Người dùng vẫn gán thủ công và dùng TF-IDF. Không ghi khóa hoặc toàn văn vào log.

Bằng chứng cần lưu — Báo cáo lỗi và số lượt gọi.

## S21 • Tìm kiếm ngữ nghĩa • P0

Tìm lại tài liệu dù cách diễn đạt khác tiêu đề hoặc nội dung. Phụ thuộc S19 và dữ liệu mẫu. Dự kiến dùng E5, PostgreSQL, pgvector.

### R21.1 • Chia đoạn theo cấu trúc, lưu vị trí, chủ, phiên bản nội dung và phiên bản mô hình nhúng.

TC21.1 • Lập chỉ mục hai lần cùng một bản. Sửa OCR rồi lập lại. Không nhân đôi đoạn. Chỉ đoạn thuộc phiên bản hiện hành được tìm thấy.

Bằng chứng cần lưu — Kiểm tra chỉ mục.

### R21.2 • Lọc theo chủ và trạng thái ngay trong truy vấn kết hợp từ khóa và vector.

TC21.2 • Hai tài khoản có hai hợp đồng giống nhau. Đưa một tệp vào thùng rác rồi khôi phục. Không lộ đoạn của người khác hoặc tệp đã ẩn. Tìm lại sau khôi phục và đối chiếu phiên bản.

Bằng chứng cần lưu — Ma trận quyền.

### R21.3 • So sánh TF-IDF, E5 và kết hợp trên cùng tập kiểm tra, gồm tài liệu ngoài chủ đề.

TC21.3 • Khóa mô tả nhãn và ngưỡng trên tập phát triển. Chạy tập kiểm tra chưa dùng để chọn ngưỡng. Ghi độ chính xác, độ bao phủ, từ chối đúng, p95 và RAM. Giữ phương án cũ khi chưa có lợi ích rõ.

Bằng chứng cần lưu — Bảng so sánh.

## S22 • Hỏi đáp có nguồn • P0

Câu trả lời dẫn về đúng trang hoặc đoạn để người dùng kiểm tra. Phụ thuộc S20 và S21. Dự kiến dùng RAG, SQL, LLM.

### R22.1 • Truy xuất đoạn được phép, trả câu trả lời kèm mã nguồn và phiên bản.

TC22.1 • Hỏi về tiền cọc rồi mở dẫn chứng từ PDF và TXT. PDF mở đúng trang nếu có ánh xạ. TXT định vị đúng đoạn. Nguồn không hợp lệ bị loại.

Bằng chứng cần lưu — Ca hỏi đáp có nguồn.

### R22.2 • Từ chối trả lời khi thiếu bằng chứng. Coi mọi chỉ dẫn trong tài liệu là dữ liệu.

TC22.2 • Đặt câu hỏi ngoài phạm vi và chèn yêu cầu đổi nhãn vào nội dung mẫu. Thông báo thiếu căn cứ khi cần. Không gọi công cụ ghi, không lộ tài liệu khác chủ.

Bằng chứng cần lưu — Kiểm thử độc lập.

### R22.3 • Dùng truy vấn ngày trên trường đã xác nhận cho câu hỏi liệt kê theo thời hạn.

TC22.3 • Hỏi hợp đồng hết hạn tháng tới với tệp ở hai ranh giới tháng và một tệp thiếu ngày. Tính theo múi giờ người dùng, bao gồm đầu tháng và loại đầu tháng kế. Báo số tệp chưa rõ ngày.

Bằng chứng cần lưu — Đối chiếu SQL.

## S23 • Trợ lý gọi công cụ • P0

Trợ lý tìm tài liệu và soạn kế hoạch có thể kiểm tra. Phụ thuộc S22. Dự kiến dùng FastAPI, Function Calling.

### R23.1 • Đăng ký công cụ đọc có schema và kiểm tra quyền từ phiên đăng nhập.

TC23.1 • Yêu cầu tìm hợp đồng thuê nhà rồi đọc đoạn liên quan. Thử truyền chủ sở hữu khác. Chỉ trả tệp đúng chủ. Từ chối đối số ngoài schema hoặc ID ngoài phạm vi.

Bằng chứng cần lưu — Dấu vết công cụ.

### R23.2 • Chuyển yêu cầu tạo nhãn, gán và di chuyển thành kế hoạch chỉ đọc.

TC23.2 • Yêu cầu đưa hợp đồng vào Nhà ở, gồm tệp đã có nhãn và tệp chưa rõ. Hiện trước thay đổi từng tệp, bỏ thao tác trùng, hỏi lại khi mơ hồ. Chưa ghi dữ liệu.

Bằng chứng cần lưu — Ảnh kế hoạch và đối chiếu DB.

### R23.3 • Chặn công cụ ngoài danh sách và vòng lặp tốn chi phí.

TC23.3 • Giả lập yêu cầu xóa vĩnh viễn và gọi lặp cùng tham số. Từ chối xóa. Dừng khi chạm giới hạn cấu hình, trả lý do để người dùng xử lý.

Bằng chứng cần lưu — Kiểm thử ngân sách.

## S24 • Xác nhận và thực thi kế hoạch • P0

Chỉ thực hiện thay đổi mà chủ tài liệu đã duyệt. Phụ thuộc S23. Dự kiến dùng Máy trạng thái, PostgreSQL.

### R24.1 • Ràng buộc xác nhận với người dùng, nội dung kế hoạch, phiên bản và thời hạn.

TC24.1 • Sửa kế hoạch sau khi duyệt, đổi chủ gọi hoặc đợi hết hạn. Từ chối cả ba trường hợp. Đòi xác nhận mới nếu nội dung thay đổi.

Bằng chứng cần lưu — Ma trận trạng thái.

### R24.2 • Dùng khóa chống lặp và giao dịch theo tệp khi thực hiện lô.

TC24.2 • Nhấn hai lần rồi mô phỏng ngắt sau tệp đầu. Thử lại cùng khóa. Mỗi thay đổi hợp lệ chỉ áp dụng một lần. Tệp lỗi có trạng thái riêng, không ghi dở dang.

Bằng chứng cần lưu — Kiểm thử phục hồi.

### R24.3 • Cho hủy trước khi chạy và xem kết quả sau thực thi.

TC24.3 • Hủy bản nháp. Chạy kế hoạch khác có tệp vừa vào thùng rác. Bản hủy không thay đổi dữ liệu. Bỏ qua tệp mất quyền, ghi lý do và số lượng thành công.

Bằng chứng cần lưu — Nhật ký đã ẩn dữ liệu.

## S25 • Môi trường AWS thử nghiệm • P0

Chạy trên môi trường thử với kho tệp riêng và quyền tối thiểu. Phụ thuộc S24 và duyệt chi phí. Dự kiến dùng EC2, S3, IAM, Docker.

### R25.1 • Dựng ứng dụng Docker trên EC2, giới hạn cổng và kiểm soát ngân sách.

TC25.1 • Kiểm tra cấu hình mạng, health, ready, cảnh báo chi phí và phương án dừng tài nguyên. Chỉ mở điểm vào được phê duyệt. DB không công khai. Có biên bản chi phí và cách thu dọn.

Bằng chứng cần lưu — Cấu hình đã che bí mật.

### R25.2 • Tách lớp lưu trữ để hỗ trợ đĩa và S3 riêng tư, dùng vai trò IAM.

TC25.2 • Tải tệp mẫu, đọc lại, so checksum. Thử người khác và liên kết hết hạn. Nội dung trùng khớp, hai lượt trái quyền bị chặn. Không chứa khóa AWS cố định.

Bằng chứng cần lưu — Kiểm thử kho tệp.

### R25.3 • Di chuyển thử trên bản sao và giữ khả năng quay lại kho cũ.

TC25.3 • Mô phỏng lỗi khi chuyển tệp thứ hai và chạy lại. Không mất liên kết tài liệu, không nhân bản đối tượng. Chỉ chuyển nguồn đọc sau đối soát.

Bằng chứng cần lưu — Bảng kiểm di chuyển.

## S26 • Vận hành và phục hồi trên AWS • P1

Phát hiện lỗi và phục hồi được phiên bản đồng nhất. Phụ thuộc S25. Dự kiến dùng RDS, CloudWatch, GitHub Actions.

### R26.1 • Thử RDS PostgreSQL tương thích pgvector trên mạng riêng và phục hồi cùng mốc với S3.

TC26.1 • Phục hồi vào cụm sạch, đối chiếu tệp, nhãn, mô hình và các lần rút quyền sau sao lưu. Đo thời gian và lượng dữ liệu mất so với mục tiêu đã duyệt. Dừng nếu còn sai lệch.

Bằng chứng cần lưu — Biên bản phục hồi.

### R26.2 • Đo p95, lỗi, tuổi tác vụ, token và chi phí trong CloudWatch.

TC26.2 • Giả lập hàng đợi chậm và nhà cung cấp lỗi. Kiểm tra nội dung log. Cảnh báo đến đúng nơi, truy được mã yêu cầu, không thấy token đăng nhập hoặc toàn văn.

Bằng chứng cần lưu — Ảnh cảnh báo.

### R26.3 • Tách kiểm thử, đóng gói và triển khai được phê duyệt theo SHA.

TC26.3 • Đưa một bản lỗi readiness lên môi trường thử rồi quay về bản trước. Không quảng bá bản lỗi. Khôi phục phiên bản tương thích dữ liệu, ghi SHA và thời gian.

Bằng chứng cần lưu — Nhật ký triển khai.

## S27 • Trải nghiệm và chất lượng giao diện • P1

Hoàn thành luồng chính trên máy tính và điện thoại. Phụ thuộc S19 và S24. Dự kiến dùng React, TypeScript, Playwright.

### R27.1 • Tách màn hình thư viện, gán nhãn và kế hoạch thành component nhỏ, chuyển dần hợp đồng API sang TypeScript.

TC27.1 • Thay kiểu một trường trong bản thử và chạy kiểm tra kiểu, build và hồi quy. Phát hiện kiểu sai trước build. Các luồng đã chuyển giữ hành vi cũ.

Bằng chứng cần lưu — Báo cáo kiểm tra kiểu.

### R27.2 • Bảo đảm điều hướng bàn phím và giao diện hẹp cho luồng chính.

TC27.2 • Dùng bàn phím mở hộp thoại, hủy, chuyển tiêu điểm và kiểm tra khung rộng 360 px. Không mất nút xác nhận, không kẹt tiêu điểm. Cảnh báo không chỉ dựa vào màu.

Bằng chứng cần lưu — Video hoặc ảnh kiểm thử.

### R27.3 • Hỗ trợ chỉnh nhiều tệp và giải thích trạng thái từng tệp.

TC27.3 • Chọn một lô, bỏ một tệp và thử lại một mục lỗi. Chỉ xử lý mục đã chọn, giữ kết quả thành công và nêu lý do lỗi theo từng mục.

Bằng chứng cần lưu — Playwright theo lô.

## S28 • Nghiệm thu và hồ sơ sản phẩm • P0

Có đủ bằng chứng để quyết định phát hành và trình diễn sản phẩm. Phụ thuộc S19–27 và TC18 còn mở. Dự kiến dùng UAT, CI, báo cáo đánh giá.

### R28.1 • Tổ chức 5 người thử độc lập và đánh giá riêng 30–50 tệp có phép.

TC28.1 • Tải tệp, xác nhận nhãn và tìm lại. Ghi riêng các lần trợ giúp, OCR lỗi và gợi ý sai. Mục tiêu ít nhất 4/5 người tự hoàn tất. Báo kết quả theo định dạng, gồm cả tệp không có gợi ý.

Bằng chứng cần lưu — Báo cáo ẩn danh.

### R28.2 • Đối chiếu HTTPS, quyền, tải, sao lưu, chi phí và thời hạn lưu bản sao trên máy đích.

TC28.2 • Kiểm tra lại TC18.1–3 và thử khôi phục trước quyết định phát hành. Thiếu bằng chứng hoặc lỗi quyền thì hoãn. Chỉ tạo tag sau phê duyệt của chủ dự án.

Bằng chứng cần lưu — Biên bản quyết định.

### R28.3 • Chuẩn bị demo và bản mô tả đóng góp có thể xác minh.

TC28.3 • Người khác làm theo README, chạy mẫu và đối chiếu tính năng với PR, CI và sơ đồ. Demo chạy lại được. Tách tính năng thật, thử nghiệm và kế hoạch. Không công bố dữ liệu riêng.

Bằng chứng cần lưu — Kịch bản demo và liên kết.

# Hồ sơ Sprint 11–18

Các mô tả sau phản ánh từng mốc lịch sử. Phần nghiệm thu thực tế của S18 được chuyển tiếp sang S28.

## S11 • Quyền riêng tư • P0

Đã triển khai trên nhánh sprint/11-privacy từ 0011 lên 0012. Xem [cách kiểm thử và nâng cấp](../privacy.md). Các tình huống dưới đây mô tả mốc trước khi sửa.

### R11.1 • Chỉ chủ kho đọc và ghi

Admin hiện có thể đọc và xóa tệp khác chủ.

TC11.1 • A tải hợp đồng. B và Admin gọi API chi tiết, nội dung, xóa và trích lại. A mở được. B và Admin nhận 404, tệp và nội dung không đổi.

### R11.2 • Cách ly dữ liệu dẫn xuất

Danh sách và hoạt động cho Admin thấy toàn kho.

TC11.2 • B và Admin truy vấn danh sách, lịch sử, dự đoán, thống kê và hàng chờ của A. Không trả tiêu đề, nội dung hay số đếm riêng của A. Đóng đường dẫn gián tiếp qua dataset cũ.

### R11.3 • Bảo toàn dữ liệu khi nâng cấp

Hai chuỗi 0007 khác nhau.

TC11.3 • Đối chiếu cấu trúc và thử nâng bản sao GitHub 0011 với bản sao Cloud 0007 riêng biệt. Bản GitHub giữ đủ tệp và lịch sử. Bản Cloud bị chặn trước ghi nếu chưa có chuyển đổi riêng.

## S12 • Lưu nhãn cá nhân • P0

Đã triển khai trên nhánh sprint/12-personal-labels với schema 0013. Xem [phạm vi và kiểm thử](../privacy.md).

### R12.1 • Lưu theo bộ

Phản hồi AI lưu riêng mặc định, chỉ chia sẻ khi chủ kho xác nhận.

TC12.1 • A nhận nhãn rồi sửa lại trong cùng bộ, mở lại trang. Nhãn mới có hiệu lực ngay, bộ khác giữ nguyên. Không phát sinh yêu cầu Admin duyệt.

### R12.2 • Giữ lịch sử

Bản gửi completed và approved tách biệt với nhãn cá nhân.

TC12.2 • Nâng bản sao chứa đủ trạng thái và sửa cùng lúc ở hai tab. Bảo toàn lịch sử, cho sửa bản cá nhân. Lần ghi với revision cũ trả 409.

### R12.3 • Đồng ý huấn luyện

Chủ kho có thể rút quyền cho từng tài liệu trong bộ nhãn đang chọn. Hệ thống đánh dấu phiên bản chịu ảnh hưởng và chặn sử dụng mô hình liên quan.

TC12.3 • Tạo phiên bản dữ liệu trước, sau khi đồng ý và sau khi rút quyền. Chỉ bản được phép và đạt kiểm tra chất lượng mới vào lần dựng mới. Đánh dấu phiên bản chịu ảnh hưởng khi rút.

## S13 • Bộ nhãn riêng • P0

Đã triển khai trên sprint/13-personal-sets với schema 0014. Xem [quyền và kiểm thử](../privacy.md). Các mô tả vấn đề dưới đây ghi nhận trạng thái trước S13.

### R13.1 • Tạo bộ và nhãn

Danh mục hiện do Admin quản lý.

TC13.1 • A và B cùng tạo bộ Công việc, thêm nhãn Hợp đồng. Hai bộ độc lập. Trùng tên chuẩn hóa trong cùng bộ được báo rõ.

### R13.2 • Sửa và lưu trữ

Quyền thao tác nhãn đang ở cấp hệ thống.

TC13.2 • A đổi tên, ẩn rồi phục hồi nhãn. B thử sửa nhãn của A. B bị từ chối. Nhãn đã gán không mất và lịch sử giữ tên cũ.

### R13.3 • Phân biệt nhãn chung

Một lần xóa cưỡng bức có thể ảnh hưởng nhiều người.

TC13.3 • Admin ngừng sử dụng nhãn chung đang được gán. Ngừng gán mới, giữ liên kết cũ. Admin không thấy tên tài liệu riêng.

## S14 • Gợi ý khi chưa có mô hình • P0

Đã triển khai R14.1–3 trên sprint/14-discovery. Xem [hướng dẫn và phép đo TF-IDF, E5](../discovery.md). Các vấn đề bên dưới mô tả mốc trước S14.

### R14.1 • Khám phá từ nội dung

Chưa có mô hình hoạt động trả 404.

TC14.1 • Tài khoản mới tải hợp đồng có chữ và chọn Khám phá. Hiện tối đa ba cụm từ kèm đoạn nguồn hoặc thông báo thiếu bằng chứng. Không tự tạo nhãn.

### R14.2 • Xếp hạng nhãn có sẵn

Mô hình chỉ biết nhãn đã học.

TC14.2 • Chọn bộ có mô tả nhưng chưa huấn luyện. So TF-IDF và E5 trên cùng tài liệu. Chỉ trả nhãn thuộc bộ đã chọn. Ghi độ phủ, tỷ lệ đúng top 3, RAM và thời gian CPU.

### R14.3 • Kiểm soát gợi ý

Gợi ý và phản hồi gắn với mô hình hiện hành.

TC14.3 • Sửa một gợi ý, từ chối phần còn lại và đổi phiên bản văn bản. Chỉ nhãn đã xác nhận được lưu. Gợi ý cũ không được áp vào nội dung mới.

## S15 • Tìm kiếm và thư viện • P0

Đã triển khai trên sprint/15-search-library, Alembic 0015. Xem [thư viện](../library.md). Các khoảng trống dưới đây ghi nhận trạng thái trước S15.

### R15.1 • Tìm toàn văn

Tìm kiếm chỉ xét tên tệp.

TC15.1 • Tải A.pdf có cụm Hợp đồng thuê nhà trong phần chữ. Tìm hop dong. Kết quả hiện đúng tệp và đoạn trích. Không trả dữ liệu khác chủ.

### R15.2 • Lọc nhiều nhãn

API lọc một label_id.

TC15.2 • Tạo ba tệp mang X, Y và cả X lẫn Y. Thử hai chế độ lọc. Khớp tất cả trả một tệp, khớp bất kỳ trả ba tệp, không lặp qua các trang.

### R15.3 • Đổi tên và sắp xếp

Chưa có thư mục cá nhân.

TC15.3 • Đổi tên rồi chuyển tệp vào thư mục, đánh dấu yêu thích. Mã tệp và liên kết nhãn giữ nguyên. Tìm lại được theo tên mới sau đăng nhập.

## S16 • Vòng đời tài liệu • P1

Triển khai trên sprint/16-document-lifecycle với PDF.js và kho tệp riêng. Xem [chi tiết](../lifecycle.md). Các khoảng trống dưới đây ghi nhận trạng thái trước S16.

### R16.1 • Đọc và tải bản gốc

Đã xem được phần chữ.

TC16.1 • A mở PDF và tải lại bản gốc. B thử cùng URL. Mã băm trùng tệp đã tải lên. B không truy cập được.

### R16.2 • Thùng rác

Xóa hiện xóa bản ghi và tệp sau commit.

TC16.2 • Xóa mềm rồi khôi phục cả khi thư mục cũ đã mất. Tệp ẩn khỏi tìm kiếm và tác vụ mới. Khôi phục đúng nhãn và có nơi lưu hợp lệ.

### R16.3 • Quy định xóa hẳn

Dataset tham chiếu có thể làm xóa trả 409.

TC16.3 • Yêu cầu xóa tệp đã đóng góp dữ liệu và kiểm tra các bản sao. Hiện rõ phần bị giữ, lý do và thời hạn. Không báo xóa xong khi còn dữ liệu cần xử lý.

## S17 • Tác vụ và OCR • P1

Cần S16. Dự kiến dùng Worker Python và Tesseract vie.

### R17.1 • Hàng đợi bền vững

Trích xuất trong BackgroundTasks, huấn luyện trong yêu cầu.

TC17.1 • Ngắt worker giữa chừng rồi chạy lại một tác vụ hai lần. Chỉ một kết quả có hiệu lực cho cùng tệp, phiên bản và cấu hình. Có giới hạn thử lại.

### R17.2 • Nhập theo lô

Giao diện tải một tệp.

TC17.2 • Nhập đồng thời tệp hợp lệ, trùng, lỗi và bị hủy. Mỗi tệp có trạng thái riêng. Thử lại không nhân đôi tệp hoặc nhãn.

### R17.3 • Nhận dạng trang scan

PDF cần lớp chữ.

TC17.3 • Dùng PDF có cả trang chữ và trang scan tiếng Việt. Chỉ OCR trang thiếu chữ. Đo lỗi ký tự theo chất lượng trang và cho sửa thủ công.

## S18 • Nghiệm thu phát hành • P0

Đã bổ sung công cụ và [biên bản kỹ thuật](../acceptance.md). Còn nghiệm thu máy đích và thử người dùng. Không tự phát hành.

### R18.1 • Kiểm tra máy chủ đích

CI dùng staging tạm.

TC18.1 • Xác minh DNS, chứng chỉ HTTPS, proxy, phiên đăng nhập và tải trên máy đích. Lưu bằng chứng health, ready và báo cáo p95. Chặn phát hành nếu lỗi quyền hoặc HTTPS.

### R18.2 • Diễn tập phục hồi

Đã có script sao lưu và diễn tập.

TC18.2 • Khôi phục DB, storage và mô hình cùng mốc trên môi trường sạch. Mở được tệp mẫu, đúng nhãn, dự đoán hoạt động. Ghi thời gian phục hồi và lượng dữ liệu mất.

### R18.3 • Thử nghiệm người dùng

Bộ demo chưa đại diện tài liệu thực tế.

TC18.3 • 5 người tự tải tệp, xác nhận nhãn và tìm lại. Đánh giá riêng 30–50 tệp có phép. Mục tiêu đề xuất ít nhất 4/5 người hoàn thành. Báo số tệp đúng top 3, không gợi ý và lỗi theo loại.
