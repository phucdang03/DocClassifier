"""Shared sets are readable by everyone. A private set belongs to one account."""

from unicodedata import normalize

from fastapi import HTTPException
from sqlalchemy import select

from app.models import LabelSet


def clean(value):
    return " ".join(normalize("NFKC", value).split())


def visible(user):
    return LabelSet.owner_id.is_(None) | (LabelSet.owner_id == user.id)


def accessible_ids(user):
    return select(LabelSet.id).where(visible(user))


def require_set(db, sid, user, *, write=False):
    stmt = select(LabelSet).where(LabelSet.id == sid, visible(user))
    row = db.scalar(stmt.with_for_update(key_share=True) if write else stmt)
    if row is None:
        raise HTTPException(404, "Không tìm thấy bộ nhãn")
    if write and row.owner_id is None and user.role != "admin":
        raise HTTPException(403, "Chỉ Admin được sửa bộ nhãn chung")
    return row


def ensure_unique(db, query, name):
    key = clean(name).casefold()
    if any(clean(existing).casefold() == key for existing in db.scalars(query)):
        raise HTTPException(409, "Tên đã tồn tại trong phạm vi này")
