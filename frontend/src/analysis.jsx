import { useState } from "react";
import { api, post, useApp, useData } from "./ui";

const titles = {
  document_type: "Loại văn bản",
  labels: "Nhãn đề xuất",
  amount: "Số tiền",
  currency: "Tiền tệ",
  expiry: "Ngày hết hạn",
};

function Fields({ fields, selected, toggle }) {
  return (
    <div className="stack">
      {Object.entries(fields).map(([key, value]) => (
        <div key={key}>
          <label className="suggestion">
            {toggle && value && (
              <input
                type="checkbox"
                checked={selected.includes(key)}
                onChange={() => toggle(key)}
              />
            )}
            {titles[key]}
          </label>
          {!value ? (
            <p>Không có dữ kiện</p>
          ) : (
            [value].flat().map((item, i) => (
              <div key={i}>
                <strong>{item.value}</strong>
                <p>
                  “{item.quote}” · Ký tự {item.start + 1}–{item.end}
                </p>
              </div>
            ))
          )}
        </div>
      ))}
    </div>
  );
}

export function Analysis({ root, text, local }) {
  const url = root + "/analysis";
  const { run, busy } = useApp();
  const [data, loading] = useData(url);
  const [range, select] = useState(null),
    [quote, preview] = useState(null),
    [draft, review] = useState(null),
    [selected, choose] = useState([]),
    [saved, save] = useState(null);
  if (!data) return loading;
  const { enabled, max_chars: limit } = data[0];
  const stored = saved || data[0].saved;
  function bindSelection(el) {
    if (!el) return;
    function update() {
      // Extraction normalizes newlines. API offsets count code points, not UTF-16 units.
      const offset = (n) => Array.from(el.value.slice(0, n)).length;
      const start = offset(el.selectionStart),
        end = offset(el.selectionEnd);
      select((prev) =>
        prev?.start === start && prev.end === end ? prev : { start, end },
      );
    }
    el.addEventListener("select", update);
    el.addEventListener("selectionchange", update);
    return () => {
      el.removeEventListener("select", update);
      el.removeEventListener("selectionchange", update);
    };
  }
  function reset() {
    select(null);
    preview(null);
    review(null);
    choose([]);
  }
  function toggle(key) {
    const keys = ["amount", "currency"].includes(key)
      ? ["amount", "currency"]
      : [key];
    choose(
      selected.includes(key)
        ? selected.filter((k) => !keys.includes(k))
        : [...selected, ...keys],
    );
  }
  return (
    <section className="discovery" aria-label="Phân tích tài liệu">
      <div className="row">
        <h3>Phân tích tài liệu</h3>
        <button onClick={local}>Gán nhãn cục bộ</button>
      </div>
      {!enabled && (
        <p>
          Phân tích bên ngoài đang tắt. Bạn vẫn có thể gán nhãn và dùng Khám phá
          ngay trên hệ thống.
        </p>
      )}
      {enabled && !draft && !quote && (
        <>
          <label>
            {" "}
            Bôi đen đoạn cần phân tích
            <textarea rows={9} readOnly value={text} ref={bindSelection} />
          </label>
          <p>
            Đã chọn {range ? range.end - range.start : 0}/{limit} ký tự. Xem
            trước chưa gửi dữ liệu ra bên ngoài.
          </p>
          <button
            disabled={
              busy ||
              !range ||
              range.end <= range.start ||
              range.end - range.start > limit
            }
            onClick={() =>
              run(
                async () => preview(await post(url + "/preview", range)),
                "",
                false,
              )
            }
          >
            Xem trước chi phí
          </button>
        </>
      )}
      {quote && (
        <>
          <strong>
            {quote.provider} · {quote.model_version}
          </strong>
          <p>
            Chi phí dự trù tối đa theo cấu hình{" "}
            {(quote.micro_usd / 1000000).toFixed(6)} USD. Báo giá có hiệu lực 5
            phút.
          </p>
          <div className="analysis-excerpt">{quote.excerpt}</div>
          <p>
            Chỉ gửi đoạn trên cho nhà cung cấp để phân tích. Kiểm tra thông tin
            nhạy cảm trước khi gửi. Thao tác này không bật chia sẻ huấn luyện.
          </p>
          <div className="actions">
            <button disabled={busy} onClick={reset}>
              Hủy
            </button>
            <button
              className="primary"
              disabled={busy}
              onClick={() =>
                run(
                  async () => {
                    const { token, start, end, expires, nonce } = quote;
                    try {
                      review(
                        await post(url, {
                          token,
                          start,
                          end,
                          expires,
                          nonce,
                          consent: true,
                        }),
                      );
                    } finally {
                      preview(null);
                      select(null);
                    }
                  },
                  "",
                  false,
                )
              }
            >
              Đồng ý gửi đoạn này
            </button>
          </div>
        </>
      )}
      {draft && (
        <>
          <h3>Kiểm tra trích dẫn trước khi lưu</h3>
          <p>
            Chọn các trường muốn lưu. Số tiền và tiền tệ đi cùng nhau. Lưu sẽ
            thay thế bản phân tích trước, không gán nhãn tự động.
          </p>
          <Fields
            fields={draft.result.fields}
            selected={selected}
            toggle={toggle}
          />
          <div className="actions">
            <button disabled={busy} onClick={reset}>
              Bỏ kết quả
            </button>
            <button
              className="primary"
              disabled={busy || !selected.length}
              onClick={() =>
                run(
                  async () => {
                    save(await api(url, "PUT", { ...draft, selected }));
                    reset();
                  },
                  "Đã lưu bản phân tích",
                  false,
                )
              }
            >
              Lưu trường đã chọn
            </button>
          </div>
        </>
      )}
      {stored && !draft && (
        <>
          <h3>Bản phân tích đã lưu</h3>
          <Fields fields={stored.fields} />
        </>
      )}
    </section>
  );
}
