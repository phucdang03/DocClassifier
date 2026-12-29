# Sprint 35 · Phân loại chủ đề bằng E5 cục bộ

Bản này mở rộng script độc lập cho marketplace. Website và gói huấn luyện cục bộ Sprint 32 giữ nguyên. Mặc định vẫn là phrase. Không đưa trọng số, tài liệu kiểm thử hoặc tệp người dùng vào ZIP.

## R35.1 · Chọn cách phân loại

| Nhu cầu | Cách dùng |
|---|---|
| Tìm cụm từ như Hợp đồng | Mặc định phrase, chấp nhận khác dấu với cụm nhiều từ |
| Giữ tên nhãn khi tài liệu viết tắt | Thêm `--label="Bảo hiểm" --alias="Bảo hiểm=BHYT"`. Tối đa 4 cách viết cho mỗi nhãn |
| Tìm rộng, chấp nhận nhiều gợi ý thừa | `--match=overlap` |
| Phân loại chủ đề rộng khi có sẵn E5 | `--match=semantic --e5-dir "D:\Models\e5-small"` |

Bí danh được so khớp trực tiếp ở phrase và overlap. Với semantic, chúng bổ sung ngữ cảnh cho nhãn. Năm chủ đề có sẵn mô tả tiếng Việt là Tài chính, Nhân sự, Pháp lý, Công nghệ và Giáo dục. Nhãn khác dùng tên và bí danh được cung cấp.

## R35.2 · Thử với PowerShell

Tạo gói từ gốc kho bằng `python scripts/package_skill.py --marketplace doc-classifier-agensi-sprint35.zip` hoặc dùng ZIP có sẵn của tác giả. Giải nén vào thư mục mới. Từ thư mục chứa ZIP, chạy trong môi trường Python 3.12 đã cài sẵn. Thay đường dẫn tài liệu và mô hình trước khi chạy.

~~~powershell
Expand-Archive -LiteralPath .\doc-classifier-agensi-sprint35.zip -DestinationPath .\demo35
$script = ".\demo35\doc-classifier\scripts\preview.py"
$docs = "D:\TaiLieuMau"
python -I -B $script $docs --label "Bảo hiểm" --alias "Bảo hiểm=BHYT" --label "Học phí"
~~~

TXT mặc định chỉ cần Python. PDF có chữ dùng pypdf, DOCX dùng python-docx. Chế độ semantic cần hai tệp [model.onnx](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/model.onnx) và [tokenizer.json](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/tokenizer.json) trong cùng thư mục riêng. Nếu đã có bản Sprint 21 thì dùng lại. Riêng model.onnx khoảng 449 MiB. Cài phần phụ thuộc trong môi trường ảo trước khi dùng. Script không tự tải hay cài đặt.

~~~powershell
python -m pip install numpy==2.5.5 onnxruntime==1.22.1 tokenizers==0.21.4 pypdf==7.4.0 python-docx==1.2.0
python -I -B $script $docs --match semantic --e5-dir "D:\Models\e5-small" --label "Tài chính" --label "Nhân sự" --label "Pháp lý" --label "Công nghệ" --label "Giáo dục"
~~~

Hai tệp phải khớp SHA-256 đã ghim trong dự án. Thiếu thư viện hoặc sai mô hình thì lệnh dừng. Mỗi tài liệu được chia tối đa 4 đoạn, mỗi đoạn 900 ký tự và tối đa 512 token. Cờ partial báo cắt nội dung hoặc thiếu lớp chữ. Lấy điểm cosine cao nhất theo đoạn. Giữ tối đa 3 nhãn đạt 0,84 và cách nhãn đầu tối đa 0,012. Hai ngưỡng thử nghiệm dựa trên validation của vi94 và một số câu ngoài chủ đề. Không diễn giải các điểm này thành xác suất. no_match nghĩa là chưa có gợi ý vượt ngưỡng. Nội dung ở cuối tệp dài có thể bị bỏ sót. Script chỉ đọc, in JSON, không gán nhãn hoặc di chuyển tệp. Kết quả trong phiên agent có thể để lộ tên tệp và nhãn.

## R35.3 · Đánh giá

[Chỉ số chi tiết](quality35.json) · [Nguồn và nhãn đã chốt](../scripts/fixtures/wiki35.json). Dùng cùng bộ nhãn ở từng tập. Top 1 đếm tệp có nhãn đầu đúng. Khớp trọn bộ yêu cầu không thiếu hoặc thừa nhãn. Micro-F1 tính trên các cặp tệp và nhãn.

| Tập | Chế độ | Top 1 | Có ít nhất một nhãn đúng | Khớp trọn bộ | Micro-F1 |
|---|---|---:|---:|---:|---:|
| vi94 test, 20 mẫu tổng hợp | phrase | 3 | 3 | 0 | 0,1714 |
| vi94 test | overlap | 4 | 5 | 1 | 0,2439 |
| vi94 test | semantic | 19 | 19 | 12 | 0,8667 |
| wiki35, 40 đoạn công khai | phrase | 21 | 21 | 18 | 0,5915 |
| wiki35 | overlap | 24 | 35 | 2 | 0,4730 |
| wiki35 | semantic | 27 | 28 | 25 | 0,7467 |

Trên wiki35, semantic bỏ trống 11 tệp và đưa ra 7 nhãn thừa. Nếu ưu tiên tìm đủ ứng viên để người dùng lọc thủ công, overlap khớp ít nhất một nhãn ở 35 tệp nhưng tạo 73 nhãn thừa. Không dùng các chỉ số này để tự động duyệt.

Nguồn wiki35 là các tác giả Wikipedia tiếng Việt theo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Chọn 8 bài mỗi chủ đề, bỏ lỗi tải và bản trùng, chốt một nhãn chính theo chủ đề ở commit bf5062a trước khi đo. Với từng phiên bản trong danh mục, lấy các đoạn p thuộc mw-content-text nằm ngoài table, thu gọn khoảng trắng, giữ đoạn dài hơn 40 ký tự, nối bằng LF rồi lấy tối đa 1.800 ký tự đầu. Mỗi đoạn được lưu UTF-8 theo số tệp, kiểm tra SHA-256. Không lưu toàn văn trên GitHub. Đây là bộ đối chiếu do người triển khai chọn nhãn, chưa có đánh giá viên độc lập. Bài bách khoa có thể thuộc nhiều lĩnh vực và khác hồ sơ doanh nghiệp.

Chạy `python scripts/quality35.py --e5-dir D:\Models\e5-small` từ gốc dự án để đo cả hai phần validation và test vi94. Thêm `--wiki D:\wiki35` nếu có đủ đoạn đã trích khớp mã băm. Chạy `python -m unittest discover -s scripts` cho kiểm thử không cần E5.

## R35.4 · Kiểm tra agent

Codex CLI và Claude Code nhận diện doc-classifier khi khởi tạo. Đã thử script riêng với văn bản học bổng, kế toán và lễ hội âm nhạc. Kết quả lần lượt là Giáo dục, Tài chính và no_match. Chưa kiểm tra hội thoại tự chọn công cụ, luồng mua thật, hay việc Agensi chấp nhận tùy chọn trọng số có sẵn trên máy. Chưa phát hành. Bước tiếp theo là đo trên tài liệu nghiệp vụ có phép và kiểm chứng quy trình agent thực tế.
