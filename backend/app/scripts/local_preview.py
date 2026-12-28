"""Read-only, single-directory document label preview."""

import argparse
import json
import logging
import os
import stat
import sys
import unicodedata
from itertools import islice
from pathlib import Path
from types import SimpleNamespace

from app.docclassifier_core.planning import preview_changes
from app.services.discovery import rank
from app.services.extraction import ExtractionError, extract_bytes

MAX_BYTES = 10 * 1024 * 1024
MAX_FILES = 100
MAX_ENTRIES = 2000
EXTENSIONS = {".txt", ".pdf", ".docx"}


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def read_document(path):
    info = path.lstat()
    if linked(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return {"status": "skipped"}
    if info.st_size > MAX_BYTES:
        return {"status": "too_large"}
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(info, opened) or opened.st_nlink != 1:
            return {"status": "skipped"}
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return {"status": "too_large"}
    return extract_bytes(data, path.suffix.lower()[1:])


def preview(path, labels):
    try:
        doc = read_document(path)
    except OSError:
        return {"status": "unreadable"}
    except ExtractionError:
        return {"status": "no_text_or_invalid"}
    if isinstance(doc, dict):
        return doc
    suggestions = [
        {"name": hit["name"], "similarity": hit["score"]} for hit in rank(doc.text, labels)
    ]
    changes = preview_changes([], None, matches=True, targets=[s["name"] for s in suggestions])
    return dict(
        status="suggested" if suggestions else "no_match",
        truncated=bool(doc.metadata.get("truncated")),
        suggestions=suggestions,
        actions=changes["actions"],
    )


def scan(root, names):
    root = root.absolute()
    if any(linked(p.lstat()) for p in (root, *root.parents)) or not root.is_dir():
        raise ValueError("Cần thư mục thật, không qua liên kết.")
    with os.scandir(root) as entries:
        files = [entry.name for entry in islice(entries, MAX_ENTRIES + 1)]
    if len(files) > MAX_ENTRIES:
        raise ValueError("Thư mục có quá nhiều mục.")
    paths = sorted(
        name
        for name in files
        if not name.startswith((".", "~$")) and Path(name).suffix.lower() in EXTENSIONS
    )
    if len(paths) > MAX_FILES:
        raise ValueError("Quá nhiều tài liệu. Hãy chia nhỏ thư mục.")
    labels = [SimpleNamespace(id=i, name=name, description=None) for i, name in enumerate(names)]
    items = [dict(file=name, **preview(root / name, labels)) for name in paths]
    return dict(mode="preview", method="tfidf_cosine", items=items)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--label", action="append", required=True, help="Tên nhãn, có thể dùng nhiều lần"
    )
    parser.add_argument("--output", type=Path, help="Tạo tệp JSON mới, mặc định in ra stdout")
    args = parser.parse_args(argv)
    names = [unicodedata.normalize("NFC", n.strip()) for n in args.label]
    if len(names) > 100 or any(not n or len(n) > 100 or not n.isprintable() for n in names):
        parser.error("Tối đa 100 nhãn, mỗi nhãn từ 1 đến 100 ký tự hiển thị.")
    if len(set(n.casefold() for n in names)) != len(names):
        parser.error("Nhãn trùng.")
    try:
        report = scan(args.directory, names)
        data = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode(
            "utf-8", "backslashreplace"
        )
        if args.output:
            if args.output.suffix.lower() != ".json":
                parser.error("Đầu ra phải là .json")
            with args.output.open("xb") as out:
                out.write(data)
        else:
            sys.stdout.buffer.write(data)
    except ValueError as exc:
        parser.error(str(exc))
    except FileExistsError:
        parser.error("Tệp kết quả đã tồn tại.")
    except OSError:
        parser.error("Không thể đọc thư mục hoặc ghi kết quả.")
    return int(any(item["status"] not in ("suggested", "no_match") for item in report["items"]))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    sys.exit(main())
