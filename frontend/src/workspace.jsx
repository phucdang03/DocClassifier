import { Agent } from "./agent";
import { Answers } from "./answers";
import { SemanticSearch } from "./semantic";
import { Batch } from "./jobs";
import { Trash } from "./lifecycle";
import { useState } from "react";
import {
  Star,
  Folder,
  Files,
  Upload,
  Clock3,
  CheckCheck,
  FileCheck2,
  ArrowRight,
  Plus,
  Search,
  ChevronRight,
  Trash2,
  Pencil,
} from "lucide-react";
import {
  api,
  post,
  useApp,
  useData,
  names,
  Title,
  Badge,
  Pager,
  Modal,
  Empty,
  Field,
  Form,
  Check,
  date,
  pct,
} from "./ui";
export function UploadButton() {
  const [files, pick] = useState([]);
  const [open, set] = useState(false),
    { run } = useApp();
  return (
    <>
      <button className="primary" onClick={() => set(true)}>
        <Upload />
        Tải tài liệu
      </button>
      {open && (
        <Modal
          title="Tải tài liệu"
          close={() => {
            pick([]);
            set(false);
          }}
        >
          {files.length > 1 ? (
            <Batch files={files} />
          ) : (
            <Form
              label="Tải lên"
              submit={({ file }) =>
                run(async () => {
                  const form = new FormData();
                  form.append("file", file);
                  const d = await post("/documents", form);
                  return "doc/" + d.id;
                }, "Đã tải tài liệu")
              }
            >
              <Field
                label="Chọn tệp PDF, DOCX hoặc TXT"
                type="file"
                multiple
                onChange={(e) => pick(Array.from(e.target.files))}
                name="file"
                accept=".pdf,.docx,.txt"
              />
            </Form>
          )}
        </Modal>
      )}
    </>
  );
}

const stages = ["approved", "completed", "in_progress", "rejected", "pending"];
const colors = ["#6554e9", "#f8b956", "#51c7bb", "#fa818a", "#dfe3ed"];
function DocsTable({ items, edit }) {
  const { sid } = useApp();
  if (!items.length) return <Empty>Chưa có tài liệu phù hợp</Empty>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Tên tài liệu</th>
            <th>Trạng thái</th>
            <th>Nhãn</th>
            <th>Ngày tải lên</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {items.map((d) => (
            <tr key={d.id}>
              <td>
                <a className="filename" href={"#doc/" + d.id}>
                  <span className={"file " + d.file_type}>{d.file_type}</span>
                  {d.filename}
                </a>
                {(d.folder || d.favorite) && (
                  <div className="library-meta">
                    {d.favorite && (
                      <Star aria-label="Yêu thích" fill="currentColor" />
                    )}
                    {d.folder && (
                      <>
                        <Folder />
                        {d.folder}
                      </>
                    )}
                  </div>
                )}
                {d.snippet && <p className="excerpt">{d.snippet}</p>}
              </td>
              <td>
                <Badge value={d.status} />
              </td>
              <td>
                {d.labels
                  .filter((l) => l.label_set_id === sid)
                  .map((l) => (
                    <span key={l.id} className="tag">
                      {l.name}
                    </span>
                  ))}
                {!d.labels.some((l) => l.label_set_id === sid) && "—"}
              </td>
              <td>{date(d.created_at)}</td>
              <td>
                {edit && (
                  <button
                    className="icon"
                    title="Đổi tên, chuyển thư mục hoặc đánh dấu yêu thích"
                    aria-label={"Sắp xếp " + d.filename}
                    onClick={() => edit(d)}
                  >
                    <Pencil />
                  </button>
                )}
                <a href={"#doc/" + d.id} aria-label="Xem chi tiết">
                  <ChevronRight />
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Home() {
  const { sid } = useApp(),
    [data, loading] = useData(
      "/documents?limit=5",
      "/annotations/stats?label_set_id=" + sid,
      "/documents/activity",
    );
  if (!data) return loading;
  const [docs, s, days] = data,
    max = Math.max(4, ...days.map((d) => d.count)),
    step = Math.ceil(max / 4);
  const percent = s.total ? (100 * s.labeled) / s.total : 0;
  return (
    <>
      <Title title="Tổng quan" sub="Theo dõi tài liệu và tiến độ gán nhãn.">
        <UploadButton />
      </Title>
      <div className="stats">
        {[
          [Files, "Tổng tài liệu", docs.total, "docs"],
          [FileCheck2, "Đã trích xuất", s.total, "docs/extracted"],
          [Clock3, "Chờ duyệt", s.completed, "queue/completed"],
          [CheckCheck, "Đã duyệt huấn luyện", s.approved, "queue/approved"],
        ].map(([I, t, n, path]) => (
          <a key={t} className="card stat" href={"#" + path}>
            <i>
              <I />
            </i>
            <div>
              {t}
              <strong>{n.toLocaleString("vi-VN")}</strong>
            </div>
          </a>
        ))}
      </div>
      <div className="charts">
        <section className="card">
          <div className="row">
            <h2>Tài liệu tải lên</h2>
            <span className="muted">7 ngày qua</span>
          </div>
          <div className="chart">
            {[4, 3, 2, 1, 0].map((i) => (
              <div
                className="gridline"
                key={i}
                style={{ bottom: i * 25 + "%" }}
              >
                <span>{i * step}</span>
              </div>
            ))}
            {days.map((d) => (
              <div className="column" key={d.day}>
                <div
                  className="bar"
                  style={{ height: (d.count / (4 * step)) * 100 + "%" }}
                >
                  <b>{d.count || ""}</b>
                </div>
                <span>{d.day.slice(8) + "/" + d.day.slice(5, 7)}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="card">
          <h2>Tiến độ gán nhãn</h2>
          <div className="progress">
            <div
              className="ring"
              style={{
                background: s.total
                  ? `conic-gradient(#6554e9 ${percent}%, #edf0f6 0)`
                  : "#edf0f6",
              }}
            >
              <div>
                <strong>{s.total ? pct(s.labeled / s.total) : "—"}</strong>
                {s.total
                  ? `${s.labeled}/${s.total} có nhãn`
                  : "Chưa có tài liệu"}
              </div>
            </div>
            <div>
              <small>Trạng thái xử lý</small>
              {stages.map((k, i) => (
                <a key={k} href={"#queue/" + k}>
                  <i style={{ background: colors[i] }} />
                  {names[k]}
                  <b>{s[k]}</b>
                </a>
              ))}
            </div>
          </div>
        </section>
      </div>
      <section className="card">
        <div className="row">
          <h2>Tài liệu gần đây</h2>
          <a className="link" href="#docs">
            Xem tất cả <ArrowRight />
          </a>
        </div>
        <DocsTable items={docs.items} />
      </section>
    </>
  );
}
export function Documents() {
  return location.hash === "#docs/trash" ? <Trash /> : <Library />;
}
function Library() {
  const [planning, togglePlan] = useState(false);
  const [asking, setAsking] = useState(false);
  const [semantic, toggleSemantic] = useState(false);
  const [term, setTerm] = useState(""),
    [q, search] = useState(""),
    [status, filter] = useState(location.hash.split("/")[1] || ""),
    [page, set] = useState(0);
  const { sid, run } = useApp();
  const [selected, choose] = useState([]),
    [mode, match] = useState("any"),
    [folder, move] = useState(""),
    [favorite, star] = useState(false),
    [editing, edit] = useState(null),
    [revision, refresh] = useState(0);
  const params = new URLSearchParams({
    limit: 12,
    offset: page * 12,
    search: q,
    status,
    label_mode: mode,
  });
  for (const id of selected) params.append("label_id", id);
  if (folder) params.set("folder", folder.slice(1));
  if (favorite) params.set("favorite", "true");
  const [data, loading] = useData("/documents?" + params + "&v=" + revision);
  const [groups, groupLoading] = useData(
    "/documents/folders?v=" + revision,
    "/labels?label_set_id=" + sid,
  );
  const folders = groups?.[0] || [];
  function save(fields) {
    run(
      async () => {
        const changes = {
          filename: fields.filename.trim(),
          folder: fields.folder.trim() || null,
          favorite: !!fields.favorite,
        };
        for (const key of Object.keys(changes))
          if (changes[key] === editing[key]) delete changes[key];
        await api("/documents/" + editing.id, "PATCH", changes);
        edit(null);
        set(0);
        refresh((n) => n + 1);
      },
      "Đã cập nhật thư viện",
      false,
    );
  }
  function clear() {
    setTerm("");
    search("");
    filter("");
    move("");
    star(false);
    choose([]);
    match("any");
    set(0);
  }
  return (
    <>
      <Title title="Tài liệu">
        <div className="actions">
          <button
            aria-expanded={planning}
            onClick={() => togglePlan(!planning)}
          >
            {planning ? "Đóng trợ lý" : "Trợ lý"}
          </button>
          <button aria-expanded={asking} onClick={() => setAsking(!asking)}>
            {asking ? "Đóng hỏi đáp" : "Hỏi đáp"}
          </button>
          <button
            aria-expanded={semantic}
            onClick={() => toggleSemantic(!semantic)}
          >
            {semantic ? "Đóng tìm theo nghĩa" : "Tìm theo nghĩa"}
          </button>
          <a href="#docs/trash" className="link">
            <Trash2 /> Thùng rác
          </a>
          <UploadButton />
        </div>
      </Title>
      {planning && (
        <Agent key={sid} sid={sid} onFinish={() => refresh((n) => n + 1)} />
      )}
      {asking && (
        <div className="card">
          <Answers />
        </div>
      )}
      {semantic && <SemanticSearch />}
      <section className="card">
        <div className="row">
          <form
            className="inline library-search"
            onSubmit={(e) => {
              e.preventDefault();
              search(term.trim());
              set(0);
            }}
          >
            <input
              type="search"
              placeholder="Tìm theo tên hoặc nội dung"
              aria-label="Tìm theo tên hoặc nội dung"
              maxLength={255}
              value={term}
              onChange={(e) => {
                setTerm(e.target.value);
                if (!e.target.value) {
                  search("");
                  set(0);
                }
              }}
            />
            <button aria-label="Tìm">
              <Search />
            </button>
          </form>
          <select
            aria-label="Trạng thái"
            value={status}
            onChange={(e) => {
              filter(e.target.value);
              set(0);
            }}
          >
            <option value="">Mọi trạng thái</option>
            {["uploaded", "extracting", "extracted", "failed"].map((k) => (
              <option key={k} value={k}>
                {names[k]}
              </option>
            ))}
          </select>
        </div>
        <div className="library-filters">
          <select
            aria-label="Lọc thư mục"
            value={folder}
            onChange={(e) => {
              move(e.target.value);
              set(0);
            }}
          >
            <option value="">Mọi thư mục</option>
            <option value="/">Chưa xếp thư mục</option>
            {[
              ...new Set([
                ...folders,
                ...(folder.length > 1 ? [folder.slice(1)] : []),
              ]),
            ].map((f) => (
              <option key={f} value={"/" + f}>
                {f}
              </option>
            ))}
          </select>
          <Check
            checked={favorite}
            onChange={(e) => {
              star(e.target.checked);
              set(0);
            }}
          >
            Chỉ yêu thích
          </Check>
          <button onClick={clear}>Xóa bộ lọc</button>
        </div>
        {groups ? (
          <details className="library-labels">
            <summary>
              Lọc theo nhãn {selected.length > 0 && "(" + selected.length + ")"}
            </summary>
            {groups[1].length ? (
              <>
                <select
                  aria-label="Cách khớp nhãn"
                  value={mode}
                  onChange={(e) => {
                    match(e.target.value);
                    set(0);
                  }}
                >
                  <option value="any">Khớp bất kỳ</option>
                  <option value="all">Khớp tất cả</option>
                </select>
                <div className="choices">
                  {groups[1].map((l) => (
                    <Check
                      key={l.id}
                      checked={selected.includes(l.id)}
                      disabled={
                        selected.length >= 100 && !selected.includes(l.id)
                      }
                      onChange={(e) => {
                        choose(
                          e.target.checked
                            ? [...selected, l.id]
                            : selected.filter((id) => id !== l.id),
                        );
                        set(0);
                      }}
                    >
                      {l.name}
                    </Check>
                  ))}
                </div>
              </>
            ) : (
              <p>Bộ này chưa có nhãn.</p>
            )}
          </details>
        ) : (
          groupLoading
        )}
        {editing && (
          <Modal title="Sắp xếp tài liệu" close={() => edit(null)}>
            <Form submit={save}>
              <Field
                label="Tên hiển thị"
                name="filename"
                maxLength={255}
                defaultValue={editing.filename}
              />
              <Field
                label="Thư mục cá nhân"
                name="folder"
                list="folders"
                maxLength={100}
                placeholder="Chọn hoặc nhập tên thư mục mới"
                required={false}
                defaultValue={editing.folder || ""}
              />
              <datalist id="folders">
                {folders.map((f) => (
                  <option key={f} value={f} />
                ))}
              </datalist>
              <small>Để trống để đưa tài liệu ra khỏi thư mục.</small>
              <Check name="favorite" defaultChecked={editing.favorite}>
                Đánh dấu yêu thích
              </Check>
            </Form>
          </Modal>
        )}
        {data ? (
          <>
            <p className="muted" role="status">
              {data[0].total} tài liệu{q && " · “" + q + "”"}
            </p>
            <DocsTable items={data[0].items} edit={edit} />
            <Pager page={page} set={set} total={data[0].total} />
          </>
        ) : (
          loading
        )}
      </section>
    </>
  );
}
function Review({ id, close }) {
  const { sid, run, busy } = useApp(),
    [data, loading] = useData("/reviews/" + id + "?label_set_id=" + sid),
    [note, write] = useState("");
  const item = data?.[0];
  function decide(decision) {
    run(
      () =>
        post("/documents/" + id + "/annotations/" + sid + "/review", {
          expected_revision: item.revision,
          decision,
          note: note.trim() || null,
        }),
      decision === "approve" ? "Đã phê duyệt" : "Đã trả lại",
    );
  }
  return (
    <Modal title={"Bản gửi #" + id} close={close}>
      {item ? (
        <div className="stack">
          <article>{item.text}</article>
          <div>
            {item.labels.length
              ? item.labels.map((name) => (
                  <span className="tag" key={name}>
                    {name}
                  </span>
                ))
              : "Đã xác nhận không có nhãn"}
          </div>
          <textarea
            aria-label="Ghi chú duyệt"
            placeholder="Ghi chú hoặc lý do trả lại"
            maxLength={2000}
            value={note}
            onChange={(e) => write(e.target.value)}
          />
          <div className="actions">
            <button
              disabled={busy || !note.trim()}
              onClick={() => decide("reject")}
            >
              Trả lại
            </button>
            <button
              className="primary"
              disabled={busy}
              onClick={() => decide("approve")}
            >
              Phê duyệt
            </button>
          </div>
        </div>
      ) : (
        loading
      )}
    </Modal>
  );
}

function Reviews() {
  const { sid } = useApp(),
    [page, set] = useState(0),
    [id, open] = useState(null),
    [data, loading] = useData(
      "/reviews?label_set_id=" + sid + "&limit=12&offset=" + page * 12,
    );
  return (
    <section className="card">
      <h2>Bản gửi huấn luyện</h2>
      <p>
        Chỉ hiển thị văn bản và nhãn mà chủ kho đồng ý chia sẻ trong bộ hiện
        tại.
      </p>
      {data ? (
        <>
          {data[0].map((item) => (
            <div className="line" key={item.document_id}>
              <strong>
                Bản gửi #{item.document_id} · Lần sửa {item.revision}
              </strong>
              <button onClick={() => open(item.document_id)}>
                Xem để duyệt
              </button>
            </div>
          ))}
          {!data[0].length && <Empty>Không có bản gửi chờ duyệt</Empty>}
          <Pager page={page} set={set} count={data[0].length} />
        </>
      ) : (
        loading
      )}
      {id && <Review id={id} close={() => open(null)} />}
    </section>
  );
}

export function Queue() {
  const { sid, admin, personal } = useApp(),
    [status, filter] = useState(location.hash.split("/")[1] || ""),
    [page, set] = useState(0);
  const [data, loading] = useData(
    "/annotations?limit=12&offset=" +
      page * 12 +
      "&label_set_id=" +
      sid +
      (status ? "&status=" + encodeURIComponent(status) : ""),
  );
  return (
    <>
      <Title
        title="Gán nhãn & duyệt"
        sub="Lọc và gán nhãn cho tài liệu trong kho riêng của bạn."
      />
      {admin && !personal && <Reviews />}
      <section className="card">
        {admin && <h2>Kho của tôi</h2>}
        <div className="tabs">
          {["", ...stages.slice().reverse()].map((k) => (
            <button
              key={k}
              className={k === status ? "active" : ""}
              onClick={() => {
                filter(k);
                set(0);
              }}
            >
              {names[k] || "Tất cả"}
            </button>
          ))}
        </div>
        {data ? (
          <>
            {data[0].items.map((d) => (
              <a
                className="line"
                key={d.document_id}
                href={"#doc/" + d.document_id}
              >
                <strong>{d.filename}</strong>
                <Badge value={d.status} />
                <ChevronRight />
              </a>
            ))}
            {!data[0].total && <Empty />}
            <Pager page={page} set={set} total={data[0].total} />
          </>
        ) : (
          loading
        )}
      </section>
    </>
  );
}
export function Labels() {
  const { sid, admin, personal, run } = useApp(),
    canEdit = personal || admin,
    [edit, open] = useState(null),
    [data, loading] = useData("/labels?label_set_id=" + sid);
  return (
    <>
      <Title
        title="Bộ nhãn"
        sub={
          personal
            ? "Bộ cá nhân · Chỉ bạn nhìn thấy và chỉnh sửa. Có thể khám phá nhãn, không chia sẻ huấn luyện."
            : "Bộ chung · Admin quản lý nhãn. Bạn có thể tạo bộ cá nhân riêng."
        }
      >
        <div className="actions">
          <button onClick={() => open({ set: true })}>Tạo bộ nhãn</button>
          {canEdit && (
            <button className="primary" onClick={() => open({})}>
              <Plus />
              Thêm nhãn
            </button>
          )}
        </div>
      </Title>
      <section className="card">
        {!data ? (
          loading
        ) : !data[0].length ? (
          <Empty>Chưa có nhãn trong bộ này</Empty>
        ) : (
          data[0].map((l) => (
            <div className="line" key={l.id}>
              <div className="grow">
                <strong>{l.name}</strong>
                <p>{l.description}</p>
              </div>
              <Badge value={l.is_active ? "active" : "archived"} />
              {canEdit && (
                <>
                  <button aria-label="Sửa" onClick={() => open(l)}>
                    <Pencil />
                  </button>
                  <button
                    onClick={() =>
                      run(
                        () =>
                          api("/labels/" + l.id, "PATCH", {
                            is_active: !l.is_active,
                          }),
                        l.is_active ? "Đã ẩn nhãn" : "Đã khôi phục nhãn",
                      )
                    }
                  >
                    {l.is_active ? "Ẩn nhãn" : "Khôi phục"}
                  </button>
                  {admin && !personal && (
                    <button
                      aria-label="Xóa"
                      onClick={() =>
                        confirm("Xóa nhãn " + l.name + "?") &&
                        run(
                          () => api("/labels/" + l.id, "DELETE"),
                          "Đã xóa nhãn",
                        )
                      }
                    >
                      <Trash2 />
                    </button>
                  )}
                </>
              )}
            </div>
          ))
        )}
      </section>
      {edit && (
        <Modal
          close={() => open(null)}
          title={edit.set ? "Tạo bộ nhãn" : edit.id ? "Sửa nhãn" : "Thêm nhãn"}
        >
          <Form
            submit={(v) =>
              run(async () => {
                const values = {
                  name: v.name.trim(),
                  description: v.description,
                };
                if (edit.set) {
                  const s = await post("/label-sets", {
                    ...values,
                    scope: v.scope || "personal",
                  });
                  sessionStorage.setItem("sid", s.id);
                  location.reload();
                } else {
                  values.is_active = !!v.enabled;
                  if (edit.id) await api("/labels/" + edit.id, "PATCH", values);
                  else await post("/labels", { ...values, label_set_id: sid });
                }
              })
            }
          >
            <Field
              label="Tên"
              name="name"
              maxLength={100}
              defaultValue={edit.name}
            />
            <Field
              label="Mô tả"
              name="description"
              required={false}
              defaultValue={edit.description}
            />
            {edit.set &&
              (admin ? (
                <label>
                  Phạm vi
                  <select name="scope">
                    <option value="personal">Cá nhân</option>
                    <option value="shared">Chung</option>
                  </select>
                </label>
              ) : (
                <p>Bộ cá nhân chỉ hiển thị với bạn.</p>
              ))}
            {!edit.set && (
              <Check name="enabled" defaultChecked={edit.is_active ?? true}>
                Cho phép gán nhãn
              </Check>
            )}
          </Form>
        </Modal>
      )}
    </>
  );
}
