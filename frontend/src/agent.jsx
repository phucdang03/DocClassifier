import { Conversation } from "./conversation";
import { Plans } from "./plans";
import { useState } from "react";
import { post, useApp } from "./ui";

const status = {
  read: "Đã đọc",
  skip: "Bỏ qua · Đã đúng đích",
  clarify: "Cần xác nhận · Tệp không khớp cụm tìm kiếm",
  change: "Đề xuất thay đổi",
};
const names = {
  search_documents: "Tìm tài liệu",
  get_document_content: "Đọc tệp",
  list_labels: "Xem bộ nhãn",
};

export function Agent({ sid, onFinish }) {
  const [chat, toggleChat] = useState(false);
  const { busy, run } = useApp();
  const [query, search] = useState("Tìm hợp đồng thuê nhà"),
    [label, tag] = useState(""),
    [folder, move] = useState(""),
    [data, show] = useState(null),
    [ids, select] = useState([]);
  const [round, reset] = useState(0);
  const result = data?.result;
  const [snapshot, record] = useState(null);
  function submit(e) {
    e.preventDefault();
    reset((n) => n + 1);
    const payload = {
      query: query.trim(),
      label_set_id: Number(sid),
      label: label.trim() || null,
      folder: folder.trim() || null,
      document_ids: ids,
    };
    show(null);
    run(
      async () => {
        const next = await post("/agent/preview", payload);
        record([label, folder, payload]);
        show(next);
        select([]);
      },
      "",
      false,
    );
  }
  if (chat)
    return (
      <Conversation
        sid={sid}
        onFinish={onFinish}
        close={() => toggleChat(false)}
      />
    );
  return (
    <section className="card stack" aria-label="Trợ lý lập kế hoạch">
      <div className="row">
        <h2>Trợ lý lập kế hoạch</h2>
        <button disabled={busy} onClick={() => toggleChat(true)}>
          Hội thoại tài liệu
        </button>
      </div>
      <p>
        Tìm theo cụm từ trong tên và nội dung. Điền nhãn hoặc thư mục để xem
        trước. Chọn tệp trong bản nháp, xác nhận rồi bấm thực hiện để áp dụng.
      </p>
      <details>
        <summary>Câu lệnh mẫu</summary>
        <p>
          Để trống hai ô đích khi dùng câu lệnh. Ví dụ “Chuyển hợp đồng thuê nhà
          vào thư mục Nhà ở” hoặc “Gán nhãn Nhà ở cho hợp đồng thuê nhà”.
        </p>
      </details>
      <form className="stack" onSubmit={submit}>
        <label>
          Cụm từ hoặc câu lệnh
          <input
            required
            maxLength={100}
            value={query}
            disabled={busy}
            onChange={(e) => {
              search(e.target.value);
              show(null);
              select([]);
            }}
          />
        </label>
        <div className="row">
          <label>
            Nhãn dự kiến
            <input
              maxLength={100}
              placeholder="Ví dụ Nhà ở"
              value={label}
              disabled={busy}
              onChange={(e) => tag(e.target.value)}
            />
          </label>
          <label>
            Thư mục dự kiến
            <input
              maxLength={100}
              placeholder="Giữ nguyên nếu để trống"
              value={folder}
              disabled={busy}
              onChange={(e) => move(e.target.value)}
            />
          </label>
        </div>
        <div className="actions">
          <button className="primary" disabled={busy || !query.trim()}>
            {ids.length
              ? "Xem trước " + ids.length + " tệp"
              : "Tìm và xem trước"}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              run(
                async () => {
                  const r = await post("/agent/tools", {
                    calls: [
                      {
                        name: "list_labels",
                        arguments: { label_set_id: Number(sid) },
                      },
                    ],
                  });
                  reset((n) => n + 1);
                  show(r);
                  select([]);
                },
                "",
                false,
              )
            }
          >
            Liệt kê nhãn
          </button>
        </div>
      </form>
      <Plans
        onFinish={() => {
          show(null);
          select([]);
          onFinish();
        }}
        payload={
          result?.items?.some((x) => x.state === "change") &&
          snapshot?.[0] === label &&
          snapshot?.[1] === folder
            ? {
                ...snapshot[2],
                document_ids: result.items
                  .filter(
                    (x) =>
                      x.state === "change" &&
                      (!ids.length || ids.includes(x.id)),
                  )
                  .map((x) => x.id),
              }
            : null
        }
        key={JSON.stringify([query, label, folder, round])}
      >
        {data?.stop && <p role="alert">{data.reason}</p>}
        {Array.isArray(result) && (
          <p>
            {result[0].name} ·{" "}
            {result[0].labels
              .filter((x) => x.active)
              .map((x) => x.name)
              .join(", ") || "Chưa có nhãn đang bật"}
          </p>
        )}
        {result?.items && (
          <>
            {snapshot && (snapshot[0] !== label || snapshot[1] !== folder) && (
              <p role="status">
                Đích đã thay đổi. Hãy xem trước lại để cập nhật kết quả bên
                dưới.
              </p>
            )}
            <h3>Bản xem trước · {result.group}</h3>
            {result.create_label && (
              <p>
                Đề xuất tạo nhãn <strong>{result.create_label}</strong>
              </p>
            )}
            {!result.items.length && (
              <p>Không tìm thấy tệp. Hãy thử cụm từ ngắn hơn.</p>
            )}
            {result.more && (
              <p>Chỉ hiển thị 10 tệp mới nhất. Hãy thu hẹp cụm từ.</p>
            )}
            {result.items.length > 0 && (
              <p>
                Chọn tệp để thu hẹp lần xem trước tiếp theo. Bỏ trống để tìm lại
                toàn bộ.
              </p>
            )}
            {result.items.map((x) => (
              <article key={x.id} className="card stack">
                <div className="actions">
                  <label>
                    <input
                      type="checkbox"
                      checked={ids.includes(x.id)}
                      disabled={busy || x.state !== "change"}
                      onChange={(e) =>
                        select(
                          e.target.checked
                            ? [...ids, x.id]
                            : ids.filter((i) => i !== x.id),
                        )
                      }
                    />{" "}
                    Chọn #{x.id}
                  </label>
                  <a className="link" href={"#doc/" + x.id}>
                    {x.filename}
                  </a>
                </div>
                <p>{x.excerpt}</p>
                <strong>{status[x.state]}</strong>
                {x.state === "clarify" && (
                  <p>
                    Bạn muốn giữ tệp này trong danh sách? Hãy kiểm tra nội dung
                    và tìm lại bằng cụm từ rõ hơn.
                  </p>
                )}
                {["before", "after"].map((k) => (
                  <div key={k}>
                    <b>{k === "before" ? "Hiện tại" : "Dự kiến"}</b> · Nhãn{" "}
                    {x[k].labels.join(", ") || "chưa gán"} · Thư mục{" "}
                    {x[k].folder || "gốc"}
                  </div>
                ))}
              </article>
            ))}
          </>
        )}
        {data && (
          <small>
            {data.trace.length} bước ·{" "}
            {data.trace.map((n) => names[n]).join(" → ")}
          </small>
        )}
      </Plans>
    </section>
  );
}
