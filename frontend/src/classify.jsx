import { useState, useEffect } from "react";
import { ArrowLeft, Sparkles, Trash2 } from "lucide-react";
import {
  api,
  post,
  useApp,
  useData,
  Title,
  Badge,
  Empty,
  Form,
  date,
  pct,
  names,
  Pager,
} from "./ui";
function Scores({ result }) {
  if (result.no_features)
    return <Empty>Không có từ phù hợp trong từ vựng của mô hình.</Empty>;
  return (
    <>
      <p>
        Mô hình #{result.model_version_id} · Phiên bản {result.model_version} ·{" "}
        {result.predicted_label_ids.length} nhãn được chọn
      </p>
      {result.scores.map((s) => (
        <div key={s.label_id} className="score">
          <strong>{s.name}</strong>
          <span>Ngưỡng {pct(s.threshold)}</span>
          <b>{pct(s.probability)}</b>
          <div>
            <i
              style={{
                width: s.probability * 100 + "%",
                background: s.selected ? "#6554e9" : "#bbc0d4",
              }}
            />
          </div>
          {s.selected && <span className="tag">Đã chọn</span>}
        </div>
      ))}
    </>
  );
}
export function Preview() {
  const { sid, run } = useApp(),
    [result, set] = useState(null);
  return (
    <>
      <Title
        title="Phân loại AI"
        sub="Thử văn bản với mô hình đang dùng. Kết quả này không lưu vào lịch sử."
      />
      <div className="split">
        <section className="card">
          <Form
            label="Phân loại"
            submit={(v) =>
              run(
                async () => {
                  set(null);
                  set(
                    await post("/predictions/preview", {
                      ...v,
                      label_set_id: sid,
                    }),
                  );
                },
                "Đã phân loại",
                false,
              )
            }
          >
            <label>
              Văn bản
              <textarea
                name="text"
                required
                rows={14}
                onChange={() => set(null)}
                placeholder="Nhập hoặc dán văn bản tại đây…"
              />
            </label>
          </Form>
        </section>
        <section className="card">
          <h2>Kết quả dự đoán</h2>
          {result ? (
            <Scores result={result} />
          ) : (
            <Empty>Kết quả sẽ hiển thị tại đây</Empty>
          )}
        </section>
      </div>
    </>
  );
}
function Choices({ labels, ids, set }) {
  return (
    <div className="choices">
      {labels
        .filter((l) => l.is_active || ids.includes(l.id))
        .map((l) => (
          <label className="check" key={l.id}>
            <input
              type="checkbox"
              checked={ids.includes(l.id)}
              onChange={(e) =>
                set(
                  e.target.checked
                    ? [...ids, l.id]
                    : ids.filter((id) => id !== l.id),
                )
              }
            />
            {l.name}
            {!l.is_active ? " (đã tắt)" : ""}
          </label>
        ))}
      {!labels.length && <p>Bộ nhãn trống</p>}
    </div>
  );
}
function Feedback({ url, pred, ann, labels }) {
  const { run } = useApp(),
    [ids, set] = useState(pred.predicted_label_ids),
    [data, loading] = useData(url + "/feedback");
  const accept =
    !pred.no_features &&
    ids.length === pred.predicted_label_ids.length &&
    ids.every((id) => pred.predicted_label_ids.includes(id));
  return (
    <div className="stack">
      <Scores result={pred} />
      {!["approved", "completed"].includes(ann.status) && (
        <Form
          label={accept ? "Xác nhận và gửi duyệt" : "Gửi nhãn đã sửa để duyệt"}
          submit={({ note }) => {
            if (confirm("Thay thế nhãn của bộ hiện tại và gửi duyệt?"))
              run(async () => {
                await post(url + "/feedback", {
                  decision: accept ? "accept" : "correct",
                  ...(!accept && { label_ids: ids }),
                  expected_revision: ann.revision,
                  confirm_empty: !ids.length,
                  note: note.trim() || null,
                });
                location.hash = "doc/" + pred.document_id;
              }, "Đã gửi phản hồi");
          }}
        >
          <h3>Phản hồi cho AI</h3>
          <Choices {...{ labels, ids, set }} />
          {!ids.length && (
            <label className="check">
              <input required type="checkbox" />
              Tôi xác nhận không có nhãn phù hợp
            </label>
          )}
          <input name="note" placeholder="Ghi chú phản hồi" maxLength={2000} />
        </Form>
      )}
      {!data
        ? loading
        : data[0].map((f) => (
            <div className="note" key={f.revision}>
              {date(f.occurred_at)} ·{" "}
              {f.decision === "accept" ? "Xác nhận" : "Đã sửa"} ·{" "}
              {names[f.status]}
              <p>
                {f.note} {f.review_note}
              </p>
            </div>
          ))}
    </div>
  );
}
function Predictions({ root, ann, labels }) {
  const { sid, run } = useApp(),
    [page, set] = useState(0),
    [data, loading] = useData(
      root + "/predictions?label_set_id=" + sid + "&limit=1&offset=" + page,
    );
  const p = data?.[0][0];
  return (
    <div className="stack">
      <button
        className="primary"
        onClick={() =>
          run(async () => {
            await post(root + "/predictions", { label_set_id: sid });
            location.hash = "doc/" + root.split("/").pop() + "/ai";
          }, "Đã lưu dự đoán")
        }
      >
        <Sparkles />
        Dự đoán và lưu
      </button>
      {!data ? (
        loading
      ) : (
        <>
          <div className="row">
            <button disabled={!page} onClick={() => set(page - 1)}>
              Mới hơn
            </button>
            <button disabled={!p} onClick={() => set(page + 1)}>
              Cũ hơn
            </button>
          </div>
          {p ? (
            <>
              <h3>
                #{p.id} · {date(p.created_at)}
              </h3>
              <Feedback
                key={p.id}
                url={root + "/predictions/" + p.id}
                pred={p}
                ann={ann}
                labels={labels}
              />
            </>
          ) : (
            <Empty>Không có dự đoán</Empty>
          )}
        </>
      )}
    </div>
  );
}
function Annotation({ ann, labels, root, path }) {
  const { admin, sid, run, me } = useApp(),
    [ids, set] = useState(ann.labels.map((l) => l.label_id)),
    [note, write] = useState("");
  const locked = ["approved", "completed"].includes(ann.status);
  const unchanged =
    ids.length === ann.labels.length &&
    ann.labels.every((l) => ids.includes(l.label_id));
  const canReview =
    admin &&
    ann.status === "completed" &&
    ![
      ann.completed_by,
      ann.annotated_by,
      ...ann.labels.map((l) => l.labeled_by),
    ].includes(me.id);
  function act(action, extra = {}) {
    run(() =>
      post(path + "/" + action, { expected_revision: ann.revision, ...extra }),
    );
  }
  return (
    <div className="stack">
      <div className="row">
        <Badge value={ann.status} />
        <span>Lần sửa {ann.revision}</span>
      </div>
      {ann.review_note && <div className="note">{ann.review_note}</div>}
      {locked ? (
        <div>
          {ann.labels.map((l) => (
            <span className="tag" key={l.label_id}>
              {l.name}
            </span>
          ))}
          {!ann.labels.length && "Đã xác nhận không có nhãn"}
        </div>
      ) : (
        <>
          <Choices {...{ labels, ids, set }} />
          <div className="actions">
            <button
              disabled={unchanged}
              onClick={() =>
                run(
                  () =>
                    api(root + "/labels?label_set_id=" + sid, "PUT", {
                      label_ids: ids,
                      expected_revision: ann.revision,
                    }),
                  "Đã lưu nhãn",
                )
              }
            >
              Lưu nhãn
            </button>
            <button
              className="primary"
              disabled={!unchanged}
              onClick={() => {
                if (
                  ids.length ||
                  confirm("Xác nhận tài liệu không có nhãn phù hợp?")
                )
                  act("submit", { confirm_empty: !ids.length });
              }}
            >
              Gửi duyệt
            </button>
          </div>
          {!unchanged && <p>Lưu thay đổi trước khi gửi duyệt.</p>}
        </>
      )}
      {locked && admin && (
        <>
          <textarea
            placeholder="Ghi chú hoặc lý do trả lại, mở lại"
            value={note}
            maxLength={2000}
            onChange={(e) => write(e.target.value)}
          />
          <div className="actions">
            {canReview && (
              <>
                <button
                  className="primary"
                  onClick={() =>
                    act("review", { decision: "approve", note: note || null })
                  }
                >
                  Phê duyệt
                </button>
                <button
                  disabled={!note.trim()}
                  onClick={() => act("review", { decision: "reject", note })}
                >
                  Trả lại
                </button>
              </>
            )}
            <button
              disabled={!note.trim()}
              onClick={() => act("reopen", { note })}
            >
              Mở lại
            </button>
          </div>
        </>
      )}
    </div>
  );
}
function History({ path }) {
  const [page, set] = useState(0),
    [data, loading] = useData(path + "/history?limit=12&offset=" + page * 12);
  if (!data) return loading;
  return (
    <>
      {!data[0].total && <Empty />}
      {data[0].items.map((e) => (
        <div className="note" key={e.revision}>
          <b>
            #{e.revision} · {names[e.action] || e.action}
          </b>{" "}
          · {date(e.occurred_at)}
          {e.prediction_id && <p>Dự đoán #{e.prediction_id}</p>}
          <p>{e.labels.map((l) => l.name).join(", ")}</p>
          {e.note}
        </div>
      ))}
      <Pager page={page} set={set} total={data[0].total} />
    </>
  );
}
function Extracted({ root }) {
  const { sid } = useApp(),
    path = root + "/annotations/" + sid,
    [tab, change] = useState(location.hash.endsWith("/ai") ? 1 : 0);
  const [data, loading] = useData(
    root + "/content",
    path,
    "/labels?label_set_id=" + sid,
  );
  if (!data) return loading;
  const [content, ann, labels] = data;
  return (
    <div className="split">
      <section className="card">
        <h2>Nội dung trích xuất</h2>
        <article>{content.text}</article>
      </section>
      <section className="card">
        <div className="tabs">
          {["Gán nhãn", "Dự đoán AI", "Lịch sử"].map((s, i) => (
            <button
              key={s}
              className={tab === i ? "active" : ""}
              onClick={() => change(i)}
            >
              {s}
            </button>
          ))}
        </div>
        <div hidden={tab !== 0}>
          <Annotation {...{ ann, labels, root, path }} />
        </div>
        {tab === 1 && <Predictions {...{ ann, labels, root }} />}
        {tab === 2 && <History path={path} />}
      </section>
    </div>
  );
}
export function DocumentView({ id }) {
  const { me, admin, run, reload } = useApp(),
    root = "/documents/" + id,
    [data, loading] = useData(root),
    doc = data?.[0],
    waiting = ["uploaded", "extracting"].includes(doc?.status);
  useEffect(() => {
    if (waiting) {
      const timer = setTimeout(reload, 2000);
      return () => clearTimeout(timer);
    }
  }, [waiting]);
  if (!data) return loading;
  const manage = admin || me.id === doc.owner_id;
  return (
    <>
      <a className="link" href="#docs">
        <ArrowLeft />
        Tài liệu
      </a>
      <Title
        title={doc.filename}
        sub={
          date(doc.created_at) + " · " + Math.ceil(doc.file_size / 1024) + " KB"
        }
      >
        <div className="actions">
          <Badge value={doc.status} />
          {manage && (
            <button
              aria-label="Xóa tài liệu"
              onClick={() =>
                confirm("Xóa tài liệu và lịch sử của tài liệu?") &&
                run(async () => {
                  await api(root, "DELETE");
                  location.hash = "docs";
                }, "Đã xóa")
              }
            >
              <Trash2 />
            </button>
          )}
        </div>
      </Title>
      {doc.status === "extracted" ? (
        <Extracted root={root} />
      ) : (
        <section className="card">
          <p>{doc.error_message || "Đang chờ trích xuất…"}</p>
          {manage && !waiting && (
            <button onClick={() => run(() => post(root + "/reextract"))}>
              Trích xuất lại
            </button>
          )}
        </section>
      )}
    </>
  );
}
