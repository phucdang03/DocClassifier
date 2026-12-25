"""One local, resumable indexing batch per transaction."""

import json
from bisect import bisect_right
from hashlib import sha256
from itertools import islice

import numpy as np
from fastapi import HTTPException
from sqlalchemy import cast, delete, func, select
from sqlalchemy.orm import aliased
from sqlalchemy.types import UserDefinedType

from app.models import Chunk, Document, DocumentContent
from app.services import e5
from app.services.retrieval import hybrid, lexical

BATCH = 8
SIZE = 420


def spans(text, pages, cursor=0):
    """Keep known page breaks, then prefer paragraphs, lines and sentences."""
    starts = [row[0] for row in pages]
    while cursor < len(text):
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if cursor >= len(text):
            return
        i = bisect_right(starts, cursor)
        boundary = starts[i] if i < len(starts) else len(text)
        end = min(cursor + SIZE, boundary)
        if end < boundary:
            for sep in ("\n\n", "\n", ". ", " "):
                pos = text.rfind(sep, cursor + SIZE // 2, end)
                if pos != -1:
                    end = pos + len(sep)
                    break
        stop = cursor + len(text[cursor:end].rstrip())
        yield cursor, stop, pages[i - 1][1] if i else None
        cursor = end


def current(c):
    return (
        c.document_id == Document.id,
        c.owner_id == Document.owner_id,
        c.model_version == e5.MODEL,
        c.text_revision == DocumentContent.meta["text_revision"].as_string(),
    )


def complete():
    last = aliased(Chunk)
    return (
        select(last.position)
        .where(*current(last), last.final)
        .correlate(Document, DocumentContent)
        .exists()
    )


def available():
    return (
        Document.status == "extracted",
        Document.trashed_at.is_(None),
        Document.purge_pending.is_(False),
    )


def previous(db, doc_id, revision):
    return db.execute(
        select(Chunk.position, Chunk.end_char, Chunk.final)
        .where(
            Chunk.document_id == doc_id,
            Chunk.text_revision == revision,
            Chunk.model_version == e5.MODEL,
        )
        .order_by(Chunk.position.desc())
        .limit(1)
    ).first()


def step(factory, encode):
    stmt = (
        select(Document.id, Document.owner_id, DocumentContent.text, DocumentContent.meta)
        .join(DocumentContent, DocumentContent.document_id == Document.id)
        .where(*available(), ~complete())
        .order_by(Document.id)
        .limit(1)
    )
    with factory() as db:
        row = db.execute(stmt).first()
        if row is None:
            return False
        doc_id, owner, text, meta = row
        revision = sha256(text.encode()).hexdigest()
        prev = previous(db, doc_id, revision)
    cursor = prev.end_char if prev else 0
    position = prev.position + 1 if prev else 0
    parts = list(islice(spans(text, meta.get("page_starts", []), cursor), BATCH + 1))
    if not parts:
        return False
    vectors = encode(["passage: " + text[start:end] for start, end, _ in parts[:BATCH]])
    if not np.isfinite(vectors).all() or vectors.shape != (min(BATCH, len(parts)), 384):
        raise ValueError("Invalid E5 output")
    # Do not keep a database connection while running ONNX. Recheck under the document lock.
    with factory() as db:
        doc = db.scalar(
            select(Document)
            .where(Document.id == doc_id, Document.owner_id == owner, *available())
            .with_for_update()
        )
        if doc is None:
            return True
        content = db.get(DocumentContent, doc_id)
        if content is None or content.text != text or previous(db, doc_id, revision) != prev:
            return True
        if not prev:
            db.execute(delete(Chunk).where(Chunk.document_id == doc_id))
            content.meta = {**content.meta, "text_revision": revision}
        for i, (start, end, page) in enumerate(parts[:BATCH]):
            db.add(
                Chunk(
                    document_id=doc_id,
                    position=position + i,
                    owner_id=owner,
                    text_revision=revision,
                    model_version=e5.MODEL,
                    start_char=start,
                    end_char=end,
                    page=page,
                    final=i == len(parts) - 1,
                    embedding=vectors[i].tolist(),
                )
            )
        db.commit()
    return True


def distance_available(db):
    return (
        db.get_bind().dialect.name == "postgresql"
        and db.scalar(select(func.to_regtype("public.vector"))) is not None
    )


class Vector(UserDefinedType):
    cache_ok = True

    def get_col_spec(self, **kwargs):
        return "public.vector"


def search(db, owner, query, mode, encode, *, document_id=None):
    pg = db.get_bind().dialect.name == "postgresql"
    vector = encode(["query: " + query])[0]
    score = Chunk.embedding
    if pg:
        # Bound real[] storage keeps keyword-only databases independent of the extension.
        score = 1 - func.public.cosine_distance(
            cast(Chunk.embedding, Vector()), cast(json.dumps(vector.tolist()), Vector())
        )
    stmt = (
        select(
            Document.id,
            Document.filename,
            Chunk.position,
            Chunk.page,
            Chunk.start_char,
            Chunk.end_char,
            Chunk.text_revision,
            func.substr(
                DocumentContent.text, Chunk.start_char + 1, Chunk.end_char - Chunk.start_char
            ).label("excerpt"),
            score.label("similarity"),
        )
        .select_from(Document)
        .join(DocumentContent, DocumentContent.document_id == Document.id)
        .join(Chunk, Chunk.document_id == Document.id)
        .where(
            Document.owner_id == owner,
            Document.id == document_id if document_id is not None else True,
            Chunk.owner_id == owner,
            *available(),
            *current(Chunk),
            complete(),
        )
        .order_by(Document.id, Chunk.position)
        .limit(5001)
    )
    rows = db.execute(stmt).all()
    if len(rows) > 5000:
        raise HTTPException(
            422, "Thư viện vượt giới hạn 5.000 đoạn thử nghiệm. Hãy tìm theo từ khóa."
        )
    if not rows:
        return []
    scores = np.asarray([float(r.similarity) if pg else np.dot(vector, r.similarity) for r in rows])
    cutoff = 0.85
    if mode == "hybrid":
        scores = hybrid(lexical([r.excerpt for r in rows])(query), scores)
        cutoff = 0.40
    found = {}
    for index in np.argsort(-scores, kind="stable"):
        if scores[index] < cutoff or len(found) >= 10:
            break
        row = rows[index]
        if row.id not in found:
            found[row.id] = dict(
                document_id=row.id,
                filename=row.filename,
                excerpt=row.excerpt,
                page=row.page,
                start=row.start_char,
                end=row.end_char,
                position=row.position,
                text_revision=row.text_revision,
                score=round(float(scores[index]), 4),
            )
    return list(found.values())
