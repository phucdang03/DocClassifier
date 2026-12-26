import { Answers } from "./answers";
import { Analysis } from "./analysis";
import { Correction } from "./jobs";
import { Original } from "./lifecycle";
import { Discovery } from "./discovery";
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
  Modal,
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
      <Form
        label="Lưu nhãn vào kho riêng"
        submit={({ note }) =>
          run(async () => {
            await post(url + "/feedback", {
              share_for_training: false,
              decision: accept ? "accept" : "correct",
              ...(!accept && { label_ids: ids }),
              expected_revision: ann.revision,
              confirm_empty: !ids.length,
              note: note.trim() || null,
            });
            location.hash = "doc/" + pred.document_id;
          }, "Đã lưu nhãn riêng")
        }
      >
        <h3>Chọn nhãn để lưu</h3>
        <p>
          Bạn có thể chỉnh sửa các đề xuất. Khi lưu, danh sách này sẽ thay thế
          nhãn cá nhân trong bộ hiện tại.
        </p>
        <Choices {...{ labels, ids, set }} />
        {!ids.length && (
          <label className="check">
            <input required type="checkbox" />
            Tôi xác nhận không có nhãn phù hợp
          </label>
        )}
        <input
          name="note"
          placeholder="Ghi chú riêng (tùy chọn)"
          maxLength={2000}
        />
      </Form>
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
  const { sid, personal, run } = useApp(),
    [ids, set] = useState(ann.labels.map((l) => l.label_id)),
    [dialog, show] = useState(null);
  const grant = ann.contribution;
  const unchanged =
    ids.length === ann.labels.length &&
    ann.labels.every((l) => ids.includes(l.label_id));
  function act(action, extra, message) {
    run(
      () =>
        post(path + "/" + action, {
          expected_revision: ann.revision,
          ...extra,
        }),
      message,
    );
  }
  return (
    <div className="stack">
      <div className="row">
        <h3>Nhãn cá nhân</h3>
        <span>Lần sửa {ann.revision}</span>
      </div>
      <Discovery {...{ ann, root, unchanged }} />
      <Choices {...{ labels, ids, set }} />
      <div className="actions">
        <button
          className="primary"
          disabled={unchanged}
          onClick={() =>
            run(
              () =>
                api(root + "/labels?label_set_id=" + sid, "PUT", {
                  label_ids: ids,
                  expected_revision: ann.revision,
                }),
              "Đã lưu nhãn riêng",
            )
          }
        >
          Lưu nhãn
        </button>
      </div>
      {!personal && (
        <section className="sharing stack" aria-label="Đóng góp huấn luyện">
          <div className="row">
            <h3>Đóng góp huấn luyện</h3>
            {grant ? <Badge value={grant.status} /> : <span>Tùy chọn</span>}
          </div>
          {grant ? (
            <>
              <strong>Bản gửi lần {grant.revision}</strong>
              <div>
                {grant.labels.length
                  ? grant.labels.map((name) => (
                      <span className="tag" key={name}>
                        {name}
                      </span>
                    ))
                  : "Không có nhãn phù hợp"}
              </div>
              <p>
                Chỉnh sửa nhãn cá nhân sẽ giữ nguyên bản gửi này. Muốn gửi bản
                khác, hãy rút quyền trước.
              </p>
            </>
          ) : (
            <>
              {ann.review_note && <div className="note">{ann.review_note}</div>}
              <p>
                Chỉ chia sẻ khi bạn đồng ý cho Admin đọc văn bản và nhãn để
                duyệt, xuất và huấn luyện.
              </p>
              {!unchanged && <p>Lưu thay đổi trước khi chia sẻ.</p>}
              <button disabled={!unchanged} onClick={() => show("submit")}>
                Chia sẻ để huấn luyện
              </button>
            </>
          )}
          {ann.can_withdraw && (
            <>
              {!grant && (
                <p>Bản gửi cũ có thể vẫn nằm trong tập dữ liệu đã tạo.</p>
              )}
              <button
                className="danger"
                disabled={!unchanged}
                onClick={() => show("withdraw")}
              >
                Rút quyền huấn luyện
              </button>
              {!unchanged && grant && <p>Lưu thay đổi trước khi rút quyền.</p>}
            </>
          )}
        </section>
      )}
      {dialog === "submit" && (
        <Modal title="Chia sẻ bản hiện tại" close={() => show(null)}>
          <Form
            label="Đồng ý và gửi duyệt"
            submit={() =>
              act(
                "submit",
                { share_for_training: true, confirm_empty: !ids.length },
                "Đã gửi bản chia sẻ",
              )
            }
          >
            <p>
              Admin sẽ xem toàn bộ văn bản trích xuất và nhãn của bộ này. Hãy
              kiểm tra thông tin nhạy cảm trong văn bản trước khi gửi.
            </p>
            <div className="note">
              {ann.labels.map((l) => l.name).join(", ") ||
                "Không có nhãn phù hợp"}
            </div>
            <p>
              Sau khi được duyệt, mẫu có thể được xuất và huấn luyện. Bạn có thể
              rút quyền nhưng không thể thu hồi tệp đã xuất ra ngoài.
            </p>
            {!ids.length && (
              <label className="check">
                <input type="checkbox" required />
                Tôi xác nhận không có nhãn phù hợp
              </label>
            )}
          </Form>
        </Modal>
      )}
      {dialog === "withdraw" && (
        <Modal title="Rút quyền huấn luyện" close={() => show(null)}>
          <Form
            label="Xác nhận rút quyền"
            danger
            submit={() => act("withdraw", {}, "Đã rút quyền huấn luyện")}
          >
            <p>
              Rút quyền cho mọi lần gửi của tài liệu trong bộ nhãn này. Hệ thống
              sẽ ngừng sử dụng các tập dữ liệu và mô hình liên quan.
            </p>
            <p>
              Nhãn cá nhân và lịch sử vẫn được giữ. Các tệp đã xuất ra ngoài vẫn
              còn ở nơi nhận.
            </p>
          </Form>
        </Modal>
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
  const { sid, personal } = useApp(),
    path = root + "/annotations/" + sid,
    [tab, change] = useState(
      !personal && location.hash.endsWith("/ai") ? 1 : 0,
    );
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
        {content.metadata?.ocr_pages?.length > 0 && (
          <Correction root={root} content={content} />
        )}
        <article>{content.text}</article>
      </section>
      <section className="card">
        <div className="tabs">
          {["Gán nhãn", "Dự đoán AI", "Lịch sử", "Phân tích", "Hỏi đáp"].map(
            (s, i) => (
              <button
                key={s}
                disabled={personal && i === 1}
                title={
                  personal && i === 1
                    ? "Bộ cá nhân hỗ trợ Khám phá và gán thủ công"
                    : undefined
                }
                className={tab === i ? "active" : ""}
                onClick={() => change(i)}
              >
                {s}
              </button>
            ),
          )}
        </div>
        <div hidden={tab !== 0}>
          <Annotation {...{ ann, labels, root, path }} />
        </div>
        {tab === 1 && <Predictions {...{ ann, labels, root }} />}
        {tab === 2 && <History path={path} />}
        {tab === 4 && <Answers documentId={Number(root.split("/").pop())} />}
        {tab === 3 && (
          <Analysis root={root} text={content.text} local={() => change(0)} />
        )}
      </section>
    </div>
  );
}
export function DocumentView({ id }) {
  const { me, run, reload } = useApp(),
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
  const manage = me.id === doc.owner_id;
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
          <Original doc={doc} /> <Badge value={doc.status} />
          {manage && (
            <button
              aria-label="Chuyển vào thùng rác"
              title="Chuyển vào thùng rác"
              onClick={() =>
                confirm(
                  "Chuyển vào thùng rác? Bạn có thể khôi phục. Các bản đã chia sẻ vẫn được giữ. Thao tác này không rút quyền huấn luyện.",
                ) &&
                run(async () => {
                  await api(root, "DELETE");
                  location.hash = "docs";
                }, "Đã chuyển vào thùng rác")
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
          {manage && waiting && (
            <button
              onClick={() => run(() => post(root + "/cancel"), "Đã hủy tác vụ")}
            >
              Hủy trích xuất
            </button>
          )}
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
