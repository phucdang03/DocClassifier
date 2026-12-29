import { useApp } from "./ui";

const topics = {
  money: "Số tiền",
  time: "Thời gian",
  duties: "Nghĩa vụ",
  other: "Nội dung khác",
};

export function Synthesis({ turn, approve, inspect }) {
  const { busy } = useApp();
  const { preview, digest } = turn;
  if (digest)
    return (
      <section className="discovery" aria-label="Tổng hợp từ nguồn">
        <h3>Tổng hợp từ nguồn</h3>
        <p>
          AI chọn và nhóm các trích đoạn. Hãy đối chiếu cách xếp nhóm với văn
          bản gốc.
        </p>
        {!digest.length && <p>Chưa đủ bằng chứng để tổng hợp.</p>}
        {digest.map(({ topic, citations }, i) => (
          <article key={i}>
            <strong>{topics[topic]}</strong>
            {citations.map((ref) => (
              <div key={ref.document_id + "-" + ref.start}>
                <p>“{ref.quote}”</p>
                <button disabled={busy} onClick={() => inspect(ref)}>
                  Đối chiếu · {ref.filename} ·{" "}
                  {ref.page ? "Trang " + ref.page : "Ký tự " + (ref.start + 1)}
                </button>
              </div>
            ))}
          </article>
        ))}
      </section>
    );
  if (!preview) return null;
  return (
    <details className="discovery">
      <summary>Xem trước khi nhờ AI tổng hợp</summary>
      <p>
        {preview.provider} · {preview.model} · Chi phí dự trù{" "}
        {(preview.micro_usd / 1000000).toFixed(6)} USD · Tối đa{" "}
        {preview.output_limit} token đầu ra.
      </p>
      <p>
        Chỉ gửi câu hỏi và các trích đoạn được đánh số dưới đây. Nội dung có thể
        chứa thông tin riêng tư. Chỉ xác nhận nếu bạn có quyền gửi.
      </p>
      <strong>“{turn.message}”</strong>
      {preview.passages.map((p) => (
        <p key={p.index}>
          [{p.index}] Tệp {p.file} · “{p.quote}”
        </p>
      ))}
      <p>
        Hết hạn lúc{" "}
        {new Date(preview.expires * 1000).toLocaleTimeString("vi-VN")}. Mỗi lần
        xác nhận chỉ dùng một lần.
      </p>
      <button disabled={busy} onClick={approve}>
        Đồng ý gửi và tổng hợp
      </button>
    </details>
  );
}
