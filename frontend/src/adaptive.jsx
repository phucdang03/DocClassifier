import { Confidence, Abstention } from "./confidence";
import { useState } from "react";
import { api, useApp } from "./ui";

const notices = {
  model: "Chưa có mô hình đang hoạt động.",
  incompatible: "Không thể dùng mô hình hiện tại.",
  semantic: "Chưa bật tìm theo ngữ nghĩa.",
  limit: "Tìm theo ngữ nghĩa hỗ trợ tối đa 64 nhãn.",
  encoder_error: "Bộ mã hóa ngữ nghĩa tạm thời gặp lỗi.",
};

function reason(item) {
  const score = item.score.toLocaleString("vi-VN", {
    maximumFractionDigits: 3,
  });
  switch (item.source) {
    case "phrase":
      return "Cụm từ theo chủ đề · “" + item.phrase + "”";
    case "keyword":
      return (
        (item.partial
          ? "Chỉ trùng một phần từ khóa · “"
          : "Từ khóa trong tài liệu · “") +
        item.excerpt +
        "”"
      );
    case "model":
      return (
        "Mô hình · xác suất " +
        score +
        " (ngưỡng " +
        item.threshold.toLocaleString("vi-VN") +
        ")"
      );
    case "semantic":
      return "Độ tương đồng ngữ nghĩa · " + score;
    case "history":
      return (
        item.count +
        " tài liệu tương tự bạn đã gắn nhãn · độ tương đồng cao nhất " +
        score
      );
  }
}

export function Adaptive({ root, ann, ids, set, labels }) {
  const { sid, run, busy } = useApp();
  const [history, toggle] = useState(false);
  const [result, show] = useState(null);
  function search() {
    run(
      async () => {
        show(null);
        const data = await api(
          root + "/discovery/" + sid + "/adaptive?history=" + history,
        );
        if (
          data.revision !== ann.revision ||
          data.matches.some(
            (m) =>
              !labels.some(
                (l) => l.id === m.label_id && l.is_active && l.name === m.name,
              ),
          )
        )
          throw new Error("Nhãn đã thay đổi. Hãy tải lại trang.");
        show(data);
      },
      "",
      false,
    );
  }
  return (
    <details>
      <summary>Gợi ý kết hợp</summary>
      <div className="discovery">
        <label className="check">
          <input
            type="checkbox"
            disabled={busy}
            checked={history}
            onChange={(e) => {
              toggle(e.target.checked);
              show(null);
            }}
          />
          Dùng lịch sử gắn nhãn của tôi
        </label>
        <p>
          Khi bật, hệ thống so sánh tối đa 40 tài liệu gần đây trong cùng bộ
          nhãn, chỉ cho lần tìm này. Bạn có thể sửa lựa chọn trước khi bấm “Lưu
          nhãn”.
        </p>
        <button disabled={busy} onClick={search}>
          Tìm nhãn phù hợp
        </button>
        {result && (
          <div aria-live="polite">
            {history && <p>Đã đối chiếu {result.examples} tài liệu của bạn.</p>}
            {result.unavailable.length > 0 && (
              <p>{result.unavailable.map((key) => notices[key]).join(" ")}</p>
            )}
            {result.sources.includes("semantic") && (
              <p>So sánh ngữ nghĩa trên tối đa 3.600 ký tự đầu.</p>
            )}
            {!result.matches.length && (
              <Abstention reason={result.abstention} />
            )}
            {result.matches.length > 0 && (
              <p>
                Mức tin cậy dựa trên căn cứ hiện có. Hãy kiểm tra trước khi lưu.
              </p>
            )}
            {result.matches.map(
              ({ label_id: id, name, evidence, confidence }) => {
                const selected = ids.includes(id);
                return (
                  <article key={id}>
                    <button
                      aria-pressed={selected}
                      onClick={() =>
                        set(
                          selected ? ids.filter((x) => x !== id) : [...ids, id],
                        )
                      }
                    >
                      {selected ? "Bỏ chọn " : "Chọn "}
                      {name}
                    </button>
                    <Confidence level={confidence} />
                    {evidence.map((item) => (
                      <p key={item.source}>{reason(item)}</p>
                    ))}
                  </article>
                );
              },
            )}
          </div>
        )}
      </div>
    </details>
  );
}
