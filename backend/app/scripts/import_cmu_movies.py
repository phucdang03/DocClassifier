"""Nạp CMU Movie Summary Corpus vào hệ thống: tài liệu + label + nhãn chính thức.

Dataset: https://www.cs.cmu.edu/~ark/personas  (CC BY-SA 3.0)
  42.306 tóm tắt cốt truyện phim (Wikipedia) kèm thể loại (Freebase), nhiều thể loại/phim.

Tải về:   curl -O https://www.cs.cmu.edu/~ark/personas/data/MovieSummaries.tar.gz
Xem thể loại có trong dữ liệu (nên làm trước):
    python -m app.scripts.import_cmu_movies --source data/MovieSummaries.tar.gz --list-genres
Xem trước kết quả, không ghi gì:
    python -m app.scripts.import_cmu_movies --source data/MovieSummaries.tar.gz --dry-run --limit 3000
Nạp thật:
    python -m app.scripts.import_cmu_movies --source data/MovieSummaries.tar.gz \
        --owner you@example.com --limit 3000

--source là file .tar.gz gốc hoặc thư mục đã giải nén (file .gz lẻ cũng được).
Chạy lại nhiều lần an toàn: tài liệu đã có (trùng nội dung) sẽ bị bỏ qua.
"""

import argparse
import difflib
import gzip
import hashlib
import io
import json
import random
import re
import sys
import tarfile
import uuid
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.models.document import Document, DocumentContent
from app.models.document_label import DocumentLabel
from app.models.label import Label
from app.models.label_set import LabelSet
from app.models.user import User
from app.services.annotations import draft
from app.services.documents import UPLOAD_SUBDIR, clean_filename
from app.services.extraction import normalize_text

SOURCE_NAME = "cmu_movie_summary_corpus"

# Tên thể loại trong Freebase -> tên label hiển thị. Chọn những thể loại nói về NỘI DUNG
# câu chuyện và đủ phổ biến. Nếu tên nào không có trong dữ liệu thật, script sẽ cảnh báo
# và bỏ qua (dùng --list-genres để xem tên chính xác).
DEFAULT_GENRES = {
    "Drama": "Drama",
    "Comedy": "Comedy",
    "Romance Film": "Romance",
    "Thriller": "Thriller",
    "Action": "Action",
    "Crime Fiction": "Crime",
    "Horror": "Horror",
    "Science Fiction": "Sci-Fi",
    "Adventure": "Adventure",
    "Family Film": "Family",
    "Fantasy": "Fantasy",
    "Mystery": "Mystery",
}
_DEFAULT_DISPLAY = {k.casefold(): v for k, v in DEFAULT_GENRES.items()}

# Thẻ Freebase mô tả hình thức/xuất xứ chứ không phải nội dung câu chuyện
# (chỉ dùng để chú thích khi --list-genres).
NOT_CONTENT_TAGS = {
    "black-and-white",
    "short film",
    "silent film",
    "indie",
    "world cinema",
    "b movie",
    "television movie",
    "bollywood",
    "culture & society",
}


class DatasetImportError(Exception):
    """Lỗi người dùng có thể tự sửa (thiếu file, sai tên thể loại, không có owner...)."""


@dataclass
class Movie:
    wiki_id: str
    name: str
    genres: list[str]
    summary: str
    labels: list[str] = field(default_factory=list)  # tên label hiển thị, sau khi chọn


# ---------------------------------------------------------------- đọc dữ liệu


@contextmanager
def open_source_file(source: Path, filename: str) -> Iterator[io.TextIOBase]:
    """Mở một file text trong thư mục hoặc trong .tar.gz. Chỉ xuống dòng ở '\\n'."""
    kwargs = {"encoding": "utf-8", "errors": "replace", "newline": "\n"}
    if source.is_dir():
        plain = next(source.rglob(filename), None)
        gz = next(source.rglob(filename + ".gz"), None)
        if plain is not None:
            with plain.open("r", **kwargs) as f:
                yield f
        elif gz is not None:
            with gzip.open(gz, "rt", **kwargs) as f:
                yield f
        else:
            raise DatasetImportError(f"Không thấy {filename} trong thư mục {source}")
    elif source.is_file() and tarfile.is_tarfile(source):
        with tarfile.open(source, "r:*") as tf:
            member = next((m for m in tf if m.isfile() and Path(m.name).name == filename), None)
            if member is None:
                raise DatasetImportError(f"Không thấy {filename} trong {source}")
            with tf.extractfile(member) as raw:
                yield io.TextIOWrapper(raw, **kwargs)
    else:
        raise DatasetImportError(f"--source phải là file .tar.gz hoặc thư mục: {source}")


_PAIR = re.compile(r'"[^"]*"\s*:\s*"((?:[^"\\]|\\.)*)"')


def parse_genres(raw: str) -> list[str]:
    """Cột genres có dạng {"/m/07s9rl0": "Drama", "/m/01g6gs": "Black-and-white"}."""
    raw = raw.strip()
    if not raw or raw == "{}":
        return []
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return [str(v).strip() for v in data.values() if str(v).strip()]
    except json.JSONDecodeError:
        pass
    return [m.strip() for m in _PAIR.findall(raw) if m.strip()]


def load_movies(source: Path, *, min_chars: int) -> list[Movie]:
    summaries: dict[str, str] = {}
    with open_source_file(source, "plot_summaries.txt") as f:
        for line in f:
            wiki_id, sep, text = line.rstrip("\n").partition("\t")
            if sep:
                text = normalize_text(text)
                if len(text) >= min_chars:
                    summaries[wiki_id] = text

    movies: list[Movie] = []
    rows = unparsed = 0
    with open_source_file(source, "movie.metadata.tsv") as f:
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 9 or cols[0] not in summaries:
                continue
            rows += 1
            genres = parse_genres(cols[8])
            if cols[8].strip() not in ("", "{}") and not genres:
                unparsed += 1
            movies.append(Movie(cols[0], normalize_text(cols[2]), genres, summaries[cols[0]]))
    if rows and unparsed / rows > 0.05:
        raise DatasetImportError(
            f"{unparsed}/{rows} dòng có cột thể loại không đọc được: định dạng file "
            "không như dự kiến. Kiểm tra lại file movie.metadata.tsv."
        )
    return movies


def genre_counts(movies: list[Movie]) -> Counter:
    counts: Counter = Counter()
    for m in movies:
        counts.update({g for g in m.genres})
    return counts


# ---------------------------------------------------------------- chọn dữ liệu


def resolve_genres(
    requested: list[str], counts: Counter, *, strict: bool, min_count: int
) -> tuple[dict[str, str], list[str]]:
    """Khớp tên thể loại người dùng gõ với tên có thật trong dữ liệu (không phân biệt
    hoa thường). Cú pháp 'Tên Freebase=Tên label' để đặt tên hiển thị hoặc gộp nhiều
    thể loại vào một label. Trả về (map tên-thật -> tên-label, cảnh báo)."""
    by_fold = {name.casefold(): name for name in counts}
    resolved: dict[str, str] = {}
    warnings: list[str] = []
    problems: list[str] = []

    for item in requested:
        source_name, _, display = item.partition("=")
        source_name, display = source_name.strip(), display.strip()
        actual = by_fold.get(source_name.casefold())
        if actual is None:
            msg = f"Không tìm thấy thể loại '{source_name}'"
            close = difflib.get_close_matches(source_name, list(counts), n=3, cutoff=0.6)
            if close:
                msg += f" (có phải: {', '.join(close)}?)"
            (problems if strict else warnings).append(msg)
            continue
        if counts[actual] < min_count:
            warnings.append(
                f"Bỏ '{actual}': chỉ có {counts[actual]} tài liệu (< --min-count {min_count})"
            )
            continue
        resolved[actual] = display or _DEFAULT_DISPLAY.get(actual.casefold(), actual)

    if problems:
        raise DatasetImportError("\n".join(problems) + "\nDùng --list-genres để xem tên chính xác.")
    return resolved, warnings


def select_movies(
    movies: list[Movie],
    genre_map: dict[str, str],
    *,
    include_unlabeled: bool,
    limit: int | None,
    seed: int,
) -> list[Movie]:
    by_fold = {src.casefold(): display for src, display in genre_map.items()}
    order = list(dict.fromkeys(genre_map.values()))
    chosen: list[Movie] = []
    seen_text: set[str] = set()
    for m in sorted(movies, key=lambda m: int(m.wiki_id) if m.wiki_id.isdigit() else 0):
        found = {by_fold[g.casefold()] for g in m.genres if g.casefold() in by_fold}
        if not found and not include_unlabeled:
            continue
        if m.summary in seen_text:  # trùng nội dung trong chính dataset
            continue
        seen_text.add(m.summary)
        m.labels = [d for d in order if d in found]
        chosen.append(m)
    if limit and len(chosen) > limit:
        chosen = random.Random(seed).sample(chosen, limit)  # cố định seed -> lặp lại được
        chosen.sort(key=lambda m: int(m.wiki_id) if m.wiki_id.isdigit() else 0)
    return chosen


# ---------------------------------------------------------------- ghi vào hệ thống


@dataclass
class ImportResult:
    imported: int = 0
    skipped_existing: int = 0
    per_label: Counter = field(default_factory=Counter)


def _display_filename(movie: Movie) -> str:
    base = re.sub(r"[\\/]+", "-", movie.name).strip() or f"movie-{movie.wiki_id}"
    return clean_filename(base[:200] + ".txt")


def _get_or_create_labels(
    db: Session, genre_map: dict[str, str], label_set_id: int
) -> dict[str, int]:
    existing = {
        label.name.casefold(): label
        for label in db.scalars(select(Label).where(Label.label_set_id == label_set_id))
    }
    sources: dict[str, list[str]] = {}
    for src, display in genre_map.items():
        sources.setdefault(display, []).append(src)

    ids: dict[str, int] = {}
    for display, srcs in sources.items():
        label = existing.get(display.casefold())
        if label is None:
            label = Label(
                name=display,
                label_set_id=label_set_id,
                description=f"Nhập từ CMU Movie Summary Corpus (Freebase: {', '.join(srcs)})",
            )
            db.add(label)
            db.flush()
            existing[display.casefold()] = label
        elif not label.is_active:
            raise DatasetImportError(f"Nhãn '{label.name}' trong bộ {label_set_id} đang tắt")
        ids[display] = label.id
    db.commit()
    return ids


def import_movies(
    session_factory: sessionmaker[Session],
    owner_email: str,
    movies: list[Movie],
    genre_map: dict[str, str],
    *,
    label_set_id: int = 1,
    batch_size: int = 500,
    log=print,
) -> ImportResult:
    result = ImportResult()
    with session_factory() as db:
        owner = db.scalar(select(User).where(User.email == owner_email.strip().lower()))
        if owner is None:
            raise DatasetImportError(
                f"Không có người dùng '{owner_email}'. Đăng ký tài khoản trước (POST /api/auth/register)."
            )
        group = db.get(LabelSet, label_set_id)
        if not group or group.owner_id not in (None, owner.id):
            raise DatasetImportError(f"Không tìm thấy bộ nhãn {label_set_id}")
        label_ids = _get_or_create_labels(db, genre_map, label_set_id)
        known = set(db.scalars(select(Document.content_hash).where(Document.owner_id == owner.id)))

        for start in range(0, len(movies), batch_size):
            pairs: list[tuple[Document, Movie]] = []
            written: list[Path] = []
            try:
                for m in movies[start : start + batch_size]:
                    data = m.summary.encode("utf-8")
                    digest = hashlib.sha256(data).hexdigest()
                    if digest in known:
                        result.skipped_existing += 1
                        continue
                    known.add(digest)

                    relative = f"{UPLOAD_SUBDIR}/{uuid.uuid4().hex}.txt"
                    path = settings.storage_dir / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    written.append(path)
                    path.write_bytes(data)
                    doc = Document(
                        owner_id=owner.id,
                        filename=_display_filename(m),
                        file_type="txt",
                        file_size=len(data),
                        storage_path=relative,
                        content_hash=digest,
                        status="extracted",  # đã có text sạch, không cần chạy trích xuất
                    )
                    pairs.append((doc, m))

                db.add_all(doc for doc, _ in pairs)
                db.flush()  # lấy id của các tài liệu vừa thêm
                names = dict(
                    db.execute(
                        select(Label.id, Label.name)
                        .where(Label.id.in_(label_ids.values()))
                        .order_by(Label.id)
                        .with_for_update(read=True)
                    ).all()
                )
                for doc, m in pairs:
                    db.add(
                        DocumentContent(
                            document_id=doc.id,
                            text=m.summary,
                            title=m.name[:500] or None,
                            meta={
                                "source": SOURCE_NAME,
                                "wikipedia_id": m.wiki_id,
                                "freebase_genres": m.genres,  # giữ nguyên toàn bộ thể loại gốc
                                "char_count": len(m.summary),
                                "word_count": len(m.summary.split()),
                            },
                        )
                    )
                    imported = sorted({label_ids[n] for n in m.labels})
                    for lid in imported:
                        db.add(DocumentLabel(document_id=doc.id, label_id=lid, source="imported"))
                    if imported:
                        snapshot = [
                            dict(label_id=lid, name=names[lid], source="imported", labeled_by=None)
                            for lid in imported
                        ]
                        draft(db, doc.id, label_set_id, None, snapshot, "imported", new_import=True)
                db.commit()
            except BaseException:
                db.rollback()
                for p in written:
                    p.unlink(missing_ok=True)  # không để file mồ côi
                raise

            result.imported += len(pairs)
            for _, m in pairs:
                result.per_label.update(m.labels)
            log(f"  đã nạp {min(start + batch_size, len(movies))}/{len(movies)}")
    return result


# ---------------------------------------------------------------- giao diện dòng lệnh


def _print_genre_table(counts: Counter, top: int = 60) -> None:
    default_folds = set(_DEFAULT_DISPLAY)
    print(f"{'Thể loại (tên Freebase)':<34}{'Số phim':>9}")
    for name, n in counts.most_common(top):
        note = ""
        if name.casefold() in NOT_CONTENT_TAGS:
            note = "  (hình thức/xuất xứ, không phải nội dung)"
        elif name.casefold() in default_folds:
            note = "  * mặc định"
        print(f"{name:<34}{n:>9}{note}")
    print(
        f"\nTổng cộng {len(counts)} thể loại; hiển thị {min(top, len(counts))} thể loại phổ biến nhất."
    )


def _print_selection(movies: list[Movie], genre_map: dict[str, str]) -> None:
    per_label: Counter = Counter()
    for m in movies:
        per_label.update(m.labels)
    total = len(movies)
    print(f"\n{total} tài liệu sẽ được nạp")
    if not total:
        return
    cardinality = sum(len(m.labels) for m in movies) / total
    print(f"Trung bình {cardinality:.2f} nhãn/tài liệu")
    for name in dict.fromkeys(genre_map.values()):
        n = per_label[name]
        print(f"  {name:<14}{n:>7}  ({100 * n / total:4.1f}%)")
    counts = [per_label[n] for n in dict.fromkeys(genre_map.values())]
    if counts and min(counts) and max(counts) / min(counts) > 10:
        print(
            "\nLưu ý: các label mất cân bằng nhiều. Khi đánh giá hãy xem F1 từng label và "
            "Macro-F1, đừng chỉ nhìn accuracy."
        )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Nạp CMU Movie Summary Corpus vào hệ thống",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "--source", required=True, help="file MovieSummaries.tar.gz hoặc thư mục đã giải nén"
    )
    p.add_argument("--label-set-id", type=int, default=1, help="Bộ nhãn đích (mặc định 1)")
    p.add_argument("--owner", help="email tài khoản sở hữu các tài liệu nạp vào")
    p.add_argument(
        "--genres", help="danh sách thể loại, cách nhau bằng dấu phẩy; 'Tên=Label' để đổi tên/gộp"
    )
    p.add_argument("--limit", type=int, help="chỉ nạp ngẫu nhiên tối đa N tài liệu")
    p.add_argument("--seed", type=int, default=42, help="seed lấy mẫu ngẫu nhiên (mặc định 42)")
    p.add_argument(
        "--min-count", type=int, default=30, help="bỏ thể loại có ít hơn N phim (mặc định 30)"
    )
    p.add_argument(
        "--min-chars", type=int, default=200, help="bỏ tóm tắt ngắn hơn N ký tự (mặc định 200)"
    )
    p.add_argument(
        "--include-unlabeled",
        action="store_true",
        help="nạp cả phim không thuộc thể loại nào đã chọn",
    )
    p.add_argument(
        "--list-genres", action="store_true", help="liệt kê thể loại trong dữ liệu rồi thoát"
    )
    p.add_argument("--dry-run", action="store_true", help="chỉ báo cáo, không ghi gì")
    return p


def main(argv: list[str] | None = None, session_factory=None) -> int:
    if settings.original_store != "disk":
        raise RuntimeError("Import on a disk copy before migration")
    args = build_parser().parse_args(argv)
    try:
        if args.label_set_id < 1:
            raise DatasetImportError("--label-set-id phải là số nguyên dương")
        print(f"Đang đọc dữ liệu cho bộ nhãn {args.label_set_id}...")
        movies = load_movies(Path(args.source), min_chars=args.min_chars)
        counts = genre_counts(movies)
        print(f"{len(movies)} phim có tóm tắt đủ dài (>= {args.min_chars} ký tự)")

        if args.list_genres:
            _print_genre_table(counts)
            return 0
        if not args.dry_run and not args.owner:
            raise DatasetImportError("Thiếu --owner <email> (hoặc dùng --dry-run để xem trước)")

        explicit = bool(args.genres)
        requested = (
            [g for g in args.genres.split(",") if g.strip()] if explicit else list(DEFAULT_GENRES)
        )
        genre_map, warnings = resolve_genres(
            requested, counts, strict=explicit, min_count=args.min_count
        )
        for w in warnings:
            print("  Cảnh báo:", w)
        if not genre_map:
            raise DatasetImportError(
                "Không có thể loại nào hợp lệ để nạp. Dùng --list-genres để xem."
            )

        selected = select_movies(
            movies,
            genre_map,
            include_unlabeled=args.include_unlabeled,
            limit=args.limit,
            seed=args.seed,
        )
        _print_selection(selected, genre_map)
        if args.dry_run or not selected:
            print("\n(dry-run: chưa ghi gì)" if args.dry_run else "")
            return 0

        if session_factory is None:
            from app.core.database import SessionLocal as session_factory
        print("\nĐang ghi vào hệ thống...")
        result = import_movies(
            session_factory, args.owner, selected, genre_map, label_set_id=args.label_set_id
        )
        print(
            f"\nXong: nạp {result.imported} tài liệu mới, bỏ qua {result.skipped_existing} "
            "tài liệu đã có."
        )
        return 0
    except DatasetImportError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:  # vd: ... --list-genres | head
        sys.stderr.close()
        raise SystemExit(0)
