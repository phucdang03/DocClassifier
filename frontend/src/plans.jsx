import { useState } from "react";
import { api, post, useApp } from "./ui";

const states = {
  draft: "Bản nháp",
  confirmed: "Đã xác nhận",
  running: "Đang thực hiện",
  partial: "Hoàn tất một phần",
  done: "Hoàn tất",
  cancelled: "Đã hủy",
  expired: "Đã hết hạn",
};
const outcomes = {
  pending: "Chờ xử lý",
  done: "Thành công",
  failed: "Lỗi ghi dữ liệu · Có thể thử lại",
  changed: "Đã thay đổi · Cần lập kế hoạch mới",
  unavailable: "Bỏ qua · Tệp bị ẩn hoặc mất quyền",
};

export function Plans({ payload, onFinish, children }) {
  const { busy, run } = useApp();
  const [plan, set] = useState(null),
    [ids, choose] = useState([]),
    [history, list] = useState(null);
  const draft = plan?.state === "draft";
  const active = ["draft", "confirmed", "running", "partial"].includes(
    plan?.state,
  );
  const retry =
    active &&
    plan?.key &&
    Object.values(plan.results).some((v) => ["pending", "failed"].includes(v));
  function create() {
    run(
      async () => {
        const p = await post("/plans", payload);
        set(p);
        choose([]);
        list(null);
      },
      "",
      false,
    );
  }
  function action(kind) {
    const { version, key } = plan;
    const args =
      kind === "confirm"
        ? { version, document_ids: ids }
        : kind === "execute"
          ? { version, key }
          : {};
    run(
      async () => {
        const next = await post("/plans/" + plan.id + "/" + kind, args);
        set({ ...next, preview: kind === "confirm" ? plan.preview : null });
        list(null);
        if (kind === "execute") onFinish();
      },
      "",
      false,
    );
  }
  const openHistory = () =>
    run(
      async () => {
        list(await api("/plans"));
        set(null);
        choose([]);
      },
      "",
      false,
    );
  return (
    <div className="stack">
      <div className="actions">
        {!plan && payload && (
          <button disabled={busy} onClick={create}>
            Tạo bản nháp
          </button>
        )}
        <button disabled={busy} onClick={openHistory}>
          Lịch sử kế hoạch
        </button>
        {(history || plan) && (
          <button
            disabled={busy}
            onClick={() => {
              set(null);
              list(null);
              choose([]);
            }}
          >
            Đóng kế hoạch
          </button>
        )}
      </div>
      {history && (
        <>
          <p>
            30 kế hoạch gần nhất. Bản nháp đã đóng cần tạo lại để xem và xác
            nhận.
          </p>
          {history.length === 0 && <p>Chưa có kế hoạch.</p>}
          {history.map((p) => (
            <button
              key={p.id}
              disabled={busy}
              onClick={() => {
                set(p);
                list(null);
              }}
            >
              {states[p.state]} · {p.id.slice(0, 8)} · {p.success}/
              {Object.keys(p.results).length} thành công
            </button>
          ))}
        </>
      )}
      {plan && (
        <section className="card stack" aria-label="Chi tiết kế hoạch">
          <h3>
            {states[plan.state]} · {plan.id.slice(0, 8)}
          </h3>
          <small>
            Hạn thực hiện{" "}
            {new Date(plan.expires * 1000).toLocaleString("vi-VN")}
          </small>
          {plan.preview && (
            <>
              <p>
                Bộ nhãn {plan.preview.group}.{" "}
                {draft
                  ? "Kiểm tra lại dữ liệu vừa tải và chọn từng tệp muốn áp dụng."
                  : "Chỉ áp dụng cho danh sách đã xác nhận bên dưới."}
              </p>
              {plan.preview.create_label &&
                plan.preview.items.some(
                  (x) =>
                    x.actions.includes("assign_labels") && x.id in plan.results,
                ) && (
                  <p>Nhãn mới khi gán lần đầu · {plan.preview.create_label}</p>
                )}
              {plan.preview.items
                .filter((x) => x.id in plan.results)
                .map((x) => (
                  <article key={x.id} className="stack">
                    <label>
                      {draft && (
                        <input
                          type="checkbox"
                          checked={ids.includes(x.id)}
                          disabled={busy}
                          onChange={(e) =>
                            choose(
                              e.target.checked
                                ? [...ids, x.id]
                                : ids.filter((i) => i !== x.id),
                            )
                          }
                        />
                      )}{" "}
                      #{x.id} · {x.filename}
                    </label>
                    <div>
                      Nhãn · {x.before.labels.join(", ") || "Chưa gán"} →{" "}
                      {x.after.labels.join(", ") || "Chưa gán"}
                    </div>
                    <div>
                      Thư mục · {x.before.folder || "Gốc"} →{" "}
                      {x.after.folder || "Gốc"}
                    </div>
                  </article>
                ))}
            </>
          )}
          {!plan.preview && (
            <>
              <strong>
                Thành công {plan.success}/{Object.keys(plan.results).length}
              </strong>
              {Object.entries(plan.results).map(([id, v]) => (
                <div key={id}>
                  Tệp #{id} ·{" "}
                  {plan.state === "cancelled"
                    ? "Đã hủy"
                    : plan.state === "expired" && v === "pending"
                      ? "Đã hết hạn"
                      : outcomes[v]}
                </div>
              ))}
            </>
          )}
          <div className="actions">
            {draft && plan.preview && (
              <button
                disabled={busy || !ids.length}
                onClick={() => action("confirm")}
              >
                Xác nhận {ids.length} tệp
              </button>
            )}
            {retry && (
              <button
                className="primary"
                disabled={busy}
                onClick={() => action("execute")}
              >
                {plan.state === "confirmed"
                  ? "Thực hiện kế hoạch"
                  : "Tiếp tục tệp chưa xong"}
              </button>
            )}
            {(draft || plan.state === "confirmed") && (
              <button disabled={busy} onClick={() => action("cancel")}>
                Hủy kế hoạch
              </button>
            )}
          </div>
        </section>
      )}
      {!plan && !history && children}
    </div>
  );
}
