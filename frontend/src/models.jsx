import { useState } from "react";
import { Plus, Download, ChevronRight } from "lucide-react";
import {
  api,
  post,
  useApp,
  useData,
  Title,
  Badge,
  Empty,
  Pager,
  Form,
  Modal,
  Field,
  Check,
  pct,
  date,
  names,
} from "./ui";
function Training({ url, retrain = false, close }) {
  const { run } = useApp();
  return (
    <Modal
      close={close}
      title={retrain ? "Huấn luyện lại" : "Huấn luyện mô hình"}
    >
      <Form
        label="Bắt đầu huấn luyện"
        submit={(v) =>
          run(async () => {
            const config = {
              threshold: +v.threshold,
              c: +v.c,
              max_features: +v.max_features,
              ngram_max: +v.ngram_max,
              balanced: !!v.balanced,
            };
            let job = await post(
              url + "/jobs",
              retrain ? { include_empty: !!v.empty } : config,
            );
            const deadline = Date.now() + 60000;
            while (["running", "queued"].includes(job.state)) {
              if (Date.now() >= deadline)
                throw Error(
                  "Tác vụ #" +
                    job.id +
                    " tiếp tục chạy nền. Kiểm tra lại danh sách mô hình sau.",
                );
              await new Promise((resolve) => setTimeout(resolve, 1000));
              job = await api("/training-jobs/" + job.id);
            }
            if (job.state !== "done")
              throw Error(job.error || "Không hoàn tất huấn luyện");
            location.hash = "models";
          }, "Đã tạo mô hình ứng viên")
        }
      >
        {retrain ? (
          <>
            <p>
              Tạo phiên bản dữ liệu mới từ nhãn đã duyệt và dùng lại cấu hình mô
              hình này. Cần có phản hồi đã duyệt trong tập huấn luyện.
            </p>
            <Check name="empty">Bao gồm mẫu rỗng đã xác nhận</Check>
          </>
        ) : (
          <>
            <Field
              label="Ngưỡng dự đoán"
              name="threshold"
              type="number"
              min=".01"
              max=".99"
              step=".01"
              defaultValue=".5"
            />
            <Field
              label="Hệ số C"
              name="c"
              type="number"
              min=".001"
              max="1000"
              step="any"
              defaultValue="1"
            />
            <Field
              label="Số đặc trưng tối đa"
              name="max_features"
              type="number"
              min="1"
              max="100000"
              defaultValue="30000"
            />
            <Field
              label="Độ dài cụm từ tối đa"
              name="ngram_max"
              type="number"
              min="1"
              max="2"
              defaultValue="2"
            />
            <Check name="balanced" defaultChecked>
              Cân bằng trọng số
            </Check>
          </>
        )}
        <p>
          Đợi yêu cầu hoàn tất trước khi rời trang. Mô hình mới cần được kích
          hoạt riêng.
        </p>
      </Form>
    </Modal>
  );
}
function Version({ url }) {
  const { run, admin } = useApp(),
    [train, show] = useState(false),
    [page, set] = useState(0),
    [data, loading] = useData(url, url + "/items?limit=5&offset=" + page * 5);
  if (!data) return loading;
  const [s, items] = data,
    frozen = s.version.status === "frozen";
  async function download() {
    const blob = await api(url + "/export", "GET", null, true);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "dataset-" + s.version.id + ".jsonl";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }
  return (
    <div className="stack">
      <div className="row">
        <h3>
          {s.total} mẫu · {s.empty} mẫu rỗng
        </h3>
        <Badge value={s.version.status} />
      </div>
      <div className="actions">
        {Object.entries(s.splits).map(([k, n]) => (
          <span key={k} className="tag">
            {k} · {n}
          </span>
        ))}
      </div>
      <details>
        <summary>Phân bố nhãn</summary>
        {s.labels.map((l) => (
          <div className="line" key={l.label_id}>
            <strong>{l.name}</strong>
            {l.count}
          </div>
        ))}
      </details>
      <div className="actions">
        {frozen ? (
          <>
            <button onClick={() => run(download, "Đã tải dữ liệu", false)}>
              <Download />
              JSONL
            </button>
            {admin && (
              <button className="primary" onClick={() => show(true)}>
                Huấn luyện
              </button>
            )}
          </>
        ) : (
          admin && (
            <>
              <button
                className="primary"
                onClick={() =>
                  confirm("Khóa vĩnh viễn phiên bản này?") &&
                  run(() => post(url + "/freeze"), "Đã khóa phiên bản")
                }
              >
                Khóa phiên bản
              </button>
              <button
                onClick={() =>
                  confirm("Xóa phiên bản nháp này?") &&
                  run(() => api(url, "DELETE"), "Đã xóa nháp")
                }
              >
                Xóa nháp
              </button>
            </>
          )
        )}
      </div>
      {train && <Training url={url + "/train"} close={() => show(false)} />}
      {items.map((item) => (
        <details key={item.document_id}>
          <summary>
            #{item.document_id} · {item.split} ·{" "}
            {item.labels.map((l) => l.name).join(", ") || "Không nhãn"}
          </summary>
          <article>{item.text}</article>
        </details>
      ))}
      <Pager {...{ page, set, total: s.total, size: 5 }} />
    </div>
  );
}
function Versions({ dataset }) {
  const { run, admin } = useApp(),
    [open, show] = useState(false),
    [selected, choose] = useState(),
    [page, set] = useState(0),
    url = "/datasets/" + dataset.id + "/versions",
    [data, loading] = useData(url + "?limit=12&offset=" + page * 12);
  if (!data) return loading;
  const current = data[0].find((v) => v.id === selected) || data[0][0];
  return (
    <section className="card">
      <div className="row">
        <h2>{dataset.name}</h2>
        {admin && <button onClick={() => show(true)}>Tạo phiên bản</button>}
      </div>
      {current ? (
        <>
          <select
            aria-label="Phiên bản dữ liệu"
            value={current.id}
            onChange={(e) => choose(+e.target.value)}
          >
            {data[0].map((v) => (
              <option value={v.id} key={v.id}>
                Phiên bản {v.version} ·{" "}
                {v.withdrawal_affected ? "Đã rút quyền" : names[v.status]}
              </option>
            ))}
          </select>
          <Pager {...{ page, set, count: data[0].length }} />
          {current.withdrawal_affected ? (
            <div className="note" role="status">
              Chủ kho đã rút quyền sử dụng một mẫu trong phiên bản này. Hãy tạo
              phiên bản mới để tiếp tục huấn luyện.
            </div>
          ) : (
            <Version key={current.id} url={url + "/" + current.version} />
          )}
        </>
      ) : (
        <>
          <Empty>Chưa có phiên bản trên trang này</Empty>
          <Pager {...{ page, set, count: 0 }} />
        </>
      )}
      {open && (
        <Modal title="Tạo phiên bản từ nhãn đã duyệt" close={() => show(false)}>
          <Form
            label="Tạo bản nháp"
            submit={(v) =>
              run(() =>
                post(url, {
                  seed: +v.seed,
                  validation_percent: +v.validation,
                  test_percent: +v.test,
                  include_empty: !!v.empty,
                }),
              )
            }
          >
            <Field
              name="seed"
              label="Seed"
              type="number"
              defaultValue="42"
              min="0"
            />
            <Field
              name="validation"
              label="Validation (%)"
              type="number"
              defaultValue="10"
              min="0"
              max="99"
            />
            <Field
              name="test"
              label="Test (%)"
              type="number"
              defaultValue="10"
              min="0"
              max="99"
            />
            <Check name="empty">Bao gồm mẫu rỗng đã xác nhận</Check>
          </Form>
        </Modal>
      )}
    </section>
  );
}
export function Datasets({ id }) {
  const { sid, admin, run } = useApp(),
    [open, show] = useState(false),
    [page, set] = useState(Number(location.hash.split("/")[2]) || 0),
    [data, loading] = useData(
      "/datasets?label_set_id=" + sid + "&limit=12&offset=" + page * 12,
    );
  const current = data?.[0].find((d) => d.id === id) || data?.[0][0];
  return (
    <>
      <Title
        title="Tập dữ liệu"
        sub="Tạo phiên bản, kiểm tra mẫu và huấn luyện mô hình."
      >
        {admin && (
          <button className="primary" onClick={() => show(true)}>
            <Plus />
            Tạo tập dữ liệu
          </button>
        )}
      </Title>
      {!data ? (
        loading
      ) : (
        <div className="split narrow">
          <section className="card">
            {data[0].map((d) => (
              <button
                key={d.id}
                className={"line " + (d === current ? "active" : "")}
                onClick={() =>
                  (location.hash = "datasets/" + d.id + "/" + page)
                }
              >
                <strong>{d.name}</strong>
                <ChevronRight />
              </button>
            ))}
            {!current && <Empty />}
            <Pager {...{ page, set, count: data[0].length }} />
          </section>
          {current && <Versions key={current.id} dataset={current} />}
        </div>
      )}
      {open && (
        <Modal title="Tạo tập dữ liệu" close={() => show(false)}>
          <Form
            submit={(v) =>
              run(async () => {
                const d = await post("/datasets", { ...v, label_set_id: sid });
                location.hash = "datasets/" + d.id + "/0";
              })
            }
          >
            <Field name="name" maxLength={100} label="Tên tập dữ liệu" />
          </Form>
        </Modal>
      )}
    </>
  );
}
function Model({ model: m, url, state }) {
  const { admin, run } = useApp(),
    [action, set] = useState(""),
    path = "/models/" + m.id,
    operation =
      m.status === "active"
        ? "deactivate"
        : m.status === "archived"
          ? "rollback"
          : "activate";
  return (
    <section className="card stack">
      <div className="row">
        <h2>
          Phiên bản {m.version} · #{m.id}
        </h2>
        <Badge value={m.status} />
      </div>
      <p>
        {m.algorithm} · Dữ liệu #{m.dataset_version_id}
      </p>
      <div className="actions">
        <span className="tag">{m.metrics.train_samples} mẫu train</span>
        <span className="tag">Ngưỡng {pct(m.config.threshold)}</span>
      </div>
      {m.config.retraining && (
        <p>
          Huấn luyện từ #{m.config.retraining.parent_model_id} ·{" "}
          {m.config.retraining.feedback_count} phản hồi
        </p>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Tập</th>
              <th>Mẫu</th>
              <th>F1 micro</th>
              <th>F1 macro</th>
              <th>Khớp toàn bộ</th>
            </tr>
          </thead>
          <tbody>
            {["validation", "test"].map((k) => {
              const t = m.metrics[k];
              return (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{t?.samples || 0}</td>
                  <td>{pct(t?.f1_micro)}</td>
                  <td>{pct(t?.f1_macro)}</td>
                  <td>{pct(t?.exact_match)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <details>
        <summary>Cấu hình và chỉ số từng nhãn</summary>
        <pre>
          {JSON.stringify({ config: m.config, metrics: m.metrics }, null, 2)}
        </pre>
      </details>
      <div className="actions">
        <button
          onClick={() =>
            run(() => post(path + "/verify"), "Tệp mô hình hợp lệ", false)
          }
        >
          Kiểm tra tệp
        </button>
        {admin && (
          <>
            <button onClick={() => set("train")}>Huấn luyện lại</button>
            <button className="primary" onClick={() => set(operation)}>
              {names[operation]}
            </button>
          </>
        )}
      </div>
      {action === "train" ? (
        <Training retrain url={path + "/retrain"} close={() => set("")} />
      ) : (
        action && (
          <Modal
            title={names[action] + " mô hình #" + m.id}
            close={() => set("")}
          >
            <Form
              label={names[action]}
              submit={(v) =>
                run(() =>
                  post(url + "/" + operation, {
                    note: v.note,
                    expected_revision: state.revision,
                    ...(operation !== "deactivate" && { model_id: m.id }),
                  }),
                )
              }
            >
              <p>
                Đang dùng{" "}
                {state.active_id ? "#" + state.active_id : "chưa có mô hình"}.
                Thay đổi áp dụng cho toàn bộ bộ nhãn.
              </p>
              <Field label="Lý do" name="note" maxLength={500} />
            </Form>
          </Modal>
        )
      )}
    </section>
  );
}
export function Models() {
  const { sid, run } = useApp(),
    [selected, choose] = useState(),
    [page, set] = useState(0),
    [status, filter] = useState(""),
    url = "/label-sets/" + sid + "/deployment";
  const [data, loading] = useData(
    "/models?label_set_id=" +
      sid +
      "&limit=12&offset=" +
      page * 12 +
      (status ? "&status=" + status : ""),
    url,
    url + "/history",
  );
  if (!data) return loading;
  const [models, state, events] = data,
    current = models.find((m) => m.id === selected) || models[0];
  return (
    <>
      <Title
        title="Mô hình"
        sub={
          state.withdrawal_affected
            ? "Tạm ngừng mô hình #" +
              state.active_id +
              " vì có mẫu bị rút quyền"
            : state.active_id
              ? "Đang sử dụng mô hình #" + state.active_id
              : "Chưa kích hoạt mô hình"
        }
      >
        {state.active_id && (
          <button
            onClick={() =>
              run(() => api(url + "/readiness"), "Mô hình sẵn sàng", false)
            }
          >
            Kiểm tra sẵn sàng
          </button>
        )}
      </Title>
      <div className="split narrow">
        <section className="card">
          <select
            aria-label="Lọc mô hình"
            value={status}
            onChange={(e) => {
              filter(e.target.value);
              set(0);
            }}
          >
            <option value="">Mọi trạng thái</option>
            {["candidate", "active", "archived"].map((k) => (
              <option key={k} value={k}>
                {names[k]}
              </option>
            ))}
          </select>
          {models.map((m) => (
            <button
              className={"line " + (current === m ? "active" : "")}
              key={m.id}
              onClick={() => choose(m.id)}
            >
              <strong>
                v{m.version} · #{m.id}
              </strong>
              <Badge value={m.status} />
            </button>
          ))}
          {!current && <Empty />}
          <Pager page={page} set={set} count={models.length} />
        </section>
        {current && (
          <Model key={current.id} model={current} url={url} state={state} />
        )}
      </div>
      <section className="card">
        <h2>Lịch sử triển khai gần đây</h2>
        {!events.length && <Empty />}
        {events.map((e) => (
          <div key={e.revision} className="line">
            <b>{names[e.action]}</b>
            <span>
              {e.previous_id || "—"} → {e.active_id || "—"}
            </span>
            <span className="grow">{e.note}</span>
            <span>{date(e.created_at)}</span>
          </div>
        ))}
      </section>
    </>
  );
}
