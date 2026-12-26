# DocClassifier và định hướng sản phẩm

DocClassifier giúp người dùng hiểu, gán nhãn, tìm lại và sắp xếp tài liệu. Hướng phát triển tiếp theo là trợ lý có thể trả lời bằng dẫn chứng và soạn kế hoạch thay đổi để người dùng kiểm tra trước khi thực hiện. Vẫn giữ hai vai trò User và Admin.

**Hồ sơ hiện hành** · Xem [Sprint 28](../sprint28.md) cho trạng thái theo tính năng và giới hạn kiểm thử.

**Mốc lịch sử** · main 5fb492a sau PR #12, Sprint 18, Alembic 0017. Đã có React, FastAPI, PostgreSQL, OCR, gợi ý TF-IDF, bộ nhãn cá nhân, tìm theo cụm từ và kiểm thử CI. E5 mới được đo thử. Image có pgvector chưa đồng nghĩa ứng dụng đã lập chỉ mục vector. Tích hợp LLM, RAG, công cụ của trợ lý và AWS là kế hoạch. Chưa phát hành 1.0.0.

Tình huống xuyên suốt là một người tải hợp đồng thuê nhà, kiểm tra tiền cọc và ngày hết hạn, xem nguồn, xác nhận nhãn và tìm lại hợp đồng. Trợ lý có thể đề xuất sắp xếp nhiều tệp. Chỉ chủ sở hữu được xác nhận thay đổi trong kho riêng.

[Đặc tả và sơ đồ](../ai-platform.md) · [Lộ trình và kiểm thử](ROADMAP.md) · [Hồ sơ 3.0 trên Drive](https://drive.google.com/drive/folders/1fxUNxGEt0TsLxYgy55hIXexTA7wF3XdY) · [Hồ sơ 2.0 lưu trữ](https://drive.google.com/drive/folders/1T-bT_nSeNcDP19dZmEiYlnao5U5aZILx)

Phiên bản hồ sơ độc lập với phiên bản phần mềm. Dùng mã nguồn, PR đã gộp và CI để xác nhận trạng thái. Công nghệ mới chỉ được ghi nhận là đã triển khai khi có bằng chứng chạy được.
