import {
  createContext,
  useContext,
  useState,
  useEffect,
  useRef,
  useId,
  useLayoutEffect,
} from "react";
import {
  ChevronLeft,
  ChevronRight,
  Inbox,
  LoaderCircle,
  X,
} from "lucide-react";
export const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);
let refreshing;
async function renew() {
  const sid = sessionStorage.getItem("session");
  if (!sid) return false;
  const response = await fetch(
    (import.meta.env.VITE_API_URL || "/api") + "/auth/refresh",
    {
      method: "POST",
      credentials: "include",
      headers: { "X-Doc-Session": sid },
    },
  );
  if (!response.ok || sid !== sessionStorage.getItem("session")) return false;
  const data = await response.json();
  sessionStorage.setItem("token", data.access_token);
  return true;
}
export async function api(
  path,
  method = "GET",
  body,
  download = false,
  retried = false,
) {
  const original = body;
  const token = sessionStorage.getItem("token");
  const headers = token ? { Authorization: "Bearer " + token } : {};
  if (body && !(body instanceof FormData || body instanceof URLSearchParams)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch((import.meta.env.VITE_API_URL || "/api") + path, {
      credentials: "include",
      method,
      headers,
      body,
    });
  } catch {
    throw Error("Không kết nối được máy chủ. Kiểm tra backend và thử lại.");
  }
  if (res.status === 401 && token && !retried && path !== "/auth/login") {
    if (
      token !== sessionStorage.getItem("token") ||
      (await (refreshing ??= renew().finally(() => {
        refreshing = null;
      })))
    ) {
      return api(path, method, original, download, true);
    }
  }
  if (
    res.status === 401 &&
    token &&
    token === sessionStorage.getItem("token")
  ) {
    sessionStorage.removeItem("session");
    sessionStorage.removeItem("token");
    location.reload();
  }
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}));
    const error = Error(
      Array.isArray(detail)
        ? detail.map((d) => d.msg).join(" · ")
        : detail?.message ||
            (typeof detail === "string"
              ? detail
              : "Yêu cầu thất bại (" + res.status + ")"),
    );
    error.documentId = detail?.document_id;
    throw error;
  }
  return download ? res.blob() : res.status === 204 ? null : res.json();
}
export const post = (path, body) => api(path, "POST", body);
export function useData(...paths) {
  const key = JSON.stringify(paths),
    [retry, set] = useState(0),
    [result, save] = useState({});
  useEffect(() => {
    let alive = true;
    save({});
    Promise.all(JSON.parse(key).map((p) => (p ? api(p) : null)))
      .then((data) => {
        if (alive) save({ key, data });
      })
      .catch((e) => {
        if (alive) save({ key, error: e.message });
      });
    return () => {
      alive = false;
    };
  }, [key, retry]);
  const ready = result.key === key;
  return [
    ready ? result.data : null,
    ready && result.error ? (
      <div className="error">
        {result.error} <button onClick={() => set(retry + 1)}>Thử lại</button>
      </div>
    ) : (
      <div className="loading">
        <LoaderCircle className="spin" /> Đang tải…
      </div>
    ),
  ];
}
export const names = {
  extracted: "Đã trích xuất",
  failed: "Lỗi trích xuất",
  uploaded: "Đã tải lên",
  extracting: "Đang xử lý",
  pending: "Chưa gán",
  completed: "Chờ duyệt",
  approved: "Đã duyệt",
  rejected: "Trả lại",
  in_progress: "Đang gán",
  candidate: "Ứng viên",
  active: "Đang dùng",
  archived: "Lưu trữ",
  draft: "Bản nháp",
  frozen: "Đã khóa",
  admin: "Quản trị viên",

  user: "Thành viên",
  activate: "Kích hoạt",
  rollback: "Khôi phục",
  deactivate: "Ngừng dùng",
  saved: "Đã lưu riêng",
  feedback_saved: "Lưu nhãn từ AI",
  withdrawn: "Đã rút quyền",
  reopened: "Mở lại",
  submitted: "Gửi duyệt",
  labels_changed: "Sửa nhãn",
  started: "Bắt đầu",
};
export const date = (s) =>
  new Date(s).toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Asia/Ho_Chi_Minh",
  });
export const pct = (n) =>
  n == null
    ? "—"
    : (100 * n).toLocaleString("vi-VN", { maximumFractionDigits: 1 }) + "%";
export const Badge = ({ value }) => (
  <span className={"badge " + value}>{names[value] || value}</span>
);
export const Empty = ({ children }) => (
  <div className="empty">
    <Inbox size={28} />
    {children || "Chưa có dữ liệu"}
  </div>
);
export const Title = ({ title, sub, children }) => (
  <div className="row title">
    <div>
      <h1>{title}</h1>
      {sub && <p>{sub}</p>}
    </div>
    {children}
  </div>
);
export function Pager({ page, set, total, size = 12, count }) {
  if ((!page && (total ?? Infinity) <= size) || (!page && count < size))
    return null;
  return (
    <footer>
      <span>
        Trang {page + 1}
        {total != null ? " · " + total + " kết quả" : ""}
      </span>
      <button
        aria-label="Trang trước"
        disabled={!page}
        onClick={() => set(page - 1)}
      >
        <ChevronLeft />
      </button>
      <button
        aria-label="Trang sau"
        disabled={total == null ? count < size : (page + 1) * size >= total}
        onClick={() => set(page + 1)}
      >
        <ChevronRight />
      </button>
    </footer>
  );
}
export function Modal({ title, close, children }) {
  const ref = useRef();
  const { error, fail, busy } = useApp();
  const titleId = useId();
  useLayoutEffect(() => {
    const dialog = ref.current;
    const trigger = document.activeElement;
    dialog.showModal();
    return () => {
      dialog.close();
      if (trigger instanceof HTMLElement && trigger.isConnected)
        trigger.focus();
    };
  }, []);
  return (
    <dialog
      aria-labelledby={titleId}
      ref={ref}
      onCancel={(e) => {
        if (busy) e.preventDefault();
        else {
          fail("");
          close();
        }
      }}
    >
      <div className="row">
        <h2 id={titleId}>{title}</h2>
        <button
          aria-label="Đóng"
          className="icon"
          disabled={busy}
          onClick={() => {
            fail("");
            close();
          }}
        >
          <X />
        </button>
      </div>
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
      {busy && <p>Đang xử lý…</p>}
      {children}
    </dialog>
  );
}
export function Form({ children, submit, label = "Lưu", danger = false }) {
  const { busy } = useApp();
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        submit(Object.fromEntries(new FormData(e.currentTarget)));
      }}
    >
      {children}
      <button className={danger ? "danger" : "primary"} disabled={busy}>
        {label}
      </button>
    </form>
  );
}
export const Field = ({ label, ...props }) => (
  <label>
    {label}
    <input required {...props} />
  </label>
);
export const Check = ({ name, children, ...props }) => (
  <label className="check">
    <input type="checkbox" name={name} {...props} />
    {children}
  </label>
);
