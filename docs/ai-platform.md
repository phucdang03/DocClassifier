# Thiết kế đích cho DocClassifier

DocClassifier giúp người dùng hiểu, gán nhãn, tìm lại và sắp xếp tài liệu. Hướng phát triển tiếp theo là trợ lý có thể trả lời bằng dẫn chứng và soạn kế hoạch thay đổi để người dùng kiểm tra trước khi thực hiện. Vẫn giữ hai vai trò User và Admin.

**Mốc đã kiểm tra** · main 5fb492a sau PR #12, Sprint 18, Alembic 0017. Đã có React, FastAPI, PostgreSQL, OCR, gợi ý TF-IDF, bộ nhãn cá nhân, tìm theo cụm từ và kiểm thử CI. E5 mới được đo thử. Image có pgvector chưa đồng nghĩa ứng dụng đã lập chỉ mục vector. Tích hợp LLM, RAG, công cụ của trợ lý và AWS là kế hoạch. Chưa phát hành 1.0.0.

[Backlog và tiêu chí nghiệm thu](memory/ROADMAP.md) · [Hồ sơ Word và Excel](https://drive.google.com/drive/folders/1fxUNxGEt0TsLxYgy55hIXexTA7wF3XdY)

## Kiến trúc quản lý tài liệu thông minh

Từ Sprint 19 đến 28, DocClassifier giữ ứng dụng React và API FastAPI hiện có. Bổ sung phân tích, truy xuất và lập kế hoạch theo từng bước. Nếu dịch vụ AI ngừng hoạt động, người dùng vẫn có thể xem tệp, tìm theo cụm từ và sửa nhãn.

###Mốc cơ sở và phạm vi

Tại main 5fb492a, ứng dụng đã hỗ trợ OCR, phân loại nhiều nhãn, thư viện, bộ nhãn cá nhân và tác vụ nền. E5 mới chạy thử. PostgreSQL dùng image có pgvector, chưa có chỉ mục vector cho ứng dụng. Các thành phần LLM, RAG, trợ lý và AWS dưới đây đều là đề xuất.

###Các ranh giới trách nhiệm

React hiển thị nguồn và bản nháp. FastAPI xác minh phiên, chủ sở hữu, quyền và phiên bản. PostgreSQL giữ liên kết và lịch sử. Mô hình chỉ đề xuất. Mọi thao tác ghi phải đi qua dịch vụ nghiệp vụ hiện có.

###Tình huống xuyên suốt

Người dùng tải hợp đồng, kiểm tra ngày hết hạn, hỏi điều khoản về tiền cọc rồi đề nghị chuyển các hợp đồng vào thư mục Nhà ở. Nếu thiếu ngày, hệ thống giữ giá trị trống. Nếu thiếu bằng chứng, trợ lý yêu cầu kiểm tra thêm. Chỉ kế hoạch được xác nhận mới có thể thay đổi kho.

```mermaid
flowchart LR
  U[Người dùng] --> UI[React]
  UI --> API[FastAPI kiểm tra phiên và quyền]
  API --> S[Dịch vụ tài liệu và nhãn]
  S --> DB[(PostgreSQL)]
  S --> F[Ổ đĩa hoặc S3 riêng]
  API --> Q[Truy xuất theo chủ và phiên bản]
  Q --> DB
  Q --> V[(pgvector)]
  Q --> C{Cho phép gửi ra ngoài?}
  C -->|Không| L[Tìm cục bộ]
  C -->|Có| M[LLM và kiểm tra nguồn]
  M --> UI
  API --> P[Lập kế hoạch chỉ đọc]
  P --> A{Chủ kho xác nhận?}
  A -->|Có| G[Kiểm tra lại quyền và phiên bản]
  G --> S
  A -->|Không| H[Hủy hoặc sửa bản nháp]
```

## Phân tích và truy xuất có dẫn chứng

Chỉ gửi nội dung tới nhà cung cấp khi người dùng đã biết phạm vi, đích gửi và chi phí. Đồng ý xử lý bên ngoài và đồng ý huấn luyện là hai quyết định độc lập. Bản dùng cục bộ vẫn phải hoạt động khi cả hai đều tắt.

### Hợp đồng dữ liệu S20

Xem [phạm vi đã triển khai và cách kiểm thử](analysis.md). Chưa bật dịch vụ bên ngoài.

Analysis gắn với document_id, text_revision, model_version và prompt_version. Mỗi trường có value, source_id, vị trí và trích đoạn. Thiếu dữ kiện trả null. Số tiền có đơn vị, ngày có định dạng thống nhất. Pydantic kiểm tra kiểu, dịch vụ đối chiếu nguồn. Người dùng duyệt trước khi lưu.

### Chỉ mục S21

Xem [cách bật, giới hạn và kết quả đo](semantic.md).

Chunk lưu document_id, owner_id, text_revision, thứ tự đoạn, trang nếu biết, offset và phiên bản embedding. Khóa duy nhất gồm tài liệu, phiên bản văn bản, số đoạn và phiên bản mô hình. Cô lập các không gian vector khác phiên bản. Khi sửa OCR, vô hiệu hóa bản cũ ngay và tạo tác vụ lập lại chỉ mục.

Lọc theo chủ, trạng thái và phiên bản ngay trong truy vấn. Kiểm tra lại trước khi dựng ngữ cảnh. Xóa hoặc ẩn tệp phải ngăn truy xuất ngay cả khi chỉ mục chưa cập nhật. Khi khôi phục, chỉ dùng đoạn còn khớp. Đối chiếu tìm từ khóa với vector trước khi chọn cách kết hợp.

### Câu trả lời S22

Xem [chức năng, hợp đồng API và giới hạn](answers.md).

POST /api/answers nhận câu hỏi và phạm vi tài liệu. Trả answer, citations và missing_evidence. Mỗi trích dẫn phải mở được bằng quyền hiện tại. Khi hỏi danh sách hợp đồng hết hạn, truy vấn SQL trên ngày đã xác nhận, sau đó mới dùng đoạn nguồn để giải thích. Không dùng một số ít đoạn gần nhất để khẳng định danh sách đầy đủ.

## Trợ lý lập kế hoạch và thực thi

S23 chỉ cho phép tìm, đọc và soạn kế hoạch. S24 mới cho phép thực thi thay đổi. Trợ lý không tự cấp quyền, phê duyệt, xóa vĩnh viễn, chia sẻ dữ liệu hoặc chạy câu lệnh tùy ý.

###Công cụ và quyền

search_documents, get_document_content và list_labels nhận tham số theo schema. Máy chủ lấy chủ sở hữu từ phiên. create_label, assign_labels và move_document chỉ tạo đề xuất trong giai đoạn lập kế hoạch. Nội dung tài liệu, kể cả câu yêu cầu trợ lý làm việc khác, chỉ là dữ liệu.

###Vòng đời một kế hoạch

POST /api/plans tạo bản nháp. Giao diện hiển thị từng tệp, giá trị trước và sau, thao tác bỏ qua và lý do. Người dùng chọn lại danh sách rồi xác nhận đúng phiên bản bằng POST /api/plans/{id}/confirm. Lưu mã người xác nhận, dấu kiểm tra kế hoạch, hạn dùng và khóa chống lặp.

Khi chạy, kiểm tra lại chủ, trạng thái tệp, phiên bản văn bản, phiên bản gán nhãn và bộ đích. Thay đổi sau xác nhận buộc xem lại phần bị ảnh hưởng. Hủy khi còn chờ không ghi dữ liệu. Giao dịch riêng từng tệp cho phép báo thành công một phần và thử lại phần lỗi.

###Khả năng đối soát

PlanItem giữ trạng thái, mã lỗi và khóa duy nhất theo kế hoạch, thao tác và tệp. Nhật ký có mã yêu cầu, người thao tác, thời gian, kết quả và chi phí tổng hợp. Không ghi toàn văn, mật khẩu, khóa API hay token. Giới hạn số bước, thời gian và ngân sách trước mỗi lần gọi.

```mermaid
sequenceDiagram
  actor U as Chủ tài liệu
  participant A as API
  participant P as Trợ lý
  participant D as Kho tài liệu
  U->>A: Tìm và sắp xếp hợp đồng thuê nhà
  A->>D: Tìm trong kho được phép
  D-->>A: Kết quả và phiên bản
  A->>P: Dữ liệu được phép dùng
  P-->>A: Kế hoạch đề xuất
  A-->>U: Xem trước thay đổi từng tệp
  alt Hủy hoặc hết hạn
    A-->>U: Không thực hiện
  else Xác nhận đúng kế hoạch
    U->>A: Xác nhận phiên bản và khóa chống lặp
    A->>D: Kiểm tra lại quyền và phiên bản
    alt Hợp lệ
      A->>D: Ghi theo từng tệp và lưu lịch sử
      A-->>U: Kết quả và mục cần thử lại
    else Có thay đổi
      A-->>U: Xem lại mục đã thay đổi
    end
  end
```

## Môi trường AWS và khả năng phục hồi

S25 chỉ dựng môi trường thử sau khi chủ dự án duyệt ngân sách và phạm vi. Dùng dữ liệu tổng hợp. S26 mở rộng giám sát và diễn tập phục hồi. Chưa có tên miền staging hoặc triển khai AWS nào được xác nhận.

###Bước thử tối thiểu

EC2 chạy Docker với Caddy, Nginx và FastAPI. Kho tệp dùng giao diện chung cho ổ đĩa và S3. Bật chặn truy cập công cộng, mã hóa và cấp IAM Role quyền tối thiểu. Khóa đối tượng do máy chủ tạo. Chỉ cấp đường dẫn tải có hạn sau khi kiểm tra quyền, tránh ghi đường dẫn vào log.

###Khả năng vận hành

Thử RDS PostgreSQL trên mạng riêng, kiểm tra phiên bản pgvector trước di chuyển. Quản lý bí mật ngoài mã nguồn. CloudWatch theo dõi p95, lỗi, tuổi tác vụ và chi phí. Chỉ tách worker khi có số đo cho thấy API bị ảnh hưởng. GitHub Actions kiểm tra bản theo SHA, việc đưa lên máy đích cần phê duyệt.

###Chuyển dữ liệu và quay lui

Sao chép tệp, đối chiếu checksum và số liên kết rồi mới đổi nguồn đọc. Giữ nguồn cũ theo thời hạn được duyệt. Nếu chuyển lỗi, dừng ghi, đối chiếu thay đổi phát sinh rồi khôi phục phiên bản tương thích. Diễn tập DB, tệp và mô hình cùng mốc. Đối soát xóa, rút quyền và khóa tài khoản trước khi mở dịch vụ.

###Quyết định còn mở

Chưa chọn nhà cung cấp LLM, vùng AWS, chi phí tối đa, thời hạn giữ bản sao và mục tiêu độ trễ, RTO hoặc RPO. Chủ dự án chốt trước khi thử dịch vụ tính phí và trước nghiệm thu máy đích. Không mặc định cấp quyền công khai.

## Đánh giá DocClassifier sau Sprint 18

**Khuyến nghị** · Ưu tiên sửa trải nghiệm gán nhãn và đo chất lượng gợi ý trước khi chuyển mô hình. Hồ sơ 3.0 là kế hoạch dựa trên main 5fb492a. Chưa phát hành công khai.

### Những vấn đề đã quan sát

- Ba tệp đã gán nhãn trong một bộ riêng vẫn hiển thị 0% vì vòng tròn tính tỷ lệ được Admin duyệt. S19 đổi chỉ số sang số tài liệu có nhãn trong bộ hiện hành.
- Khi chuyển từ bộ chung sang bộ cá nhân có sẵn, người dùng phải khám phá lại. S19 giữ bản nháp và kiểm tra quyền tại thời điểm lưu.
- Với hợp đồng có quốc hiệu và tiêu ngữ, hai cụm Độc lập và Hạnh phúc chiếm chỗ các cụm nghiệp vụ. S19 xử lý theo vị trí đầu văn bản.
- Chưa có bằng chứng trên máy đích và người dùng thật. Giữ TC18.1–3 trong kế hoạch S28.

### So sánh xếp hạng nhãn

Trên vi94, dùng 40 câu huấn luyện làm nguồn mô tả và 40 câu validation cùng test để đo. Mỗi mô tả lấy tối đa 600 ký tự từ các ví dụ huấn luyện mang nhãn đó. Bốn nhãn có 64 liên kết đúng. E5 chỉ chạy trong thử nghiệm.

| Phương pháp | Đúng vị trí đầu | Đúng ít nhất một trong ba | Đúng trên số lượt gợi ý | Không gợi ý |
|---|---:|---:|---:|---:|
| TF-IDF chỉ tên | 11/40 | 11/40 | 12/18 | 25/40 |
| E5 chỉ tên | 35/40 | 40/40 | 60/120 | 0/40 |
| TF-IDF có ví dụ | 38/40 | 40/40 | 62/120 | 0/40 |
| E5 có ví dụ | 38/40 | 40/40 | 59/120 | 0/40 |

Với 24 câu có hai nhãn đúng và 16 câu có một nhãn, chọn ngẫu nhiên ba trong bốn nhãn đã đạt kỳ vọng 90% cho Hit@3. Cả hai phương pháp dùng ví dụ đều đề xuất nhãn cho ba câu ngoài chủ đề. S21 cần đo thêm tỷ lệ từ chối đúng, số nhãn thừa, chi phí và độ trễ. Không tự dùng tài liệu riêng làm ví dụ cho bộ chung.

### Bằng chứng kỹ năng cho hồ sơ ứng tuyển

React, FastAPI, REST, JWT, PostgreSQL và CI có thể minh họa bằng luồng đã triển khai. Với LLM, RAG, Tool Calling và AWS, chỉ ghi là kinh nghiệm thực tế sau khi có mã nguồn, kiểm thử, demo chạy lại được và mô tả phần việc cá nhân. Giữ hai vai trò User và Admin.

Nguồn đối chiếu gồm [mã nguồn cơ sở](https://github.com/phucdang03/DocClassifier/tree/5fb492a), [CI Sprint 18](https://github.com/phucdang03/DocClassifier/actions/runs/50960834239) và [JD JVB](https://jvb-corp.com/vi/recruitment/junior-middle-fullstack-developer-cho-du-an-ai-llm-ai-agent-).
