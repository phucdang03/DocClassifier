# Dashboard DocClassifier

Giao diện React và Vite tích hợp với FastAPI. Dùng schema 0012 với hai vai trò user và admin. Xem [hướng dẫn nâng cấp](../README.md) trước khi chạy với dữ liệu cũ.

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

1. **Tổng quan** hiển thị số tài liệu đang có, hoạt động tải lên của 7 ngày theo giờ Việt Nam và tiến độ gán nhãn trên tài liệu đã trích xuất. Chọn bộ nhãn ở đầu trang. Bấm vào số liệu để mở danh sách tương ứng.
2. **Bộ nhãn** cho phép tạo bộ, thêm và sửa nhãn, tắt nhãn hoặc xóa nhãn chưa dùng.
3. **Tài liệu** hỗ trợ tìm theo tên, lọc trạng thái, tải từng tệp PDF, DOCX hoặc TXT và đọc nội dung đã trích xuất. Chọn nhãn rồi lưu riêng. Nếu đồng ý chia sẻ văn bản và nhãn để huấn luyện, hãy chọn Gửi duyệt. Trước khi gửi bộ rỗng cần xác nhận.
4. **Gán nhãn & duyệt** cho phép lọc hàng chờ. Admin độc lập có thể duyệt hoặc trả lại trong mục Bản gửi huấn luyện. Chủ kho có thể mở lại kèm lý do. Tab Lịch sử hiển thị thay đổi của từng phiên bản.
5. **Tập dữ liệu** cho phép tạo bản nháp từ dữ liệu đã duyệt, xem phân bố và các mẫu, khóa phiên bản, xuất JSONL hoặc huấn luyện. Cần ít nhất hai mẫu train với bộ nhãn khác nhau.
6. **Mô hình** hiển thị chỉ số đánh giá, cấu hình, kiểm tra tệp và lịch sử triển khai gần đây. Chọn mô hình ứng viên để kích hoạt, hoặc chọn mô hình đã lưu trữ để khôi phục.
7. **Phân loại AI** dùng để thử văn bản và không lưu kết quả. Muốn lưu dự đoán, mở tài liệu đã trích xuất, chọn Dự đoán AI rồi Dự đoán và lưu. Kiểm tra nhãn trước khi xác nhận hoặc sửa để gửi duyệt. Phản hồi thay thế nhãn của bộ hiện tại. Bản đang chờ duyệt hoặc đã duyệt cần được mở lại trước.
8. Sau khi phản hồi được duyệt, admin chọn **Mô hình → Huấn luyện lại**. Cần có phản hồi đủ điều kiện trong tập train. Đợi thao tác đồng bộ hoàn tất trước khi rời trang. Mô hình mới cần được kích hoạt riêng.

## Chạy frontend trực tiếp

Dùng Node.js 22.12 trở lên với npm, backend ở 127.0.0.1:8000. Trong frontend chạy `npm ci` rồi `npm run dev`. DOC_API_PROXY dùng để đổi địa chỉ backend cho Vite. Có thể đặt VITE_API_URL khi build nếu cần URL API tuyệt đối có đuôi /api và cấu hình CORS phù hợp.

Chạy `npm run build` để tạo frontend/dist. Nếu phục vụ bản build độc lập, cấu hình máy chủ web chuyển tiếp /api sang backend. Docker Compose dùng Vite cho môi trường phát triển, chưa cấu hình máy chủ HTTPS sản xuất.

## Kiểm thử

- Trong backend với Python 3.12 và requirements-dev.txt, chạy `python -m pytest -q` và `ruff check .`.
- Trong frontend, giữ môi trường Python trên đang kích hoạt để lệnh python gọi đúng phiên bản. Chạy `npm ci`, `npx playwright install chromium` và `npm test`. Nếu đã có Chrome trên Windows, đặt `$env:BROWSER_CHANNEL="chrome"` trong PowerShell thay cho bước cài Chromium.
- Playwright chạy FastAPI trên loopback với SQLite và thư mục lưu tệp tạm. Dữ liệu và tài khoản thử chỉ có trong phiên kiểm thử. Các ảnh trong hướng dẫn được tạo từ phiên này.
