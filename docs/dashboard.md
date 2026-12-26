# Dashboard DocClassifier

**[Hỏi đáp](answers.md)** nằm trong Tài liệu và chi tiết từng tệp. Mở nguồn để kiểm tra câu trích dẫn.

**[Tài liệu → Tìm theo nghĩa](semantic.md)** tìm theo cách diễn đạt khác, kèm đoạn trích và vị trí. Tìm từ khóa vẫn là mặc định.

**[Phân tích](analysis.md)** cho phép xem trước đoạn gửi, chi phí và lưu từng trường đã kiểm tra. Dịch vụ bên ngoài mặc định tắt.

**Gán nhãn → [Khám phá](discovery.md)** dùng được cả trong bộ chung và bộ cá nhân. Xem đoạn nguồn, chọn nhãn có sẵn hoặc sửa cụm từ để tạo nhãn riêng. Chỉ xác nhận những nhãn bạn muốn thêm. Gợi ý không cần mô hình đã huấn luyện.

**Bộ nhãn → Tạo bộ nhãn** tạo bộ cá nhân. Admin có thể chọn **Chung** cho danh mục dùng chung. Nhìn hậu tố ở đầu trang để phân biệt khi hai bộ trùng tên. Trong bộ của mình, dùng **Sửa**, **Ẩn nhãn** hoặc **Khôi phục**. Nhãn đã ẩn không gán mới được, các tài liệu đã gán vẫn giữ liên kết. Các bước dự đoán, chia sẻ và huấn luyện bên dưới chỉ áp dụng cho bộ chung.

Giao diện React và Vite tích hợp với FastAPI. Dùng schema 0020 với hai vai trò user và admin. Xem [hướng dẫn nâng cấp](../README.md) trước khi chạy với dữ liệu cũ.

![Dashboard với dữ liệu kiểm thử](dashboard.png)

## Chạy bằng Docker Compose

Nếu nâng cấp từ bước 7, giữ nguyên .env, thư mục storage, tên dự án Compose và volume PostgreSQL. Sao lưu trước khi nâng cấp từ schema cũ hơn vì backend tự chạy migration. Nếu cài mới, sao chép .env.example thành .env, đặt mật khẩu PostgreSQL đồng nhất với DATABASE_URL và đặt SECRET_KEY ngẫu nhiên. Từ thư mục gốc chạy các lệnh sau.

```bash
docker compose up -d --build db backend frontend
docker compose ps
docker compose exec backend alembic current
```

Mở http://localhost:5173 và đăng ký. Trang API ở http://localhost:8000/docs. Vite chuyển tiếp đường dẫn /api sang backend trong mạng Compose. Nếu dịch vụ chưa sẵn sàng, kiểm tra `docker compose logs backend frontend`. Ứng dụng không tạo sẵn người dùng hoặc dữ liệu minh họa.

![Đăng nhập](login.png)

## Vai trò

Tài khoản mới là thành viên. Tạo các tài khoản riêng trước khi cấp quyền, thay email minh họa bằng địa chỉ đã đăng ký.

```bash
docker compose exec backend python -m app.scripts.make_admin admin@example.org
```

Đăng nhập lại sau khi đổi quyền. Mỗi tài khoản chỉ thấy kho của mình. Admin quản lý nhãn và duyệt bản gửi được chia sẻ. Chỉ admin tạo và khóa dataset, huấn luyện, kích hoạt, khôi phục hoặc ngừng mô hình. Quyền được kiểm tra ở backend. Phiên đăng nhập dùng sessionStorage của tab. Đăng xuất sau khi sử dụng máy chung.

## Quy trình gợi ý

1. **Tổng quan** hiển thị số tài liệu đang có, hoạt động tải lên của 7 ngày theo giờ Việt Nam và tiến độ gán nhãn trên tài liệu đã trích xuất. Chọn bộ nhãn ở đầu trang. Vòng tiến độ tính mỗi tài liệu có ít nhất một nhãn trong bộ này một lần, chia cho tổng tài liệu đã trích xuất của bạn ngoài thùng rác. Trạng thái duyệt huấn luyện được thống kê riêng. Bấm vào số liệu để mở danh sách tương ứng.
2. **Bộ nhãn** cho phép tạo bộ, thêm và sửa nhãn, tắt nhãn hoặc xóa nhãn chưa dùng.
3. Xem [đọc PDF, tải bản gốc và thùng rác](lifecycle.md). **Tài liệu** hỗ trợ [tìm tên và nội dung, lọc nhiều nhãn và sắp xếp thư viện](library.md), lọc trạng thái và tải PDF, DOCX hoặc TXT. Mở một tài liệu, chọn nhãn rồi lưu riêng. Nếu muốn đóng góp, chọn **Chia sẻ để huấn luyện** và xác nhận sau khi kiểm tra nội dung.
4. **Gán nhãn & duyệt** tách kho riêng và hàng chờ của Admin. Chủ kho xem bản gửi trong phần **Đóng góp huấn luyện** của tài liệu. **Rút quyền huấn luyện** ngừng sử dụng mẫu và cách ly các phiên bản liên quan.
5. **Tập dữ liệu** cho phép tạo bản nháp từ dữ liệu đã duyệt, xem phân bố và các mẫu, khóa phiên bản, xuất JSONL hoặc huấn luyện. Cần ít nhất hai mẫu train với bộ nhãn khác nhau.
6. **Mô hình** hiển thị chỉ số đánh giá, cấu hình, kiểm tra tệp và lịch sử triển khai gần đây. Chọn mô hình ứng viên để kích hoạt, hoặc chọn mô hình đã lưu trữ để khôi phục.
7. **Phân loại AI** thử văn bản mà không lưu kết quả. Với tài liệu trong kho, chọn **Dự đoán AI → Dự đoán và lưu**, chỉnh các đề xuất rồi chọn **Lưu nhãn vào kho riêng**. Có thể sửa nhãn bất kỳ lúc nào.
8. Khi phản hồi đã được chia sẻ và duyệt, Admin có thể **Huấn luyện lại** từ một mô hình có nguồn hợp lệ. Phiên bản bị rút quyền được đánh dấu trong **Tập dữ liệu**. Hãy tạo phiên bản mới và huấn luyện lại từ dữ liệu còn được phép.

## Chạy frontend trực tiếp

Dùng Node.js 22.12 trở lên với npm, backend ở 127.0.0.1:8000. Trong frontend chạy `npm ci` rồi `npm run dev`. DOC_API_PROXY dùng để đổi địa chỉ backend cho Vite. Có thể đặt VITE_API_URL khi build nếu cần URL API tuyệt đối có đuôi /api và cấu hình CORS phù hợp.

Chạy `npm run build` để tạo frontend/dist. Nếu phục vụ bản build độc lập, cấu hình máy chủ web chuyển tiếp /api sang backend. Docker Compose dùng Vite cho môi trường phát triển, chưa cấu hình máy chủ HTTPS sản xuất.

## Kiểm thử

- Trong backend với Python 3.12 và requirements-dev.txt, chạy `python -m pytest -q` và `ruff check .`.
- Trong frontend, giữ môi trường Python trên đang kích hoạt để lệnh python gọi đúng phiên bản. Chạy `npm ci`, `npx playwright install chromium` và `npm test`. Nếu đã có Chrome trên Windows, đặt `$env:BROWSER_CHANNEL="chrome"` trong PowerShell thay cho bước cài Chromium.
- Playwright chạy FastAPI trên loopback với SQLite và thư mục lưu tệp tạm. Dữ liệu và tài khoản thử chỉ có trong phiên kiểm thử. Các ảnh trong hướng dẫn được tạo từ phiên này.
