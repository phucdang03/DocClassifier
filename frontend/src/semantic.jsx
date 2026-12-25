import { useState } from "react";
import { post, useApp, useData } from "./ui";

export function SemanticSearch() {
  const [query, setQuery] = useState(""),
    [mode, setMode] = useState("e5"),
    [items, setItems] = useState(null),
    [revision, refresh] = useState(0);
  const { run, busy } = useApp();
  const [data, loading] = useData("/semantic?v=" + revision);
  if (!data) return loading;
  const { enabled, ready, total } = data[0];
  return (
    <section className="card stack" aria-label="Tìm theo nghĩa">
      <div className="row">
        <h2>Tìm theo nghĩa</h2>
        {enabled && (
          <small>
            E5 cục bộ · {ready}/{total} tài liệu đã lập chỉ mục
          </small>
        )}
      </div>
      {!enabled ? (
        <p>
          Chưa bật mô hình E5 cục bộ. Bạn vẫn có thể tìm theo tên và nội dung
          bên dưới.
        </p>
      ) : (
        <>
          {ready < total && (
            <div className="row">
              <span>
                Đang lập chỉ mục. Chỉ tài liệu đã xử lý xong mới có trong kết
                quả.
              </span>
              <button
                onClick={() => {
                  setItems(null);
                  refresh(revision + 1);
                }}
              >
                Cập nhật tiến độ
              </button>
            </div>
          )}
          <form
            className="semantic-query"
            onSubmit={(e) => {
              e.preventDefault();
              if (!query.trim() || !ready) return;
              setItems(null);
              run(
                async () =>
                  setItems(
                    await post("/semantic", { query: query.trim(), mode }),
                  ),
                "",
                false,
              );
            }}
          >
            <input
              aria-label="Câu tìm kiếm"
              placeholder="Ví dụ: giấy tờ thuê chỗ ở"
              maxLength={255}
              value={query}
              disabled={busy}
              onChange={(e) => {
                setQuery(e.target.value);
                setItems(null);
              }}
            />
            <select
              aria-label="Phương pháp tìm"
              value={mode}
              disabled={busy}
              onChange={(e) => {
                setMode(e.target.value);
                setItems(null);
              }}
            >
              <option value="e5">Theo nghĩa</option>
              <option value="hybrid">Kết hợp từ khóa</option>
            </select>
            <button
              className="primary"
              disabled={busy || !ready || !query.trim()}
            >
              Tìm đoạn liên quan
            </button>
          </form>
          <small>
            Tìm trên toàn bộ kho cá nhân, độc lập với bộ lọc bên dưới. Hiển thị
            tối đa 10 tài liệu.
          </small>
          {items && (
            <div aria-live="polite" className="stack">
              {!items.length && (
                <p>Chưa có đoạn đủ liên quan. Hãy thử từ khóa khác.</p>
              )}
              {items.map((item) => (
                <div className="discovery" key={item.document_id}>
                  <a href={"#doc/" + item.document_id}>{item.filename}</a>
                  <p>{item.excerpt}</p>
                  <small>
                    {item.page && "Trang " + item.page + " · "}Đoạn{" "}
                    {item.position + 1} · Ký tự {item.start + 1}–{item.end}
                  </small>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
