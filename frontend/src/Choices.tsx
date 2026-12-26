import type { Label } from "./contracts";
export function Choices({
  labels,
  ids,
  set,
}: {
  labels: Label[];
  ids: number[];
  set: (next: number[]) => void;
}) {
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
