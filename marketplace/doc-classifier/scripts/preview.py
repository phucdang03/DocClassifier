"""Read one trusted local folder. Print a label preview to stdout."""

import argparse
import json
import logging
import math
import os
import re
import stat
import sys
import unicodedata
from collections import Counter
from io import BytesIO
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

MAX_BYTES = 10 * 1024**2
CHARS = 24000
STOP = set(
    "và là một những các có của cho với được trong này đó thì từ để về tại đã sẽ phải trên "
    "không do như theo vào đến bên ngày tháng năm chúng tôi tên số hoặc khi bằng sau cùng "
    "việc the of and a to in is for".split()
)


def features(text):
    words = [w for w in re.findall(r"[^\W\d_]{2,}", text.casefold()) if w not in STOP]
    return Counter(words + [a + " " + b for a, b in zip(words, words[1:])])


def fold(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
        if not unicodedata.combining(c)
    )


def phrase(text):
    return " " + " ".join(re.findall(r"\w+", text.casefold())) + " "


def similarities(text, labels):
    # Same smoothed IDF and sublinear TF as the web label-name ranking.
    rows = [features(text)] + [features(name + " " + name) for name in labels]
    df = Counter(term for row in rows for term in row)

    def unit(row):
        weights = {
            t: (1 + math.log(n)) * (1 + math.log((1 + len(rows)) / (1 + df[t])))
            for t, n in row.items()
        }
        norm = math.sqrt(sum(v * v for v in weights.values()))
        return {t: w / norm for t, w in weights.items()}

    doc = unit(rows[0])
    return [sum(doc.get(t, 0) * v for t, v in unit(row).items()) for row in rows[1:]]


def rank(text, labels, match="phrase"):
    normal = phrase(text)
    plain = fold(normal)
    scores = similarities(text, labels)
    fallback = None
    hits = []
    for i, name in enumerate(labels):
        target = phrase(name)
        if match == "overlap" or target in normal:
            score = scores[i]
        elif len(target.split()) >= 2 and fold(target) in plain:
            # Limit accent-insensitive matching to phrases. Single words are ambiguous.
            if fallback is None:
                fallback = similarities(fold(text), [fold(label) for label in labels])
            score = fallback[i]
        else:
            continue
        if score > 0:
            hits.append((score, name))
    return [dict(name=n, similarity=round(v, 4)) for v, n in sorted(hits, key=lambda h: -h[0])[:3]]


def extract(data, ext):
    partial = False
    if ext == ".txt":
        encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        text = data.decode(encoding)
        if "\0" in text:
            raise ValueError
    elif ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            return {"status": "encrypted"}
        partial = len(reader.pages) > 50
        chunks = []
        size = 0
        for page in reader.pages[:50]:
            chunk = page.extract_text() or ""
            if not chunk.strip():
                partial = True
            chunks.append(chunk)
            size += len(chunk)
            if size > CHARS:
                partial = True
                break
        text = "\n".join(chunks)
    else:
        from docx import Document
        from docx.table import Table

        with ZipFile(BytesIO(data)) as archive:
            if sum(m.file_size for m in archive.infolist()) > 100 * 1024**2:
                return {"status": "too_large"}
        chunks = []
        for block in Document(BytesIO(data)).iter_inner_content():
            if isinstance(block, Table):
                chunks.extend(c.text for r in block.rows for c in r.cells)
            else:
                chunks.append(block.text)
        text = "\n".join(chunks)
    text = unicodedata.normalize("NFC", text).strip()
    if not text:
        return {"status": "no_text"}
    return text[:CHARS], partial or len(text) > CHARS


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inspect_file(path, labels, dir_fd, match):
    info = os.stat(path.name if dir_fd is not None else path, dir_fd=dir_fd, follow_symlinks=False)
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
    fd = os.open(path.name if dir_fd is not None else path, flags, dir_fd=dir_fd)
    with os.fdopen(fd, "rb") as stream:
        actual = os.fstat(fd)
        if not os.path.samestat(info, actual) or actual.st_nlink != 1:
            return {"status": "skipped"}
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return {"status": "too_large"}
    try:
        result = extract(data, path.suffix.lower())
    except ImportError:
        return {"status": "missing_reader"}
    except Exception:
        return {"status": "invalid_document"}
    if isinstance(result, dict):
        return result
    text, partial = result
    suggestions = rank(text, labels, match)
    return dict(
        status="suggested" if suggestions else "no_match", partial=partial, suggestions=suggestions
    )


def scan(root, labels, match):
    root = root.absolute()
    if any(linked(p.lstat()) for p in (root, *root.parents)) or not root.is_dir():
        raise ValueError
    fd = None
    if os.scandir in os.supports_fd and os.open in os.supports_dir_fd:
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0))
    try:
        with os.scandir(fd if fd is not None else root) as entries:
            names = [e.name for e in islice(entries, 2001)]
        paths = sorted(
            root / n
            for n in names
            if not n.startswith((".", "~$")) and Path(n).suffix.lower() in {".pdf", ".docx", ".txt"}
        )
        if len(names) > 2000 or len(paths) > 100:
            raise ValueError
        rows = []
        for path in paths:
            try:
                result = inspect_file(path, labels, fd, match)
            except OSError:
                result = {"status": "unreadable"}
            rows.append(dict(file=path.name, **result))
        return rows
    finally:
        if fd is not None:
            os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--label", action="append", required=True)
    parser.add_argument(
        "--match",
        choices=("phrase", "overlap"),
        default="phrase",
        help="Require label phrases or allow partial word overlap",
    )
    args = parser.parse_args()
    labels = [unicodedata.normalize("NFC", s.strip()) for s in args.label]
    if (
        len(labels) > 100
        or len(set(n.casefold() for n in labels)) != len(labels)
        or any(not n.isprintable() or not 1 <= len(n) <= 100 or not features(n) for n in labels)
    ):
        parser.error("Use up to 100 distinct labels with meaningful words, 1–100 characters each.")
    try:
        items = scan(args.folder, labels, args.match)
    except (ValueError, OSError):
        parser.error("Check the folder, links and batch limits (100 documents, 2000 entries).")
    report = dict(mode="preview", method="tfidf_cosine", match=args.match, items=items)
    sys.stdout.buffer.write(
        (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf8", "backslashreplace")
    )
    return int(any(r["status"] not in {"suggested", "no_match"} or r.get("partial") for r in items))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    sys.exit(main())
