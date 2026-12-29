import { Confidence, Abstention } from "./confidence";
import { Synthesis } from "./synthesis";
import { useState } from "react";
import { Modal, post, useApp } from "./ui";
import { Plans } from "./plans";

const heading = {
  search: "Kết quả tìm kiếm",
  summary: "Tóm tắt bằng trích đoạn",
  compare: "So sánh câu chữ",
  answer: "Dẫn chứng cho câu hỏi",
  classify: "Nhãn gợi ý",
  rules: "Quy tắc theo nhãn đã lưu",
  label: "Đề xuất gắn nhãn",
};
const sources = {
  semantic: "ngữ nghĩa",
  keyword: "từ khóa",
  phrase: "cụm từ theo chủ đề",
  model: "mô hình",
  history: "lịch sử",
};
const refs = (items) => items.map(({ id, revision }) => ({ id, revision }));

function Reply({ turn, inspect }) {
  const { message, items, intent, more } = turn;
  return (
    <article className="discovery">
      <strong>{message}</strong>
      <h3>{heading[intent]}</h3>
      {more && (
        <p>
          Chỉ hiển thị bốn kết quả đầu. Hãy tìm cụ thể hơn để thu hẹp phạm vi.
        </p>
      )}
      {!items.length && <p>Chưa tìm thấy tài liệu hoặc dẫn chứng phù hợp.</p>}
      {intent === "compare" && (
        <p>
          Đối chiếu câu sau khi chuẩn hóa khoảng trắng và chữ hoa thường. Mỗi
          tệp hiển thị tối đa một câu chung và hai câu khác.
        </p>
      )}
      {items.map((item) => (
        <div key={item.id}>
          <a className="link" href={"#doc/" + item.id}>
            #{item.id} · {item.filename}
          </a>
          {item.truncated && <p>Chỉ xét 24.000 ký tự đầu.</p>}
          {["summary", "compare", "answer"].includes(intent) &&
            !item.citations.length && <p>Chưa đủ dẫn chứng trong tệp này.</p>}
          {item.citations.map((ref) => (
            <div key={ref.start}>
              <p>
                {intent === "compare" &&
                  (ref.shared
                    ? "Chung cho cả nhóm · "
                    : "Khác ít nhất một tệp · ")}
                “{ref.quote}”
              </p>
              <button onClick={() => inspect(ref)}>
                Xem nguồn ·{" "}
                {ref.page
                  ? "Trang " + ref.page
                  : "Ký tự " + (ref.start + 1) + "–" + ref.end}
              </button>
            </div>
          ))}
          {intent === "classify" && !item.labels.length && (
            <Abstention reason={item.abstention} />
          )}
          {item.labels.map((l) => (
            <p key={l.label_id}>
              {l.name} <Confidence level={l.confidence} /> ·{" "}
              {l.evidence
                .map((e) => (e.partial ? "trùng một phần" : sources[e.source]))
                .join(", ")}
            </p>
          ))}
        </div>
      ))}
      {intent === "rules" && !turn.actions.length && (
        <p>Chưa có tệp cần chuyển theo nhãn đã lưu.</p>
      )}
      {intent === "label" && !turn.actions.length && (
        <p>Các tệp đã có nhãn này.</p>
      )}
    </article>
  );
}

export function Conversation({ sid, onFinish, close }) {
  const { busy, run } = useApp();
  const [input, edit] = useState(""),
    [turns, setTurns] = useState([]),
    [selected, choose] = useState([]),
    [proposal, pick] = useState(null),
    [source, open] = useState(null);
  const last = turns.at(-1);
  const items = last?.items || [];
  const selectedItems = items.filter((i) => selected.includes(i.id));
  function clear() {
    edit("");
    setTurns([]);
    choose([]);
    pick(null);
    open(null);
  }
  function ask(message) {
    run(
      async () => {
        const request = {
          message,
          label_set_id: sid,
          sources: refs(selectedItems),
        };
        const next = await post("/agent/conversation", request);
        const fresh = next.intent === "search" || !items.length;
        setTurns([
          ...(fresh ? [] : turns.slice(-5)),
          { ...next, message, request },
        ]);
        choose(next.items.map((i) => i.id));
        pick(null);
        edit("");
      },
      "",
      false,
    );
  }
  function approve() {
    const { nonce, expires, token } = last.preview;
    run(
      async () => {
        const next = await post("/agent/conversation", {
          ...last.request,
          approval: { nonce, expires, token, consent: true },
        });
        setTurns([...turns.slice(0, -1), { ...last, ...next, preview: null }]);
      },
      "",
      false,
    );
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
    <section className="card stack organizer" aria-label="Hội thoại tài liệu">
      <div className="row">
        <h2>Hội thoại tài liệu</h2>
        <div className="actions">
          <button disabled={busy} onClick={clear}>
            Xóa hội thoại
          </button>
          <button disabled={busy} onClick={close}>
            Về lập kế hoạch
          </button>
        </div>
      </div>
      <p>
        Mặc định xử lý cục bộ. Chỉ gửi trích đoạn ra ngoài khi bạn xác nhận
        riêng. Giữ tối đa sáu lượt trong bảng này. Tìm mới sẽ thay nhóm tài
        liệu. Đóng bảng hoặc tải lại trang sẽ xóa hội thoại, giữ nguyên kế hoạch
        đã tạo.
      </p>
      {!last && (
        <p>
          Nhập “Tìm hợp đồng thuê nhà” hoặc hỏi “Tiền cọc là bao nhiêu?”. Sau đó
          chọn các tệp để hỏi tiếp, nhập “So sánh tiền cọc” hoặc “Gán nhãn Giáo
          dục”.
        </p>
      )}
      {turns.length > 1 && (
        <details>
          <summary>Các lượt trước ({turns.length - 1})</summary>
          {turns.slice(0, -1).map((t, i) => (
            <Reply key={i} turn={t} inspect={inspect} />
          ))}
        </details>
      )}
      <div aria-live="polite">
        {last && <Reply turn={last} inspect={inspect} />}
      </div>
      {last && !input.trim() && selected.length === items.length && (
        <Synthesis
          key={last.preview?.nonce || "result"}
          turn={last}
          approve={approve}
          inspect={inspect}
        />
      )}
      {items.length > 0 && (
        <fieldset disabled={busy || !!proposal}>
          <legend>
            Phạm vi lượt tiếp theo · {selected.length}/{items.length} tệp
          </legend>
          {items.map((i) => (
            <label key={i.id} className="check">
              <input
                type="checkbox"
                checked={selected.includes(i.id)}
                disabled={selected.length === 1 && selected.includes(i.id)}
                onChange={(e) =>
                  choose(
                    e.target.checked
                      ? [...selected, i.id]
                      : selected.filter((id) => id !== i.id),
                  )
                }
              />
              #{i.id} · {i.filename}
            </label>
          ))}
        </fieldset>
      )}
      {last?.actions.length > 0 && !proposal && (
        <div className="stack">
          <p>
            Chọn đề xuất để kiểm tra. Quy tắc chỉ áp dụng một lần cho các tệp
            được xác nhận.
          </p>
          {last.actions.map(({ kind, label_id, name, ids }) => {
            const files = selectedItems.filter((i) => ids.includes(i.id));
            return (
              <button
                key={label_id}
                disabled={busy || !files.length}
                onClick={() =>
                  pick({
                    kind,
                    label_id,
                    name,
                    label_set_id: sid,
                    sources: refs(files),
                  })
                }
              >
                {kind === "folder"
                  ? "Nhãn " + name + " → thư mục " + name
                  : "Gán nhãn " + name}{" "}
                · {files.length} tệp
              </button>
            );
          })}
        </div>
      )}
      {proposal ? (
        <>
          <div className="row">
            <strong>
              {proposal.kind === "folder" ? "Chuyển vào thư mục " : "Gán nhãn "}
              {proposal.name}
            </strong>
            <button disabled={busy} onClick={() => pick(null)}>
              Quay lại hội thoại
            </button>
          </div>
          <Plans conversation payload={proposal} onFinish={onFinish} />
        </>
      ) : (
        <>
          {!!items.length && (
            <div className="actions">
              {["Tóm tắt", "So sánh", "Phân loại", "Gợi ý quy tắc"].map((m) => (
                <button
                  key={m}
                  disabled={busy || (m === "So sánh" && selected.length < 2)}
                  onClick={() => ask(m)}
                >
                  {m}
                </button>
              ))}
            </div>
          )}
          <form
            className="semantic-query"
            onSubmit={(e) => {
              e.preventDefault();
              ask(input.trim());
            }}
          >
            <input
              aria-label="Tin nhắn trợ lý"
              maxLength={255}
              disabled={busy}
              value={input}
              placeholder={
                items.length
                  ? "Hỏi tiếp về các tệp đã chọn"
                  : "Tìm tài liệu hoặc đặt câu hỏi"
              }
              onChange={(e) => edit(e.target.value)}
            />
            <button
              className="primary"
              disabled={busy || input.trim().length < 2}
            >
              Gửi
            </button>
          </form>
        </>
      )}
      {source && (
        <Modal title={source.filename} close={() => open(null)}>
          <article>
            {source.before}
            <mark>{source.quote}</mark>
            {source.after}
          </article>
          <a href={"#doc/" + source.document_id}>Mở tài liệu</a>
        </Modal>
      )}
    </section>
  );
}
