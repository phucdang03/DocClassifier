import { useState } from "react";
import { useData, useApp } from "./ui";
import { Plans } from "./plans";

export function Organization({ sid, revision, refresh, filter }) {
  const [response, loading] = useData(
    "/documents/organization/" + sid + "?v=" + revision,
  );
  const data = response?.[0];
  const [ids, choose] = useState([]);
  const [folder, rename] = useState("");
  const { busy } = useApp();
  const files = new Map(data?.documents.map((d) => [d.id, d]));
  const link = (id) => (
    <a className="link" href={"#doc/" + id}>
      #{id} · {files.get(id)?.filename}
    </a>
  );
  const q = data?.quality;
  return (
    <section className="card stack organizer" aria-label="Sắp xếp thông minh">
      <div className="row">
        <h2>Sắp xếp thông minh</h2>
        <button disabled={busy} onClick={refresh}>
          Phân tích lại
        </button>
      </div>
      {data ? (
        <>
          <h3>Thư mục thông minh</h3>
          <p>Chọn nhãn để lọc toàn bộ thư viện. Tệp gốc giữ nguyên vị trí.</p>
          <div className="actions">
            {data.folders.length
              ? data.folders.map((f) => (
                  <button key={f.id} onClick={() => filter(f.id)}>
                    {f.name} · {f.total}
                  </button>
                ))
              : "Gắn nhãn cho tài liệu để tạo thư mục thông minh."}
          </div>
          <h3>Nhóm theo nội dung</h3>
          <p>
            So sánh tối đa 6.000 ký tự đầu của {data.documents.length} tài liệu
            đã trích xuất{data.more ? " gần nhất" : ""}. Hãy mở tệp để kiểm tra
            trước khi chuyển.
          </p>
          {!data.groups.length && (
            <p>Chưa tìm thấy nhóm có nội dung tương tự.</p>
          )}
          {data.groups.map((group, i) => (
            <article className="discovery" key={group[0]}>
              <div className="row">
                <strong>
                  Nhóm {i + 1} · {group.length} tệp
                </strong>
                <button disabled={busy} onClick={() => choose(group)}>
                  Chọn nhóm {i + 1}
                </button>
              </div>
              {group.map((id) => (
                <div key={id}>
                  {link(id)} · {files.get(id).folder || "Gốc"}
                </div>
              ))}
            </article>
          ))}
          <details>
            <summary>Tài liệu có thể trùng ({data.pairs.length})</summary>
            <p>
              Tối đa 20 cặp. So sánh văn bản đã chuẩn hóa. Không tự động xóa
              tệp.
            </p>
            {data.pairs.map(({ ids: [a, b], exact, score }) => (
              <article key={a + "-" + b}>
                {link(a)} và {link(b)}
                <p>
                  {exact
                    ? "Trùng văn bản đã chuẩn hóa"
                    : "Gần giống · điểm tương đồng " + score.toFixed(3)}
                </p>
              </article>
            ))}
          </details>
          <details>
            <summary>Nhãn nên xem xét gộp ({data.similar.length})</summary>
            <p>
              Đối chiếu tên{data.more_labels ? " của 100 nhãn đầu" : ""} trong
              bộ đang chọn.{" "}
              {data.semantic
                ? "Có đối chiếu ngữ nghĩa bằng E5."
                : "Chỉ so sánh cách viết."}{" "}
              Tên gần giống có thể mang nghĩa khác nhau. Hệ thống chỉ đề xuất.
            </p>
            {data.similar.map(([a, b, reason], i) => (
              <p key={i}>
                {a} ↔ {b} · {reason}
              </p>
            ))}
          </details>
          <details>
            <summary>Phản hồi về dự đoán</summary>
            <p>
              {q.total
                ? "Bạn đã sửa nhãn trong " +
                  q.corrected +
                  "/" +
                  q.total +
                  " lần phản hồi gần nhất."
                : "Chưa có phản hồi cho dự đoán ML trong bộ nhãn này."}{" "}
              Chỉ tính tối đa 100 lần xác nhận hoặc sửa dự đoán, không tính thao
              tác gắn nhãn thủ công.
            </p>
            {q.changes.map(({ name, kind, count }, i) => (
              <p key={i}>
                {name} · {kind === "added" ? "Thêm" : "Bỏ"} {count} lần
              </p>
            ))}
          </details>
        </>
      ) : (
        loading
      )}
      <h3>Chuyển thư mục theo lô</h3>
      <Plans
        organize
        payload={
          ids.length && folder.trim()
            ? { document_ids: ids, folder: folder.trim(), label_set_id: sid }
            : null
        }
        onFinish={() => {
          choose([]);
          rename("");
          refresh();
        }}
      >
        <details>
          <summary>Chọn tệp để chuyển ({ids.length}/10)</summary>
          {data?.documents.map((d) => (
            <label key={d.id} className="check">
              <input
                type="checkbox"
                checked={ids.includes(d.id)}
                disabled={!ids.includes(d.id) && ids.length >= 10}
                onChange={(e) =>
                  choose(
                    e.target.checked
                      ? [...ids, d.id]
                      : ids.filter((i) => i !== d.id),
                  )
                }
              />
              #{d.id} · {d.filename} · {d.folder || "Gốc"}
            </label>
          ))}
        </details>
        <label>
          Thư mục đích
          <input
            maxLength={100}
            value={folder}
            onChange={(e) => rename(e.target.value)}
          />
        </label>
        <p>
          Chỉ các tệp cần chuyển mới xuất hiện ở bước xác nhận. Bạn có thể hoàn
          tác cả lô trong 15 phút từ khi tạo bản nháp.
        </p>
      </Plans>
    </section>
  );
}
