import { useState } from "react";
import { Modal, post, useApp } from "./ui";
import { PdfReader } from "./lifecycle";

export function Answers({ documentId = null }) {
  const { run, busy } = useApp();
  const [input, edit] = useState(""),
    [result, show] = useState(null),
    [source, open] = useState(null);
  const timezone =
    Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Ho_Chi_Minh";
  function ask(question, preview) {
    const payload = { question, document_id: documentId, timezone };
    if (preview) {
      const { expires, nonce, token } = preview;
      payload.approval = { expires, nonce, token, consent: true };
    }
    edit(question);
    if (!preview) show(null);
    run(async () => show(await post("/answers", payload)), "", false);
  }
  function inspect({ document_id, text_revision, start, end }) {
    run(
      async () =>
        open(
          await post("/answers/source", {
            document_id,
            text_revision,
            start,
            end,
          }),
        ),
      "",
      false,
    );
  }
  return (
    <section className="stack" aria-label="Hỏi đáp có nguồn">
      <h2>
        {documentId ? "Hỏi về tài liệu này" : "Hỏi đáp trong kho của tôi"}
      </h2>
      <form
        className="semantic-query"
        onSubmit={(e) => {
          e.preventDefault();
          ask(input.trim());
        }}
      >
        <input
          aria-label="Câu hỏi"
          placeholder="Tiền cọc là bao nhiêu?"
          value={input}
          disabled={busy}
          maxLength={255}
          onChange={(e) => {
            edit(e.target.value);
            show(null);
          }}
        />
        <button className="primary" disabled={busy || input.trim().length < 2}>
          Tìm câu trả lời
        </button>
      </form>
      <div className="actions">
        {["Tiền cọc là bao nhiêu?", "Hợp đồng nào hết hạn tháng tới?"].map(
          (q) => (
            <button key={q} disabled={busy} onClick={() => ask(q)}>
              {q}
            </button>
          ),
        )}
      </div>
      <small>
        Tra cứu cục bộ. Chỉ gửi dữ liệu ra ngoài khi bạn xác nhận riêng.
      </small>
      {result && (
        <div className="discovery" aria-live="polite">
          {(result.start || result.missing_evidence) && (
            <strong>{result.answer}</strong>
          )}
          {result.start && (
            <p>
              {result.unknown} hợp đồng chưa rõ ngày hết hạn · {result.timezone}
              . Chỉ tính ngày đã xác nhận trên phiên bản hiện tại.
            </p>
          )}
          {result.citations.map((ref, i) => (
            <div className="stack" key={i}>
              <strong>
                {ref.expiry && ref.expiry + " · "}“{ref.quote}”
              </strong>
              <button disabled={busy} onClick={() => inspect(ref)}>
                Mở nguồn [{i + 1}] · {ref.filename} ·{" "}
                {ref.page
                  ? "Trang " + ref.page
                  : "Ký tự " + (ref.start + 1) + "–" + ref.end}
              </button>
            </div>
          ))}
          {result.preview && (
            <details>
              <summary>Nhờ AI chọn lại dẫn chứng</summary>
              <p>
                Gửi câu hỏi “{input}” và {result.citations.length} đoạn trích
                trên tới {result.preview.provider} · {result.preview.model}. Dự
                trù {(result.preview.micro_usd / 1000000).toFixed(6)} USD, hiệu
                lực 5 phút.
              </p>
              <button
                disabled={busy}
                onClick={() => ask(input, result.preview)}
              >
                Đồng ý gửi câu hỏi và trích đoạn
              </button>
            </details>
          )}
        </div>
      )}
      {source &&
        (source.page ? (
          <PdfReader
            url={"/documents/" + source.document_id + "/original"}
            initialPage={source.page}
            close={() => open(null)}
          />
        ) : (
          <Modal title={source.filename} close={() => open(null)}>
            <article>
              {source.before}
              <mark>{source.quote}</mark>
              {source.after}
            </article>
            <a href={"#doc/" + source.document_id} onClick={() => open(null)}>
              Mở tài liệu
            </a>
          </Modal>
        ))}
    </section>
  );
}
