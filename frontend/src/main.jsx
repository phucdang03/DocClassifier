import { createRoot } from "react-dom/client";
import { useState, useEffect, useRef } from "react";
import {
  Users,
  KeyRound,
  LayoutDashboard,
  FolderOpen,
  Tags,
  ListChecks,
  Database,
  Boxes,
  Sparkles,
  ArrowRight,
  LogOut,
  Menu,
  RefreshCw,
  Eye,
  EyeOff,
  Layers,
  LoaderCircle,
  CheckCircle2,
  ChevronRight,
} from "lucide-react";
import { api, post, AppContext, useData, names, Field } from "./ui";
import { Home, Documents, Queue, Labels } from "./workspace";
import { DocumentView, Preview } from "./classify";
import { Accounts, Password, Recovery, clearSession } from "./accounts";
import { Datasets, Models } from "./models";
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "./style.css";
function Brand() {
  return (
    <div className="brand">
      <img src="/mark.svg" width="36" alt="" />
      DocClassifier
    </div>
  );
}
function Login({ done }) {
  const [forgot, setForgot] = useState(false);
  const [register, toggle] = useState(false),
    [show, reveal] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function login(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const { email, password } = Object.fromEntries(
      new FormData(e.currentTarget),
    );
    try {
      if (register) await post("/auth/register", { email, password });
      const data = await post(
        "/auth/login",
        new URLSearchParams({ username: email, password }),
      );
      sessionStorage.setItem("session", data.session_id);
      sessionStorage.setItem("token", data.access_token);
      done(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="login">
      <section>
        <Brand />
        <div className="visual">
          <div className="orbit" />
          <div className="orbit small" />
          <div className="sheet back" />
          <div className="sheet">
            <div className="file">AI</div>
            <b>Phân loại tài liệu</b>
            <i />
            <i />
            <i />
            <div className="chips">
              <span>Hợp đồng</span>
              <span>Pháp lý</span>
            </div>
          </div>
          <div className="stamp">
            <CheckCircle2 />
            Đã duyệt
          </div>
          <div className="magic">
            <Sparkles />
          </div>
        </div>
        <div>
          <h1>Từ tài liệu đến dữ liệu có nhãn.</h1>
          <p>
            Phân loại bằng AI, kiểm duyệt và huấn luyện mô hình trong cùng một
            không gian.
          </p>
        </div>
      </section>
      <main>
        {forgot ? (
          <Recovery
            back={(message) => {
              setForgot(false);
              setError(message);
            }}
          />
        ) : (
          <form onSubmit={login} className="stack">
            <Brand />
            <div>
              <h1>{register ? "Tạo tài khoản" : "Đăng nhập"}</h1>
              <p>
                {register
                  ? "Bắt đầu quản lý tài liệu với DocClassifier."
                  : "Truy cập không gian làm việc của bạn."}
              </p>
            </div>
            <Field
              label="Email"
              name="email"
              type="email"
              placeholder="ban@congty.vn"
              autoComplete="email"
            />
            <div className="password">
              <Field
                label="Mật khẩu"
                type={show ? "text" : "password"}
                name="password"
                minLength={8}
                maxLength={72}
                placeholder="Tối thiểu 8 ký tự"
                autoComplete={register ? "new-password" : "current-password"}
              />
              <button
                className="icon"
                type="button"
                aria-label="Hiện hoặc ẩn mật khẩu"
                onClick={() => reveal(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </div>
            {error && (
              <div role="alert" className="error">
                {error}
              </div>
            )}
            <button className="primary" disabled={busy}>
              {register ? "Đăng ký" : "Đăng nhập"} <ArrowRight />
            </button>
            <div className="center">
              {register ? "Đã có tài khoản?" : "Chưa có tài khoản?"}{" "}
              <button
                type="button"
                className="link"
                onClick={() => {
                  toggle(!register);
                  setError("");
                }}
              >
                {register ? "Đăng nhập" : "Đăng ký"}
              </button>
            </div>
            {!register && (
              <button
                className="link"
                type="button"
                onClick={() => setForgot(true)}
              >
                Quên mật khẩu?
              </button>
            )}
          </form>
        )}
      </main>
    </div>
  );
}
const pages = {
  home: ["Tổng quan", LayoutDashboard, Home],
  docs: ["Tài liệu", FolderOpen, Documents],
  queue: ["Gán nhãn & duyệt", ListChecks, Queue],
  labels: ["Bộ nhãn", Tags, Labels],
  preview: ["Phân loại AI", Sparkles, Preview],
  datasets: ["Tập dữ liệu", Database, Datasets],
  models: ["Mô hình", Boxes, Models],
  users: ["Người dùng", Users, Accounts],
  password: ["Đổi mật khẩu", KeyRound, Password],
  doc: ["Chi tiết tài liệu", FolderOpen, DocumentView],
};
function Shell() {
  const [data, loading] = useData("/auth/me", "/label-sets");
  const [route, change] = useState(location.hash.slice(1)),
    [sid, choose] = useState(+sessionStorage.getItem("sid")),
    [epoch, refresh] = useState(0),
    [menu, setMenu] = useState(false),
    [msg, notify] = useState(""),
    [error, fail] = useState(""),
    [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const menuButton = useRef(null),
    sidebar = useRef(null);
  useEffect(() => {
    if (!menu) return;
    sidebar.current?.querySelector("nav a")?.focus();
    function escape(event) {
      if (event.key === "Escape") {
        setMenu(false);
        menuButton.current?.focus();
      }
    }
    document.addEventListener("keydown", escape);
    return () => document.removeEventListener("keydown", escape);
  }, [menu]);
  useEffect(() => {
    function next() {
      notify("");
      change(location.hash.slice(1));
      fail("");
      setMenu(false);
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", next);
    return () => window.removeEventListener("hashchange", next);
  }, []);
  useEffect(() => {
    if (msg) {
      const t = setTimeout(() => notify(""), 4000);
      return () => clearTimeout(t);
    }
  }, [msg]);
  if (!data) return loading;
  const [me, sets] = data,
    admin = me.role === "admin",
    set = sets.find((s) => s.id === sid) || sets[0];
  const personal = set.scope === "personal";
  const allowed = Object.keys(pages).filter(
    (k) =>
      (!personal || !["preview", "datasets", "models"].includes(k)) &&
      (admin || !["datasets", "models", "users"].includes(k)),
  );
  const [key, id] = route.split("/"),
    active =
      allowed.includes(key) && (key !== "doc" || /^\d+$/.test(id))
        ? key
        : "home";
  const [title, , Page] = pages[active];
  const reload = () => {
    fail("");
    refresh((v) => v + 1);
  };
  async function run(job, text = "Đã lưu thay đổi", reset = true) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    fail("");
    notify("");
    try {
      const dest = await job();
      if (reset) reload();
      if (typeof dest === "string" && dest.startsWith("doc/"))
        location.hash = dest;
      notify(text);
    } catch (e) {
      fail(e.message);
    } finally {
      setBusy(false);
      lock.current = false;
    }
  }
  async function logout() {
    try {
      await post("/auth/logout");
    } catch (e) {
      fail(e.message);
      return;
    }
    clearSession();
  }
  return (
    <AppContext.Provider
      value={{
        me,

        admin,
        sid: set.id,
        personal,
        sets,
        run,
        reload,
        busy,
        error,
        fail,
      }}
    >
      <div className={"shell " + (menu ? "open" : "")}>
        {menu && (
          <button
            className="scrim"
            onClick={() => setMenu(false)}
            aria-label="Đóng menu"
          />
        )}
        <aside
          id="sidebar"
          ref={sidebar}
          onBlur={(e) => {
            if (
              menu &&
              e.relatedTarget &&
              !e.currentTarget.contains(e.relatedTarget)
            )
              setMenu(false);
          }}
        >
          <Brand />
          <nav>
            {allowed
              .filter((k) => k !== "doc")
              .map((k) => {
                const [label, Icon] = pages[k];
                return (
                  <div key={k}>
                    {(k === "home" || k === "preview") && (
                      <small>
                        {k === "home"
                          ? "Không gian làm việc"
                          : "Trí tuệ nhân tạo"}
                      </small>
                    )}
                    <a
                      href={"#" + k}
                      className={
                        k === (active === "doc" ? "docs" : active)
                          ? "active"
                          : ""
                      }
                      onClick={() => setMenu(false)}
                    >
                      <Icon />
                      {label}
                    </a>
                  </div>
                );
              })}
          </nav>
          <div className="profile">
            <b>{me.email[0].toUpperCase()}</b>
            <div>
              <strong title={me.email}>{me.email}</strong>
              <p>{names[me.role]}</p>
            </div>
            <button
              className="icon"
              title="Đăng xuất"
              aria-label="Đăng xuất"
              onClick={logout}
            >
              <LogOut />
            </button>
          </div>
        </aside>
        <div className="work">
          <header>
            <button
              className="icon mobile"
              ref={menuButton}
              aria-expanded={menu}
              aria-controls="sidebar"
              aria-label="Menu"
              onClick={() => setMenu(true)}
            >
              <Menu />
            </button>
            <span>DocClassifier</span>
            <ChevronRight />
            <strong>{title}</strong>
            <label className="scope">
              <Layers />
              <select
                aria-label="Bộ nhãn hiện tại"
                value={set.id}
                onChange={(e) => {
                  sessionStorage.setItem("sid", e.target.value);
                  choose(+e.target.value);
                  fail("");
                }}
              >
                {sets.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} · {s.scope === "personal" ? "Cá nhân" : "Chung"}
                  </option>
                ))}
              </select>
            </label>
            <button
              className="icon"
              onClick={reload}
              aria-label="Làm mới"
              title="Làm mới"
            >
              <RefreshCw />
            </button>
          </header>
          <main key={[set.id, route, epoch].join(":")}>
            {error && (
              <div
                role="alert"
                className="error sticky"
                onClick={() => fail("")}
              >
                {error}
              </div>
            )}
            {set.name.startsWith("DEMO ·") && (
              <p role="note" className="card">
                <strong>DEMO</strong> · Dữ liệu tự soạn, chưa duyệt nghiệp vụ.
                Không dùng kết quả để ra quyết định thật.
              </p>
            )}
            <Page id={+id} />
          </main>
        </div>
        {msg && (
          <div role="status" className="toast">
            <CheckCircle2 />
            {msg}
          </div>
        )}
        {busy && (
          <div className="busy">
            <LoaderCircle className="spin" />
            Đang xử lý…
          </div>
        )}
      </div>
    </AppContext.Provider>
  );
}
function App() {
  const [auth, set] = useState(!!sessionStorage.getItem("token"));
  return auth ? <Shell /> : <Login done={set} />;
}
createRoot(document.getElementById("root")).render(<App />);
