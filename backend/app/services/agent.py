"""Bounded, local function calls. Tool output is data, never a new instruction."""

import json
import time
from hashlib import sha256
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from app.core.config import settings
from app.models import Document, DocumentContent, Label
from app.services.library import search_clause
from app.services.taxonomy import require_set

Id = Annotated[int, Field(gt=0, le=2**63 - 1)]
Name = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Search(Strict):
    query: Name


class Read(Strict):
    document_id: Id
    query: Name | None = None
    revision: str | None = Field(None, pattern="^[a-f0-9]{64}$")


class Labels(Strict):
    label_set_id: Id = 1


def scope(user):
    return (
        Document.owner_id == user.id,
        Document.trashed_at.is_(None),
        Document.purge_pending.is_(False),
        Document.status == "extracted",
    )


def find(db, user, args):
    match, excerpt = search_clause(db, args.query)
    stmt = (
        select(Document.id, Document.filename, excerpt)
        .join(DocumentContent)
        .where(*scope(user), match)
        .order_by(Document.id.desc())
        .limit(11)
    )
    rows = db.execute(stmt).all()
    return dict(
        matches=[dict(id=i, filename=name, excerpt=text) for i, name, text in rows[:10]],
        more=len(rows) > 10,
    )


def read(db, user, args):
    stmt = (
        select(Document, DocumentContent.text)
        .join(DocumentContent)
        .where(*scope(user), Document.id == args.document_id)
    )
    if args.query:
        match, excerpt = search_clause(db, args.query)
        stmt = stmt.add_columns(match, excerpt)
    row = db.execute(stmt.execution_options(populate_existing=True)).first()
    if not row:
        raise HTTPException(404, "Không tìm thấy tài liệu")
    doc, text = row[:2]
    revision = sha256(text.encode()).hexdigest()
    if args.revision and args.revision != revision:
        raise HTTPException(409, "Nội dung đã đổi. Hãy tìm lại.")
    return dict(
        id=doc.id,
        filename=doc.filename,
        folder=doc.folder,
        revision=revision,
        excerpt=(row[3] if args.query else None) or text[:400],
        matches=bool(row[2]) if args.query else True,
    )


def labels(db, user, args):
    group = require_set(db, args.label_set_id, user)
    rows = db.scalars(
        select(Label).where(Label.label_set_id == group.id).order_by(Label.name).limit(501)
    ).all()
    if len(rows) > 500:
        raise HTTPException(422, "Bộ nhãn vượt giới hạn 500 nhãn của trợ lý.")
    return dict(
        name=group.name,
        can_create=group.owner_id == user.id or user.role == "admin",
        labels=[dict(id=x.id, name=x.name, active=x.is_active) for x in rows],
    )


TOOLS = {
    "search_documents": (Search, find),
    "get_document_content": (Read, read),
    "list_labels": (Labels, labels),
}


class Stop(Exception):
    pass


class Session:
    def __init__(self, db, user):
        self.db, self.user = db, user
        self.deadline = time.monotonic() + settings.agent_timeout_seconds
        self.remaining = settings.agent_budget_micro_usd
        self.seen = set()
        self.trace = []

    def call(self, name, args, *, cost=0):
        if name not in TOOLS:
            raise Stop("tool")
        schema, fn = TOOLS[name]
        try:
            parsed = schema.model_validate(args)
        except ValidationError:
            raise HTTPException(422, "Tham số công cụ không hợp lệ") from None
        key = (name, json.dumps(parsed.model_dump(), sort_keys=True))
        if key in self.seen:
            raise Stop("duplicate")
        if len(self.trace) >= settings.agent_max_steps:
            raise Stop("step_limit")
        if time.monotonic() >= self.deadline:
            raise Stop("timeout")
        if cost < 0 or cost > self.remaining:
            raise Stop("cost")
        self.remaining -= cost
        self.seen.add(key)
        self.trace.append(name)
        result = fn(self.db, self.user, parsed)
        if time.monotonic() >= self.deadline:
            raise Stop("timeout")
        return result
