from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession, require_role
from app.models.label_set import LabelSet

router = APIRouter(prefix="/label-sets", tags=["label sets"])


class LabelSetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class LabelSetOut(LabelSetCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


@router.get("", response_model=list[LabelSetOut])
def list_sets(db: DbSession, user: CurrentUser):
    return db.scalars(select(LabelSet).order_by(LabelSet.id)).all()


@router.post(
    "",
    response_model=LabelSetOut,
    status_code=201,
    dependencies=[Depends(require_role("admin"))],
)
def create_set(data: LabelSetCreate, db: DbSession):
    if not data.name.strip():
        raise HTTPException(422, "Empty label set name")
    row = LabelSet(name=data.name.strip(), description=data.description)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Label set already exists")
    db.refresh(row)
    return row
