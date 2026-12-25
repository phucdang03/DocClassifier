from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.models import Document, DocumentContent
from app.services import semantic

router = APIRouter(prefix="/semantic", tags=["search"])


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=255)
    mode: Literal["e5", "hybrid"] = "e5"


@router.get("")
def status(db: DbSession, user: CurrentUser, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if request.app.state.encoder is None:
        return dict(enabled=False)
    total, ready = db.execute(
        select(func.count(), func.count().filter(semantic.complete()))
        .select_from(Document)
        .join(DocumentContent, DocumentContent.document_id == Document.id)
        .where(Document.owner_id == user.id, *semantic.available())
    ).one()
    return dict(enabled=True, total=total, ready=ready)


@router.post("")
def find(data: Query, db: DbSession, user: CurrentUser, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    encode = request.app.state.encoder
    if encode is None:
        raise HTTPException(503, "Tìm theo nghĩa đang tắt. Hãy tìm theo từ khóa.")
    return semantic.search(db, user.id, data.query, data.mode, encode)
