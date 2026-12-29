import { useState } from "react";
import { api, post, useApp } from "./ui";

import { PlanDetail, states, createPlan, submitPlan } from "./PlanDetail";
export function Plans({
  payload,
  onFinish,
  children,
  organize = false,
  conversation = false,
}) {
  const { busy, run } = useApp();
  const [filenames, nameFiles] = useState({});
  const [plan, set] = useState(null),
    [ids, choose] = useState([]),
    [history, list] = useState(null);
  function create() {
    run(
      async () => {
        const p = conversation
          ? await post("/plans/conversation", payload)
          : organize
            ? await post("/plans/organize", payload)
            : await createPlan(payload);
        nameFiles(
          Object.fromEntries(p.preview.items.map((x) => [x.id, x.filename])),
        );
        set(p);
        choose([]);
        list(null);
      },
      "",
      false,
    );
  }
  function action(kind, id) {
    run(
      async () => {
        const next = await submitPlan(plan, kind, ids, id);
        set({ ...next, preview: kind === "confirm" ? plan.preview : null });
        list(null);
        if (kind === "undo" || kind === "execute" || kind === "retry")
          onFinish();
      },
      "",
      false,
    );
  }
  const openHistory = () =>
    run(
      async () => {
        list(await api("/plans"));
        nameFiles({});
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
            {conversation
              ? "Xem trước đề xuất"
              : organize
                ? "Xem trước chuyển thư mục"
                : "Tạo bản nháp"}
          </button>
        )}
        <button disabled={busy} onClick={openHistory}>
          Lịch sử kế hoạch
        </button>
        {(history || plan) && (
          <button
            disabled={busy}
            onClick={() => {
              nameFiles({});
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
              {states[p.state]} · {p.id.slice(0, 8)}
              {p.state !== "undone" &&
                " · " +
                  p.success +
                  "/" +
                  Object.keys(p.results).length +
                  " thành công"}
            </button>
          ))}
        </>
      )}
      {plan && (
        <PlanDetail
          plan={plan}
          filenames={filenames}
          ids={ids}
          busy={busy}
          choose={choose}
          action={action}
        />
      )}
      {!plan && !history && children}
    </div>
  );
}
