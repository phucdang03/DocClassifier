# Sprint 29 · Dự đoán và xem trước thay đổi

Trong backend/app/docclassifier_core, inference dùng NumPy và scikit-learn. planning chỉ dùng thư viện chuẩn. Có thể sao chép riêng thư mục docclassifier_core để dùng trong tiến trình Python. Website nhập cùng mã qua app.docclassifier_core.

## Chạy thử độc lập

Với Python 3.12 và môi trường backend đã cài thư viện, mở Python từ backend/app rồi chạy đoạn sau. Dữ liệu và mô hình chỉ để minh họa cách nối hai hàm.

```python
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from docclassifier_core.inference import classify_text
from docclassifier_core.planning import preview_changes

texts = ["hợp đồng thuê nhà", "thuê nhà", "học phí", "học bổng"]
vec = TfidfVectorizer()
x = vec.fit_transform(texts)
bundle = dict(
    vectorizer=vec, threshold=0.5, label_ids=[1, 2],
    names={1: "Nhà ở", 2: "Giáo dục"},
    estimators=[LogisticRegression().fit(x, y) for y in ([1,1,0,0], [0,0,1,1])],
)
result = classify_text(bundle, "thuê nhà")
targets = [s["name"] for s in result["scores"] if s["selected"]]
plan = preview_changes([], None, matches=True, targets=targets)
assert plan["after"]["labels"] == ["Nhà ở"]
print(plan)
```

## Ranh giới xử lý

- R29.1 · Cung cấp mô hình đã kiểm tra nguồn gốc và văn bản đã trích xuất. Không nạp pickle từ người dùng. Điểm bằng ngưỡng được chọn. Nếu không có đặc trưng, trả scores rỗng. Văn bản trắng và xác suất sai gây lỗi.
- R29.2 · Truyền tên nhãn đã chuẩn hóa trong cùng bộ. Hàm chỉ mô tả trạng thái trước và sau. Thành phần gọi hàm phải kiểm tra quyền, xác nhận phạm vi và duyệt lại dữ liệu trước khi ghi. Trên web mỗi lệnh vẫn chỉ nhận một nhãn đích. Tên thư mục là dữ liệu hiển thị, chưa được kiểm tra như đường dẫn hệ điều hành.
- R29.3 · Từ backend chạy `python -m pytest -q tests/test_classifier_core.py tests/test_agent.py tests/test_plans.py tests/test_predictions.py tests/test_training.py`. Kiểm tra import tách biệt, trường hợp không khớp, điểm bằng ngưỡng và luồng web.

Sprint 30 dự kiến thử CLI chỉ đọc trên thư mục do người dùng chọn. Chưa tích hợp Agensi hay phân phối mô hình.
