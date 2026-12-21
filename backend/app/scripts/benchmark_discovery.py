"""TC14.2. Run once per engine in separate Linux processes, using synthetic data only."""

import argparse
import resource
from pathlib import Path
from time import perf_counter, process_time
from types import SimpleNamespace

LABELS = [
    ("Nhà ở", "Hợp đồng thuê nhà, đặt cọc, căn hộ"),
    ("Nhân sự", "Hợp đồng lao động, tuyển dụng nhân viên"),
    ("Tài chính", "Báo cáo chi phí, doanh thu, lợi nhuận"),
    ("Y tế", "Khám bệnh, đơn thuốc, điều trị"),
    ("Giáo dục", "Kế hoạch học tập, lịch thi, sinh viên"),
    ("Giao hàng", "Vận chuyển, bưu kiện, đơn hàng"),
    ("Du lịch", "Đặt phòng khách sạn, vé máy bay"),
    ("Công nghệ", "Phần mềm, lập trình, hệ thống máy tính"),
]
CASES = [
    (0, "Hợp đồng thuê nhà quy định tiền đặt cọc và giá thuê căn hộ."),
    (1, "Nhân viên ký hợp đồng lao động sau thời gian thử việc."),
    (2, "Báo cáo doanh thu quý này và chi phí hoạt động."),
    (3, "Bác sĩ ghi đơn thuốc điều trị viêm phổi."),
    (4, "Trường đại học công bố lịch thi cho sinh viên."),
    (5, "Bưu kiện đang trên đường vận chuyển đến người nhận."),
    (6, "Xác nhận đặt phòng khách sạn và vé máy bay khứ hồi."),
    (7, "Lập trình phần mềm quản lý hệ thống máy tính."),
    (0, "Chủ trọ yêu cầu trả tiền chỗ ở trước hai tuần."),
    (1, "Doanh nghiệp tìm ứng viên mới cho vị trí kế toán."),
    (2, "Bảng cân đối kế toán cuối quý cho thấy lỗ ròng."),
    (3, "Bác sĩ chỉ định chụp X quang sau tai nạn."),
    (4, "Giảng viên hướng dẫn làm luận văn tốt nghiệp."),
    (5, "Shipper đã chuyển gói đồ đến địa chỉ khách yêu cầu."),
    (6, "Chuyến nghỉ dưỡng kéo dài ba đêm ở Đà Nẵng."),
    (7, "Máy chủ cần nâng cấp bộ nhớ để xử lý dữ liệu."),
]


def e5(folder):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    tokenizer.enable_truncation(max_length=512)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(
        str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"]
    )

    def embed(batch):
        enc = tokenizer.encode_batch(batch)
        ids = np.array([x.ids for x in enc])
        mask = np.array([x.attention_mask for x in enc])
        output = session.run(
            None, dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        )[0]
        vec = (output * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        return vec / np.linalg.norm(vec, axis=1, keepdims=True)

    index = embed([f"query: {name} {name} {desc}" for name, desc in LABELS])

    def search(text):
        scores = index @ embed(["query: " + text])[0]
        return scores.argsort()[::-1][:3]

    return search


def tfidf():
    from app.services.discovery import rank

    labels = [SimpleNamespace(id=i, name=n, description=d) for i, (n, d) in enumerate(LABELS)]
    return lambda text: [x["label_id"] for x in rank(text, labels)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--e5", type=Path)
    args = parser.parse_args()
    start = perf_counter()
    search = e5(args.e5) if args.e5 else tfidf()
    ready = perf_counter()
    cpu = process_time()
    hits = covered = 0
    for target, text in CASES:
        ids = search(text)
        hits += int(target in ids)
        covered += int(len(ids) > 0)
    print(
        dict(
            count=len(CASES),
            covered=covered,
            hits3=hits,
            cpu_ms=round(1000 * (process_time() - cpu), 2),
            setup_s=round(ready - start, 3),
            peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
        )
    )


if __name__ == "__main__":
    main()
