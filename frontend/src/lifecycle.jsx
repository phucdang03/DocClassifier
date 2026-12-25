import { useState, useEffect, useRef } from "react";
import { ArrowLeft, FileText, Download, RotateCcw, Trash2 } from "lucide-react";
import {
  api,
  post,
  Title,
  Modal,
  Pager,
  Empty,
  date,
  useApp,
  useData,
} from "./ui";

export function PdfReader({ url, close, initialPage = 1 }) {
  const canvas = useRef(null);
  const [pdf, open] = useState(null),
    [page, go] = useState(initialPage),
    [error, fail] = useState(""),
    [ready, show] = useState(false);
  useEffect(() => {
    let cancelled = false,
      task;
    async function load() {
      const [lib, worker, blob] = await Promise.all([
        import("pdfjs-dist"),
        import("pdfjs-dist/build/pdf.worker.min.mjs?url"),
        api(url, "GET", undefined, true),
      ]);
      const data = await blob.arrayBuffer();
      if (cancelled) return;
      lib.GlobalWorkerOptions.workerSrc = worker.default;
      task = lib.getDocument({
        data,
        isEvalSupported: false,
        useSystemFonts: true,
        enableXfa: false,
        maxImageSize: 24000000,
      });
      const doc = await task.promise;
      if (!cancelled) open(doc);
    }
    load().catch(() => {
      if (!cancelled)
        fail("Không mở được PDF. Hãy kiểm tra bản gốc hoặc tải tệp về.");
    });
    return () => {
      cancelled = true;
      task?.destroy();
    };
  }, [url]);
  useEffect(() => {
    if (!pdf) return;
    let cancelled = false,
      job;
    async function draw() {
      show(false);
      const sheet = await pdf.getPage(page);
      if (cancelled) return;
      const base = sheet.getViewport({ scale: 1 });
      const viewport = sheet.getViewport({
        scale: Math.min(1600 / base.width, 2200 / base.height),
      });
      const el = canvas.current;
      el.width = viewport.width;
      el.height = viewport.height;
      job = sheet.render({ canvas: el, viewport });
      await job.promise;
      if (!cancelled) show(true);
    }
    draw().catch(() => {
      if (!cancelled) fail("Không hiển thị được trang PDF.");
    });
    return () => {
      cancelled = true;
      job?.cancel();
    };
  }, [pdf, page]);
  return (
    <Modal title="Bản gốc PDF" close={close}>
      <div className="pdf-reader">
        {error ? (
          <p role="alert">{error}</p>
        ) : (
          <>
            <div className="row">
              <button
                disabled={!ready || page === 1}
                onClick={() => go(page - 1)}
              >
                Trang trước
              </button>
              <span role="status">
                {ready ? "Trang " + page + " / " + pdf.numPages : "Đang mở…"}
              </span>
              <button
                disabled={!ready || page >= pdf?.numPages}
                onClick={() => go(page + 1)}
              >
                Trang sau
              </button>
            </div>
            <canvas
              key={page}
              ref={canvas}
              hidden={!ready}
              aria-label={"Trang PDF " + page}
            />
          </>
        )}
      </div>
    </Modal>
  );
}

export function Original({ doc }) {
  const [view, open] = useState(false),
    { run, busy } = useApp();
  const url = "/documents/" + doc.id + "/original";
  async function download() {
    const blob = await api(url, "GET", undefined, true);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    const suffix = "." + doc.file_type;
    link.download = doc.filename.toLowerCase().endsWith(suffix)
      ? doc.filename
      : doc.filename + suffix;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  }
  return (
    <>
      {doc.file_type === "pdf" && (
        <button onClick={() => open(true)}>
          <FileText />
          Đọc PDF
        </button>
      )}
      <button
        disabled={busy}
        onClick={() => run(download, "Đã gửi tệp tới trình duyệt", false)}
      >
        <Download />
        Tải bản gốc
      </button>
      {view && <PdfReader url={url} close={() => open(false)} />}
    </>
  );
}

function Retention({ doc, close }) {
  const root = "/documents/" + doc.id;
  const [data, loading] = useData(root + "/retention");
  const { run, busy } = useApp();
  const info = data?.[0];
  return (
    <Modal title="Kiểm tra trước khi xóa" close={close}>
      {!info ? (
        loading
      ) : (
        <div className="stack">
          <strong>{doc.filename}</strong>
          <p>
            {info.contributions} lần đóng góp · {info.dataset_versions} phiên
            bản dữ liệu · {info.models} mô hình
          </p>
          <p>{info.message}</p>
          <p>{info.copies}</p>
          {info.blocked ? (
            <p role="note">
              Để rút quyền huấn luyện, khôi phục tài liệu rồi chọn rút quyền
              trong bộ nhãn đã chia sẻ. Lịch sử đối chiếu vẫn được giữ.
            </p>
          ) : (
            <>
              <p>Không thể khôi phục từ thùng rác sau khi xác nhận.</p>
              <button
                className="danger"
                disabled={busy}
                onClick={() =>
                  run(
                    () => api(root + "/purge?confirm=true", "DELETE"),
                    "Đã xóa khỏi kho trực tuyến. Bản sao lưu và bản đã xuất không tự xóa.",
                  )
                }
              >
                {doc.purge_pending
                  ? "Thử xóa lại"
                  : "Xác nhận xóa khỏi kho trực tuyến"}
              </button>
            </>
          )}
        </div>
      )}
    </Modal>
  );
}
export function Trash() {
  const [page, set] = useState(0),
    [doc, inspect] = useState(null);
  const { run, busy } = useApp();
  const [data, loading] = useData(
    "/documents/trash?limit=12&offset=" + page * 12,
  );
  return (
    <>
      <a href="#docs" className="link">
        <ArrowLeft />
        Tài liệu
      </a>
      <Title
        title="Thùng rác"
        sub="Chưa có lịch tự xóa. Nếu thư mục cũ không còn, tài liệu khôi phục sẽ nằm ngoài thư mục."
      />
      <section className="card">
        {!data ? (
          loading
        ) : !data[0].items.length ? (
          <Empty>Thùng rác trống</Empty>
        ) : (
          data[0].items.map((d) => (
            <div className="line trash-item" key={d.id}>
              <div className="grow">
                <strong>{d.filename}</strong>
                <p>
                  {date(d.trashed_at)} ·{" "}
                  {d.purge_pending
                    ? "Chưa xóa xong"
                    : d.folder || "Chưa xếp thư mục"}
                </p>
              </div>
              <div className="actions">
                {!d.purge_pending && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        const restored = await post(
                          "/documents/" + d.id + "/restore",
                        );
                        return "doc/" + restored.id;
                      }, "Đã khôi phục tài liệu")
                    }
                  >
                    <RotateCcw />
                    Khôi phục
                  </button>
                )}
                <button onClick={() => inspect(d)}>
                  <Trash2 />
                  {d.purge_pending ? "Kiểm tra lại" : "Xóa hẳn"}
                </button>
              </div>
            </div>
          ))
        )}
        {data && <Pager page={page} set={set} total={data[0].total} />}
      </section>
      {doc && <Retention doc={doc} close={() => inspect(null)} />}
    </>
  );
}
