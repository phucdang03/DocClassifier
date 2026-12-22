import { useState } from "react";
import { Sparkles } from "lucide-react";
import { api, post, useApp } from "./ui";

export function Discovery({ root, ann, unchanged }) {
  const { personal, sid, run, sets, busy } = useApp();
  const [result, setResult] = useState(null),
    [names, edit] = useState({}),
    [ids, select] = useState([]),
    [destination, setDestination] = useState(null),
    [group, rename] = useState("");
  const url = root + "/discovery/" + sid;
  const words = Object.values(names);
  const transferring = !personal && words.length > 0;
  const creating = transferring && !destination;
  function chooseTarget(id) {
    setDestination(id ? { id: Number(id) } : null);
    if (!id) return;
    run(
      async () => {
        const { version, revision } = await api(root + "/discovery/" + id);
        setDestination({ id: Number(id), version, revision });
      },
      "",
      false,
    );
  }
  function clear() {
    setResult(null);
    edit({});
    select([]);
    rename("");
    setDestination(null);
  }
  if (!result)
    return (
      <div className="discovery">
        <div>
          <strong>Gợi ý từ nội dung</strong>
          <p>Tìm cụm từ và nhãn phù hợp ngay cả khi chưa có mô hình.</p>
        </div>
        <button
          disabled={!unchanged}
          onClick={() => run(async () => setResult(await api(url)), "", false)}
        >
          <Sparkles />
          Khám phá
        </button>
        {!unchanged && <small>Lưu thay đổi thủ công trước khi khám phá.</small>}
      </div>
    );
  const matches = result.matches.filter(
    (m) => !ann.labels.some((l) => l.label_id === m.label_id),
  );
  const empty = !result.phrases.length && !matches.length;
  return (
    <section className="discovery stack" aria-label="Gợi ý từ nội dung">
      <div className="row">
        <h3>Gợi ý từ nội dung</h3>
        <button onClick={clear}>Bỏ qua tất cả</button>
      </div>
      {result.truncated && <p>Đang phân tích 24.000 ký tự đầu tiên.</p>}
      {empty && (
        <p>
          Chưa đủ bằng chứng để gợi ý nhãn mới. Bạn vẫn có thể gán thủ công.
        </p>
      )}
      {!!matches.length && (
        <>
          <strong>Nhãn có sẵn · TF-IDF</strong>
          {matches.map((m) => (
            <div key={m.label_id}>
              <label className="suggestion">
                <input
                  type="checkbox"
                  disabled={transferring}
                  checked={ids.includes(m.label_id)}
                  onChange={(e) =>
                    select(
                      e.target.checked
                        ? [...ids, m.label_id]
                        : ids.filter((id) => id !== m.label_id),
                    )
                  }
                />
                {m.name}
              </label>
              <p>“{m.excerpt}”</p>
            </div>
          ))}
        </>
      )}
      {!!result.phrases.length && (
        <>
          <strong>Cụm từ trong tài liệu</strong>
          <p>
            Chọn để sửa tên trước khi tạo nhãn cá nhân. Các mục bỏ trống sẽ
            không được lưu.
          </p>
          {result.phrases.map((m, i) => (
            <div key={i}>
              <label className="suggestion">
                <input
                  type="checkbox"
                  disabled={!personal && !!ids.length}
                  checked={i in names}
                  onChange={(e) => {
                    const next = { ...names };
                    if (e.target.checked) next[i] = m.name;
                    else delete next[i];
                    edit(next);
                  }}
                />
                {m.name}
              </label>
              <p>“{m.excerpt}”</p>
              {i in names && (
                <input
                  aria-label={"Tên nhãn " + (i + 1)}
                  maxLength={100}
                  value={names[i]}
                  onChange={(e) => edit({ ...names, [i]: e.target.value })}
                />
              )}
            </div>
          ))}
          {!personal && (
            <p>
              Chọn nhãn có sẵn trong bộ chung hoặc lưu cụm từ vào bộ cá nhân.
            </p>
          )}
          {transferring && (
            <label>
              Lưu vào bộ cá nhân
              <select
                disabled={busy}
                value={destination?.id ?? ""}
                onChange={(e) => chooseTarget(e.target.value)}
              >
                <option value="">Tạo bộ mới</option>
                {sets
                  .filter((s) => s.scope === "personal")
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
              </select>
            </label>
          )}
          {creating && (
            <label>
              Tên bộ cá nhân mới
              <input
                maxLength={100}
                value={group}
                onChange={(e) => rename(e.target.value)}
              />
            </label>
          )}
        </>
      )}
      {!empty && (
        <>
          <button
            className="primary"
            disabled={
              busy ||
              (transferring && destination && !destination.version) ||
              !unchanged ||
              !(ids.length + words.length) ||
              words.some((x) => !x.trim()) ||
              (creating && !group.trim())
            }
            onClick={() =>
              run(async () => {
                const saved = await post(url, {
                  version: result.version,
                  expected_revision: ann.revision,
                  label_ids: ids,
                  names: words,
                  destination: transferring ? destination : null,
                  new_set: creating ? group : null,
                });
                if (saved.label_set_id !== sid) {
                  sessionStorage.setItem("sid", saved.label_set_id);
                  location.reload();
                }
              }, "Đã lưu nhãn đã chọn")
            }
          >
            {creating ? "Tạo bộ và lưu nhãn" : "Lưu gợi ý đã chọn"} (
            {ids.length + words.length})
          </button>
          {!unchanged && (
            <p>Hãy hoàn tất thay đổi thủ công rồi khám phá lại.</p>
          )}
        </>
      )}
    </section>
  );
}
