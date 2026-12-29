# Sprint 43 · Khôi phục nhãn phụ và hiệu chuẩn độ tin cậy

**Gợi ý nhiều nhãn hơn khi có căn cứ ở phần sau. Tiếp tục yêu cầu xác nhận.** Hiệu chuẩn chỉ dùng để đo ngoại tuyến. Hoãn phát hành và giữ mở UAT.

## R43.1 · Quy tắc

Khi văn bản dài ít nhất 300 ký tự, xét các dòng bắt đầu từ vị trí 180 trong giới hạn 24.000 ký tự. Cho phép khôi phục nhãn nếu cùng dòng có hai cụm khác nhau của một chủ đề với khoảng cách giữa hai vị trí bắt đầu tối đa 160 ký tự. Không đếm hai lần một cụm chỉ khác kiểu chữ hoặc khoảng trắng. Giữ trích đoạn và giới hạn ba nhãn. Có thể bổ sung khi E5 không chọn nhãn. Bỏ qua khi mô hình ML đang hoạt động hoặc nhãn có mô tả riêng. Không thay đổi quyền, tự lưu hoặc huấn luyện lại.

## R43.2 · Đối chứng Sprint 42 → 43

[multi43](../backend/tests/fixtures/multi43.jsonl) khóa ở 97c8d22. 15 cặp có 30 lượt nhãn, gồm 10 tài liệu xuống dòng và 5 tài liệu viết liền. Thêm 5 tài liệu một nhãn và 5 ngoài phạm vi. Các mẫu dùng chung đoạn văn và từ vựng với quy tắc. Chỉ dùng để kiểm tra hành vi, chưa đại diện cho nghiệp vụ. [wiki41](sprint41.md), [wiki42](sprint42.md) có một chủ đề chính mỗi bài trong phạm vi và đã dùng ở các sprint trước. Các nhãn phụ được tính thừa dù có thể hợp lý. Không dùng lịch sử cá nhân.

| Bộ · nguồn | TP / FP / FN trước → sau | Recall | Đúng trọn bộ trong phạm vi |
|---|---|---|---|
| 15 cặp · Từ vựng | 15/0/15 → 25/0/5 | 50% → 83,33% | 0 → 10 |
| 15 cặp · E5 | 12/0/18 → 18/0/12 | 40% → 60% | 2 → 6 |
| wiki42 · Từ vựng | 22/5/3 → 22/5/3 | 88% → 88% | 18 → 18 |
| wiki42 · E5 | 19/2/6 → 21/3/4 | 76% → 84% | 18 → 19 |
| wiki41 · Từ vựng | 36/8/4 → 36/10/4 | 90% → 90% | 31 → 30 |
| wiki41 · E5 | 32/0/8 → 36/2/4 | 80% → 90% | 32 → 34 |

Trên wiki42, E5 giảm precision từ 90,48% xuống 87,50%, micro-F1 tăng từ 0,8261 lên 0,8571. Hai chế độ từ chối đúng 10/10 bài ngoài phạm vi wiki42 và 5/5 mẫu ngoài phạm vi multi43. vi94 test giữ nguyên 27/0/5 với từ vựng và 26/2/6 với E5.

## R43.3 · Hiệu chuẩn ngoại tuyến

Tách riêng theo phương pháp và bộ nhãn. Với năm nhãn, ước lượng từ 40 bài wiki41 rồi kiểm tra trên wiki42 và multi43. Với bốn nhãn, dùng 20 mẫu validation vi94 rồi đánh giá 20 mẫu test. Dừng nếu trùng văn bản chuẩn hóa hoặc khác bộ nhãn trong một lần đối chứng.

Chỉ chấm các gợi ý đã trả về. Mốc cố định p = (số đúng + 1)/(tổng + 2) trên tập hiệu chuẩn. Ước lượng cho từng mức căn cứ là (số đúng của mức + 4p)/(tổng của mức + 4). Mức chưa có mẫu dùng p. Brier là trung bình bình phương sai số. ECE ở đây chia cố định theo ba mức căn cứ, tính trung bình có trọng số của sai lệch tuyệt đối giữa tỷ lệ đúng và ước lượng ở mỗi mức. Cả hai càng nhỏ càng tốt.

| Bộ · nguồn | Lượt gợi ý | Brier cố định → theo mức | ECE cố định → theo mức |
|---|---:|---|---|
| multi43 · Từ vựng | 30 | 0.05252 → 0.03419 | 0.22917 → 0.1849 |
| wiki42 · Từ vựng | 27 | 0.15283 → 0.15728 | 0.07948 → 0.0978 |
| multi43 · E5 | 21 | 0.00562 → 0.01255 | 0.075 → 0.06623 |
| wiki42 · E5 | 24 | 0.11188 → 0.12837 | 0.075 → 0.14564 |
| vi94 · Từ vựng | 27 | 0.00092 → 0.00007 | 0.0303 → 0.00711 |
| vi94 · E5 | 28 | 0.0692 → 0.03951 | 0.15179 → 0.04123 |

Ước lượng theo mức giảm Brier trên vi94 nhưng làm tăng trên wiki42 ở cả hai chế độ. E5 có đúng 2 mẫu mức thấp ở wiki41, chưa đủ để suy ra thứ tự tin cậy. Không chuyển các giá trị thành phần trăm trên giao diện hoặc dùng để tự động ra quyết định.

## R43.4 · Tái lập

Chuẩn bị hai thư mục ngoài Git theo hướng dẫn Sprint 42. Từ backend chạy lệnh sau, bỏ --e5-dir nếu chỉ đo từ vựng.

```sh
python -m app.scripts.evaluate43 --wiki41 /tmp/wiki41 --wiki42 /tmp/wiki42 --e5-dir /path/to/e5
python -m pytest -q tests/test_sprint43.py
```

Kiểm tra tiếp với hai người gán nhãn độc lập trên hồ sơ có phép. Chú ý văn bản bị mất xuống dòng sau OCR, cụm từ phủ định và các nhãn thừa trên tài liệu một chủ đề.
