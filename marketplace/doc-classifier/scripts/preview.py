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


def rank(text, labels, match="phrase", limit=3):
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
    return [
        dict(name=n, similarity=round(v, 4)) for v, n in sorted(hits, key=lambda h: -h[0])[:limit]
    ]


# Optional profiles describe broad topics, not required literal words.
PROFILES = {
    "công nghệ": "công nghệ thông tin, phần mềm, phần cứng, lập trình, dữ liệu, máy tính, mạng, hệ thống, bảo mật",
    "nhân sự": "nhân lực, tuyển dụng, nhân viên, lao động, tiền lương, đào tạo nhân viên, phúc lợi, chấm công, việc làm",
    "pháp lý": "pháp luật, luật pháp, quy định, quyền và nghĩa vụ, hợp đồng, tố tụng, tranh chấp, tòa án",
    "tài chính": "kế toán, thuế, tiền tệ, ngân hàng, ngân sách, thanh toán, hóa đơn, doanh thu, chi phí, đầu tư",
    "giáo dục": "dạy học, học tập, đào tạo, trường học, giáo viên, sinh viên, thi cử, học bổng, giảng dạy",
}
DIGESTS = {
    "model.onnx": "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}


def semantic_ranker(folder, labels, aliases):
    # Hash and load the very same bytes. No model downloads or arbitrary Python.
    from hashlib import sha256

    def verified(name, limit):
        src = folder / name
        if linked(src.lstat()) or not src.is_file() or src.stat().st_size > limit:
            raise ValueError
        with src.open("rb") as stream:
            raw = stream.read(limit + 1)
        if sha256(raw).hexdigest() != DIGESTS[name]:
            raise ValueError
        return raw

    config = verified("tokenizer.json", 32 * 1024**2)
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_str(config.decode())
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    tokenizer.enable_truncation(max_length=512)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(
        verified("model.onnx", 512 * 1024**2), options, providers=["CPUExecutionProvider"]
    )

    def embed(batch):
        enc = tokenizer.encode_batch(batch)
        ids = np.asarray([e.ids for e in enc], dtype=np.int64)
        mask = np.asarray([e.attention_mask for e in enc], dtype=np.int64)
        output = session.run(
            None, dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        )[0]
        pooled = (output * mask[:, :, None]).sum(axis=1)
        return pooled / np.linalg.norm(pooled, axis=1, keepdims=True), any(
            e.overflowing for e in enc
        )

    queries = []
    for label in labels:
        terms = [label, PROFILES.get(label.casefold(), ""), *aliases.get(label, [])]
        queries.append("query: " + " - ".join(filter(None, terms)))
    vectors = np.vstack([embed(queries[i : i + 8])[0] for i in range(0, len(labels), 8)])

    def predict(text):
        # Bound work to four passages, reporting any omitted content.
        parts = ["passage: " + text[i : i + 900] for i in range(0, min(len(text), 3600), 900)]
        docs, truncated = embed(parts)
        scores = (docs @ vectors.T).max(axis=0)
        return select_semantic(labels, scores), truncated or len(text) > 3600

    return predict


def select_semantic(labels, scores):
    if not all(math.isfinite(s) for s in scores):
        raise ValueError("Invalid embedding")
    cutoff = max(0.84, max(scores) - 0.012)
    pairs = sorted(zip(labels, scores, strict=True), key=lambda pair: -pair[1])
    return [dict(name=n, similarity=round(float(s), 4)) for n, s in pairs[:3] if s >= cutoff]


def get_aliases(values, labels):
    aliases = {}
    for value in values:
        name, sep, term = unicodedata.normalize("NFC", value).partition("=")
        term = term.strip()
        if (
            not sep
            or name not in labels
            or not term.isprintable()
            or not features(term)
            or len(term) > 80
        ):
            raise ValueError
        group = aliases.setdefault(name, [])
        if len(group) >= 4:
            raise ValueError
        group.append(term)
    return aliases


def make_ranker(args, labels):
    aliases = get_aliases(args.alias, labels)
    if args.match == "semantic":
        if not args.e5_dir:
            raise ValueError
        return semantic_ranker(args.e5_dir, labels, aliases)
    if args.e5_dir:
        raise ValueError
    terms = [(label, t) for label in labels for t in [label, *aliases.get(label, [])]]

    def predict(text):
        if not aliases:
            return rank(text, labels, args.match), False
        hits = rank(text, [t for _, t in terms], args.match, limit=len(terms))
        best = {}
        owners = {}
        for name, term in terms:
            owners.setdefault(term, []).append(name)
        for hit in hits:
            for name in owners[hit["name"]]:
                best.setdefault(name, dict(name=name, similarity=hit["similarity"]))
        return list(best.values())[:3], False

    return predict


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


def inspect_file(path, dir_fd, predict):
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
    suggestions, omitted = predict(text)
    partial = partial or omitted
    return dict(
        status="suggested" if suggestions else "no_match", partial=partial, suggestions=suggestions
    )


def scan(root, predict):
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
                result = inspect_file(path, fd, predict)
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
        choices=("phrase", "overlap", "semantic"),
        default="phrase",
        help="Choose phrase, word overlap or local multilingual E5",
    )
    parser.add_argument(
        "--e5-dir", type=Path, help="Folder containing verified model.onnx and tokenizer.json"
    )
    parser.add_argument(
        "--alias", action="append", default=[], help="LABEL=ALIAS (up to four per label)"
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
        predict = make_ranker(args, labels)
    except ImportError:
        parser.error("Semantic mode requires numpy, onnxruntime and tokenizers.")
    except (ValueError, OSError):
        parser.error("Check --alias and --e5-dir. Semantic mode requires verified local E5 files.")
    try:
        items = scan(args.folder, predict)
    except (ValueError, OSError):
        parser.error("Check the folder, links and batch limits (100 documents, 2000 entries).")
    report = dict(mode="preview", method="tfidf_cosine", match=args.match, items=items)
    if args.match == "semantic":
        report.update(method="multilingual-e5-small:614241f6", min_similarity=0.84, max_gap=0.012)
    sys.stdout.buffer.write(
        (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf8", "backslashreplace")
    )
    return int(any(r["status"] not in {"suggested", "no_match"} or r.get("partial") for r in items))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    sys.exit(main())
