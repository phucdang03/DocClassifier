from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.models import LabelSet, User
from app.services.taxonomy import clean, ensure_unique, visible

router = APIRouter(prefix="/label-sets", tags=["label sets"])


class LabelSetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    scope: Literal["personal", "shared"] | None = None
    _clean = field_validator("name", mode="before")(lambda v: clean(v) if isinstance(v, str) else v)


class LabelSetOut(BaseModel):
    id: int
    name: str
    description: str | None
    scope: Literal["personal", "shared"]


def present(row):
    return LabelSetOut(
        id=row.id,
        name=row.name,
        description=row.description,
        scope="shared" if row.owner_id is None else "personal",
    )


@router.get("")
def list_sets(db: DbSession, user: CurrentUser) -> list[LabelSetOut]:
    return [
        present(row)
        for row in db.scalars(select(LabelSet).where(visible(user)).order_by(LabelSet.id))
    ]


@router.post("", status_code=201)
def create_set(data: LabelSetCreate, db: DbSession, user: CurrentUser) -> LabelSetOut:
    # Legacy admin clients created shared sets.
    shared = data.scope == "shared" or (data.scope is None and user.role == "admin")
    if shared and user.role != "admin":
        raise HTTPException(403, "Chỉ Admin được tạo bộ nhãn chung")
    owner = None if shared else user.id
    # Serialize normalized comparisons in this namespace, including the first insert.
    lock = (
        select(LabelSet.id).where(LabelSet.id == 1)
        if shared
        else select(User.id).where(User.id == owner)
    )
    db.scalar(lock.with_for_update(key_share=True))
    ensure_unique(db, select(LabelSet.name).where(LabelSet.owner_id == owner), data.name)
    row = LabelSet(name=data.name, description=data.description, owner_id=owner)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Tên bộ nhãn đã tồn tại")
    return present(row)
