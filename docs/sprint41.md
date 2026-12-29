# Sprint 41 · Đánh giá văn bản công khai và tối ưu phân loại

**Ứng dụng chỉ gợi ý. Người dùng vẫn chọn và lưu nhãn.** Hoãn phát hành và giữ mở UAT với hồ sơ nghiệp vụ có phép.

## R41.1 · Nguồn và thiết kế

[Danh mục wiki41](../scripts/fixtures/wiki41.json) chốt ở f2ceb9d trước phép đo. Mỗi chủ đề có 8 bài của các tác giả Wikipedia tiếng Việt, tổng cộng 40 bài với 1 nhãn chính do người triển khai chọn theo chủ đề. Tên, mã phiên bản và SHA-256 không trùng wiki35. Bỏ trang thiếu nội dung, không truy cập được hoặc trùng. Không đưa toàn văn vào Git. Mỗi liên kết oldid trong danh mục dẫn đến phiên bản và lịch sử tác giả của bài gốc. Tham khảo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Đoạn trích gồm các đoạn p trong mw-content-text ngoài bảng, thu gọn khoảng trắng, giữ đoạn dài hơn 40 ký tự, nối bằng LF và lấy tối đa 1.800 ký tự đầu. Không đưa tên tệp, trường tiêu đề hay nhãn tham chiếu vào văn bản chấm điểm. Câu mở đầu có thể chứa tên chủ đề. Không dùng bài khác làm lịch sử trên bộ này. Nhãn tham chiếu chưa có người đánh giá thứ hai. Một bài có thể liên quan nhiều chủ đề, nên “thừa” chỉ có nghĩa là ngoài tập nhãn tham chiếu.

vi94 dùng 40 mẫu train cho lịch sử, 20 mẫu validation để kiểm tra thiết kế và 20 mẫu test có 32 lượt nhãn để đối chứng. vi94 đã được dùng ở các sprint trước. Từ vựng dựa trên hồ sơ chủ đề và ví dụ phát triển. Mốc khóa mã xếp hạng là 508b67a. Không huấn luyện lại mô hình.

## R41.2 · Căn cứ gợi ý

Khi cả ML và ngữ nghĩa đều không hoạt động, thêm căn cứ theo cụm cho năm chủ đề chuẩn không có mô tả riêng. Khớp từ nguyên vẹn, không phân biệt hoa thường, giới hạn 24.000 ký tự. Một cụm phải bắt đầu trong 180 ký tự đầu hoặc có thêm cụm khác cùng chủ đề. Tính tối đa ba cụm khác nhau, cộng 0,6 + 0,1 mỗi cụm vào điểm xếp hạng của nhãn. Giữ tối đa ba nhãn và hiển thị cụm đầu tiên. Lịch sử cá nhân vẫn mặc định tắt. Nếu mô hình hoạt động nhưng không chọn nhãn thì không bổ sung cụm. Có thể gợi ý sai khi câu phủ định hoặc dùng thuật ngữ theo nghĩa khác.

## R41.3 · Kết quả

| Bộ và cấu hình | Đúng đầu | Đúng toàn bộ | Trống | TP / FP / FN | Micro-F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| wiki41 cũ | 23/40 | 22/40 | 0 | 23 / 18 / 17 | 0,5679 |
| wiki41 thêm cụm | 33/40 | 26/40 | 0 | 37 / 18 / 3 | 0,7789 |
| wiki41 có E5 | 32/40 | 28/40 | 0 | 33 / 12 / 7 | 0,7765 |
| vi94 cũ | 5/20 | 1/20 | 13 | 5 / 2 / 27 | 0,2564 |
| vi94 thêm cụm | 19/20 | 16/20 | 1 | 27 / 0 / 5 | 0,9153 |
| vi94 cũ và lịch sử | 9/20 | 4/20 | 10 | 10 / 2 / 22 | 0,4545 |
| vi94 thêm cụm và lịch sử | 19/20 | 15/20 | 1 | 27 / 1 / 5 | 0,9000 |
| vi94 có E5 | 19/20 | 12/20 | 1 | 26 / 2 / 6 | 0,8667 |
| vi94 E5 và lịch sử | 20/20 | 14/20 | 0 | 29 / 3 / 3 | 0,9062 |

Micro-F1 = 2TP / (2TP + FP + FN). Đúng đầu là nhãn đầu thuộc đáp án. Đúng toàn bộ đòi hỏi khớp tập nhãn. Trên validation, thêm cụm với lịch sử tăng từ 7 lên 20 tệp khớp toàn bộ. Trên wiki41, số bài khớp toàn bộ tăng ở Công nghệ (3 → 6), Pháp lý (2 → 6), Tài chính (4 → 5), giảm ở Giáo dục (7 → 4) và Nhân sự (6 → 5). Cần kiểm tra độ chính xác các nhãn phụ với người duyệt độc lập. Chênh lệch nhỏ về Micro-F1 giữa E5 và cụm trên 40 bài chưa đủ để chọn cấu hình mặc định.

## R41.4 · Chạy lại

Từ gốc dự án, dùng Python 3.12 và môi trường thử riêng. Bước lấy dữ liệu cần mạng và lxml (đã thử 6.2.1). Tệp đã có được kiểm tra và giữ nguyên. Nếu nội dung trang thay đổi, dừng khi SHA-256 không khớp. Chạy ngoại tuyến khi đã có đủ tệp.

```bash
python scripts/fetch_wiki41.py /path/outside/repo/wiki41
cd backend
export DATABASE_URL=sqlite://
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
python -m app.scripts.evaluate41 --wiki-dir /path/outside/repo/wiki41
python -m pytest -q tests/test_sprint41.py tests/test_sprint40.py
```

Để đối chiếu E5, thêm --e5-dir với [mô hình đã kiểm tra](semantic.md) và phụ thuộc requirements-e5.txt. Các phép đo công khai và E5 chạy riêng trên máy. CI không tải Wikipedia. CI và kiểm tra ứng viên yêu cầu vi94 không lịch sử đạt ít nhất 16 tệp đúng toàn bộ, 27 lượt nhãn đúng, không thừa nhãn. Khi dùng lịch sử, yêu cầu ít nhất 15 tệp đúng toàn bộ, 27 lượt nhãn đúng và tối đa một nhãn thừa. Đây là mốc chống hồi quy kỹ thuật. Xem thêm [điều kiện phát hành](sprint40.md).
