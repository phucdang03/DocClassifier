import { ChevronRight, Pencil, Star, Folder } from "lucide-react";
import { Badge, Empty, date } from "./ui";
import type { LibraryItem } from "./contracts";
export function DocsTable({
  items,
  edit,
  sid,
}: {
  items: LibraryItem[];
  edit?: (item: LibraryItem) => void;
  sid: number;
}) {
  if (!items.length) return <Empty>Chưa có tài liệu phù hợp</Empty>;
  return (
    <div className="scroll library-table">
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
