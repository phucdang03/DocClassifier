import { useState } from "react";
import { post, useApp, useData, Form, Title, Field } from "./ui";

export function clearSession() {
  for (const key of ["token", "session", "sid"]) sessionStorage.removeItem(key);
  location.hash = "";
  location.reload();
}

export function Recovery({ back }) {
  const [reset, setReset] = useState(false);
  const [message, show] = useState("");
  const [busy, wait] = useState(false);
  async function submit(e) {
    e.preventDefault();
    const values = Object.fromEntries(new FormData(e.currentTarget));
    wait(true);
    try {
      if (!reset) {
        const result = await post("/auth/forgot", values);
        show(result.message);
        setReset(true);
      } else {
        await post("/auth/reset", values);
        back("Đã đặt lại mật khẩu. Vui lòng đăng nhập.");
      }
    } catch (err) {
      show(err.message);
    } finally {
      wait(false);
    }
  }
  return (
    <form className="stack" onSubmit={submit}>
      <h1>{reset ? "Đặt lại mật khẩu" : "Quên mật khẩu"}</h1>
      {message && <p role="status">{message}</p>}
      {reset ? (
        <>
          <Field
            label="Mã dùng một lần"
            required
            name="code"
            autoComplete="one-time-code"
          />
          <Field
            label="Mật khẩu mới"
            type="password"
            name="password"
            autoComplete="new-password"
            required
            minLength={8}
          />
        </>
      ) : (
        <Field label="Email tài khoản" name="email" type="email" required />
      )}
      <button className="primary" disabled={busy}>
        {reset ? "Lưu mật khẩu mới" : "Gửi yêu cầu"}
      </button>
      {!reset && (
        <button type="button" className="link" onClick={() => setReset(true)}>
          Tôi đã có mã
        </button>
      )}
      <button type="button" className="link" onClick={() => back("")}>
        Về đăng nhập
      </button>
    </form>
  );
}

export function Password() {
  const { run, me } = useApp();
  return (
    <>
      <Title title="Đổi mật khẩu" sub={me.email} />
      <section className="card stack" style={{ maxWidth: 520 }}>
        <p>
          Đổi mật khẩu sẽ đăng xuất tất cả thiết bị. Dùng ít nhất 8 ký tự, tối
          đa 72 byte UTF-8.
        </p>
        <Form
          label="Đổi mật khẩu"
          submit={(v) =>
            run(async () => {
              if (v.password !== v.confirm)
                throw Error("Mật khẩu xác nhận không khớp");
              await post("/auth/password", {
                current: v.current,
                password: v.password,
              });
              clearSession();
            })
          }
        >
          <Field
            label="Mật khẩu hiện tại"
            type="password"
            name="current"
            required
            autoComplete="current-password"
          />
          <Field
            label="Mật khẩu mới"
            type="password"
            name="password"
            required
            minLength={8}
            autoComplete="new-password"
          />
          <Field
            label="Nhập lại mật khẩu mới"
            type="password"
            name="confirm"
            required
            autoComplete="new-password"
          />
        </Form>
      </section>
    </>
  );
}

const labels = {
  admin_granted_cli: "Cấp quyền quản trị",
  login: "Đăng nhập",
  logout: "Đăng xuất",
  register: "Đăng ký",
  locked: "Khóa",
  unlocked: "Mở khóa",
  login_failed: "Xác thực thất bại",
  recovery_requested: "Yêu cầu khôi phục",
  code_issued: "Cấp mã",
  password_reset: "Đặt lại mật khẩu",
  password_changed: "Đổi mật khẩu",
};

export function Accounts() {
  const { me, run } = useApp();
  const [events, toggle] = useState(false);
  const [offset, page] = useState(0);
  const [q, search] = useState("");
  const [issued, setIssued] = useState(null);
  const [epoch, bump] = useState(0);
  const path = events ? "events?" : "users?q=" + encodeURIComponent(q) + "&";
  const [data, loading] = useData(
    "/auth/" + path + "offset=" + offset + "&reload=" + epoch,
  );
  function act(u, code) {
    const verb = code
      ? "Cấp mã sau khi đã xác minh danh tính"
      : u.locked
        ? "Mở khóa"
        : "Khóa";
    if (!confirm(verb + " cho " + u.email + "?")) return;
    setIssued(null);
    run(
      async () => {
        const base = "/auth/users/" + u.id;
        if (code) {
          const result = await post(base + "/code");
          setIssued({ email: u.email, code: result.code });
        } else await post(base + "/lock", { locked: !u.locked });
        bump((n) => n + 1);
      },
      "Đã cập nhật",
      false,
    );
  }
  return (
    <>
      <Title
        title={events ? "Nhật ký bảo mật" : "Người dùng"}
        sub="Chỉ quản trị viên có quyền truy cập."
      />
      <section className="card stack">
        <button
          onClick={() => {
            toggle(!events);
            page(0);
            setIssued(null);
          }}
        >
          {events ? "Danh sách tài khoản" : "Nhật ký bảo mật"}
        </button>
        {!events && (
          <input
            aria-label="Tìm theo email"
            placeholder="Tìm theo email"
            value={q}
            onChange={(e) => {
              search(e.target.value);
              page(0);
            }}
          />
        )}
        {issued && (
          <div role="status" className="stack">
            <b>Mã của {issued.email} · hiệu lực 15 phút</b>
            <code style={{ overflowWrap: "anywhere" }}>{issued.code}</code>
            Chỉ chuyển qua kênh riêng đã xác minh. Mã chỉ hiển thị lần này.
            <button onClick={() => setIssued(null)}>Ẩn mã</button>
          </div>
        )}
        {!data ? (
          loading
        ) : (
          <>
            {!data[0].length && <p>Không có kết quả.</p>}
            {data[0].map((u) => (
              <div key={u.id} className="account-line">
                {events ? (
                  <>
                    <span>
                      {new Date(u.created_at).toLocaleString("vi-VN")}
                    </span>
                    <b>{labels[u.action] || u.action}</b>
                    <span>
                      Thực hiện {u.actor_id || "—"} · Đối tượng{" "}
                      {u.target_id || "—"}
                    </span>
                  </>
                ) : (
                  <>
                    <b>
                      #{u.id} · {u.email}
                    </b>
                    <span>
                      {u.role} · {u.locked ? "Đã khóa" : "Hoạt động"}
                    </span>
                    {u.role === "user" && (
                      <button onClick={() => act(u, false)}>
                        {u.locked ? "Mở khóa" : "Khóa"}
                      </button>
                    )}
                    {u.pending && me.id !== u.id && (
                      <button className="primary" onClick={() => act(u, true)}>
                        Cấp mã khôi phục
                      </button>
                    )}
                  </>
                )}
              </div>
            ))}
            <div className="account-line">
              <button disabled={!offset} onClick={() => page(offset - 25)}>
                Trước
              </button>
              Trang {offset / 25 + 1}
              <button
                disabled={data[0].length < 25}
                onClick={() => page(offset + 25)}
              >
                Tiếp
              </button>
            </div>
          </>
        )}
      </section>
    </>
  );
}
