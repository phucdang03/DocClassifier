import { useEffect, useRef } from "react";
import { CheckCircle2, AlertCircle, Clock3, RotateCcw } from "lucide-react";
import { post } from "./ui";
import type { Outcome, Plan, Confirm, Execute, PlanRequest } from "./contracts";

export const states: Record<Plan["state"], string> = {
  undone: "Đã hoàn tác",
  draft: "Bản nháp",
  confirmed: "Đã xác nhận",
  running: "Đang thực hiện",
  partial: "Hoàn tất một phần",
  done: "Hoàn tất",
  cancelled: "Đã hủy",
  expired: "Đã hết hạn",
};
const outcomes: Record<Outcome, string> = {
  undone: "Đã trả về thư mục trước",
  pending: "Chờ xử lý",
  done: "Thành công",
  failed: "Lỗi ghi dữ liệu · Có thể thử lại",
  changed: "Đã thay đổi · Cần lập kế hoạch mới",
  unavailable: "Bỏ qua · Tệp bị ẩn hoặc mất quyền",
};
type Action = "undo" | "confirm" | "execute" | "cancel" | "retry";
export function createPlan(body: PlanRequest): Promise<Plan> {
  return post("/plans", body);
}
export function submitPlan(
  plan: Plan,
  action: Action,
  ids: number[],
  id?: string,
): Promise<Plan> {
  const { version, key } = plan;
  const root = "/plans/" + plan.id + "/";
  if (action === "cancel") return post(root + action, {});
  if (action === "confirm")
    return post(root + action, {
      version,
      document_ids: ids,
    } satisfies Confirm);
  if (!key || (action === "retry" && (!id || plan.results[id] !== "failed")))
    throw Error("Kiểm tra lại kế hoạch trước khi thực hiện.");
  return post(root + (action === "retry" ? "retry/" + id : action), {
    version,
    key,
  } satisfies Execute);
}

interface Props {
  plan: Plan;
  filenames: Record<string, string>;
  busy: boolean;
  ids: number[];
  choose: (ids: number[]) => void;
  action: (kind: Action, id?: string) => void;
}
function Selection({ plan, busy, ids, choose }: Props) {
  const view = plan.preview!;
  const draft = plan.state === "draft";
  const items = view.items.filter((x) => Object.hasOwn(plan.results, x.id));
  return (
    <>
      <p>
        Bộ nhãn {view.group}.{" "}
        {draft
          ? "Chọn tệp cần sửa, sau đó kiểm tra trước khi thực hiện."
          : "Chỉ áp dụng cho danh sách đã xác nhận bên dưới."}
      </p>
      {view.create_label &&
        items.some((x) => x.actions.includes("assign_labels")) && (
          <p>Nhãn mới khi gán lần đầu · {view.create_label}</p>
        )}
      {draft && (
        <div className="row">
          <strong role="status">
            Đã chọn {ids.length}/{items.length} tệp
          </strong>
          <button
            disabled={busy}
            onClick={() =>
              choose(ids.length === items.length ? [] : items.map((x) => x.id))
            }
          >
            {ids.length === items.length ? "Bỏ chọn tất cả" : "Chọn tất cả"}
          </button>
        </div>
      )}
      {items.map((x) => (
        <article
          key={x.id}
          className="plan-file"
          data-selected={draft && ids.includes(x.id)}
        >
          <label className="check">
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
            )}
            <strong>
              #{x.id} · {x.filename}
            </strong>
          </label>
          <div>
            Nhãn · {x.before.labels.join(", ") || "Chưa gán"} →{" "}
            {x.after.labels.join(", ") || "Chưa gán"}
          </div>
          <div>
            Thư mục · {x.before.folder || "Gốc"} → {x.after.folder || "Gốc"}
          </div>
        </article>
      ))}
    </>
  );
}
function Results({ plan, busy, action, filenames }: Props) {
  return (
    <>
      <strong role="status">
        {plan.state === "undone"
          ? "Đã hoàn tác các tệp chuyển thành công"
          : "Thành công " +
            plan.success +
            "/" +
            Object.keys(plan.results).length}
      </strong>
      {Object.entries(plan.results).map(([id, v]) => {
        const expired =
          plan.state === "expired" && (v === "pending" || v === "failed");
        const Icon =
          v === "done" || v === "undone"
            ? CheckCircle2
            : v === "pending"
              ? Clock3
              : AlertCircle;
        return (
          <div key={id} className="plan-file row" data-outcome={v}>
            <div>
              <strong>
                <Icon aria-hidden="true" /> Tệp #{id}
                {v !== "unavailable" && filenames[id] && " · " + filenames[id]}
              </strong>
              <p>
                {plan.state === "cancelled"
                  ? "Đã hủy"
                  : expired
                    ? "Đã hết hạn · Cần lập kế hoạch mới"
                    : outcomes[v]}
              </p>
            </div>
            {v === "failed" &&
              plan.key &&
              !expired &&
              ["partial", "running"].includes(plan.state) && (
                <button
                  disabled={busy}
                  onClick={() => action("retry", id)}
                  aria-label={"Thử lại tệp #" + id}
                >
                  <RotateCcw aria-hidden="true" />
                  Thử lại
                </button>
              )}
          </div>
        );
      })}
    </>
  );
}
export function PlanDetail(props: Props) {
  const { plan, ids, busy, action } = props;
  const draft = plan.state === "draft";
  const resume =
    plan.key &&
    ["running", "partial"].includes(plan.state) &&
    Object.values(plan.results).includes("pending");
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, [plan]);
  return (
    <section className="card stack plan-detail" aria-label="Chi tiết kế hoạch">
      <div className="plan-heading">
        <h3 tabIndex={-1} ref={heading}>
          {states[plan.state]} · {plan.id.slice(0, 8)}
        </h3>
        <small>
          Hạn thực hiện {new Date(plan.expires * 1000).toLocaleString("vi-VN")}
        </small>
      </div>
      {plan.preview ? <Selection {...props} /> : <Results {...props} />}
      {plan.can_undo && (
        <button disabled={busy} onClick={() => action("undo")}>
          Hoàn tác chuyển thư mục
        </button>
      )}
      {(draft || plan.state === "confirmed" || resume) && (
        <div className="actions">
          {draft && plan.preview && (
            <button
              className="primary"
              disabled={busy || !ids.length}
              onClick={() => action("confirm")}
            >
              Xác nhận {ids.length} tệp
            </button>
          )}
          {(plan.state === "confirmed" || resume) && (
            <button
              className="primary"
              disabled={busy}
              onClick={() => action("execute")}
            >
              {resume ? "Tiếp tục tệp chưa xong" : "Thực hiện kế hoạch"}
            </button>
          )}
          {(draft || plan.state === "confirmed") && (
            <button disabled={busy} onClick={() => action("cancel")}>
              Hủy kế hoạch
            </button>
          )}
        </div>
      )}
    </section>
  );
}
