import { useState, useRef, useEffect } from "react";
import { api, post, useApp } from "./ui";

export function Batch({ files }) {
  const [rows, set] = useState(() =>
    files.map((file) => ({ file, state: "Chờ gửi" })),
  );
  const [running, busy] = useState(false);
  const [started, start] = useState(false);
  const live = useRef(true),
    cancelled = useRef(new Set());
  useEffect(() => {
    live.current = true;
    return () => {
      live.current = false;
    };
  }, []);
  function patch(i, fields) {
    set((old) =>
      old.map((r, index) => (index === i ? { ...r, ...fields } : r)),
    );
  }
  async function upload(i, row) {
    let id = row.id;
    try {
      if (id) await post("/documents/" + id + "/reextract");
      else {
        const form = new FormData();
        form.append("file", row.file);
        const doc = await post("/documents", form);
        id = doc.id;
      }
      patch(i, { id, state: "Đang xử lý" });
      while (live.current) {
        const url = "/documents/" + id;
        if (cancelled.current.has(i)) {
          cancelled.current.delete(i);
          try {
            await post(url + "/cancel");
          } catch {
            /* May have completed before cancellation. */
          }
        }
        const d = await api(url);
        if (d.status === "extracted") {
          patch(i, { state: "Hoàn tất" });
          return;
        }
        if (d.status === "failed") {
          patch(i, {
            state: d.error_message === "Đã hủy" ? "Đã hủy" : "Lỗi",
            error: d.error_message,
          });
          return;
        }
        await new Promise((resolve) => setTimeout(resolve, 800));
      }
    } catch (e) {
      patch(i, {
        id: id || e.documentId,
        state: e.documentId ? "Trùng" : "Lỗi",
        error: e.message,
      });
    }
  }
  async function begin() {
    start(true);
    busy(true);
    let next = 0;
    async function lane() {
      while (next < rows.length && live.current) {
        const i = next++;
        if (cancelled.current.has(i)) continue;
        patch(i, { state: "Đang gửi" });
        await upload(i, rows[i]);
      }
    }
    await Promise.all([lane(), lane(), lane()]);
    busy(false);
  }
  function cancel(i, row) {
    cancelled.current.add(i);
    patch(i, { state: row.state === "Chờ gửi" ? "Đã hủy" : "Đang hủy" });
  }
  return (
    <div className="stack batch">
      <p>
        {rows.length} tệp · Tối đa 3 tệp cùng lúc. Đóng cửa sổ sẽ bỏ các tệp
        chưa gửi. Tệp đã nhận vẫn được xử lý.
      </p>
      {rows.map((r, i) => (
        <div className="line" key={i}>
          <div className="grow">
            <strong>{r.file.name}</strong>
            <p role="status">{r.state}</p>
            {r.error && r.error !== r.state && <small>{r.error}</small>}
          </div>
          {["Chờ gửi", "Đang gửi", "Đang xử lý"].includes(r.state) && (
            <button
              aria-label={"Hủy " + r.file.name}
              onClick={() => cancel(i, r)}
            >
              Hủy
            </button>
          )}
          {["Đã hủy", "Lỗi"].includes(r.state) && (
            <button
              disabled={
                running ||
                rows.filter((row) =>
                  ["Đang gửi", "Đang xử lý", "Đang hủy"].includes(row.state),
                ).length >= 3
              }
              onClick={() => {
                cancelled.current.delete(i);
                if (!started) {
                  patch(i, { state: "Chờ gửi", error: null });
                  return;
                }
                patch(i, { state: "Đang gửi", error: null });
                upload(i, r);
              }}
            >
              Thử lại
            </button>
          )}
          {r.id && r.state === "Hoàn tất" && (
            <a className="link" href={"#doc/" + r.id}>
              Mở
            </a>
          )}
        </div>
      ))}
      {!started && (
        <button className="primary" onClick={begin}>
          Tải lên
        </button>
      )}
    </div>
  );
}

export function Correction({ root, content }) {
  const { run, busy } = useApp();
  const [edit, set] = useState(false),
    [text, change] = useState(content.text);
  const meta = content.metadata;
  return (
    <div className="stack ocr-edit">
      <p>
        Trang OCR tiếng Việt · {meta.ocr_pages.join(", ")}{" "}
        {meta.corrected && " · Đã sửa"}
      </p>
      {meta.unreadable_pages?.length > 0 && (
        <p>Không nhận dạng được trang {meta.unreadable_pages.join(", ")}</p>
      )}
      {edit ? (
        <>
          <textarea
            aria-label="Sửa văn bản OCR"
            rows={10}
            value={text}
            onChange={(e) => change(e.target.value)}
          />
          <div className="actions">
            <button
              disabled={busy}
              onClick={() => {
                change(content.text);
                set(false);
              }}
            >
              Bỏ qua
            </button>
            <button
              className="primary"
              disabled={busy || !text.trim() || text === content.text}
              onClick={() =>
                run(
                  () =>
                    api(root + "/content", "PATCH", {
                      text,
                      expected_revision: meta.text_revision,
                    }),
                  "Đã sửa văn bản, giữ nguyên tệp gốc",
                )
              }
            >
              Lưu bản sửa
            </button>
          </div>
        </>
      ) : (
        <button onClick={() => set(true)}>Sửa văn bản OCR</button>
      )}
    </div>
  );
}
