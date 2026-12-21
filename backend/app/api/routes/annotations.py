from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, require_role
from app.models import AnnotationEvent, DocumentAnnotation
from app.schemas.annotation import (
    AnnotationOut,
    Decision,
    History,
    Progress,
    Queue,
    Reopen,
    ReviewDetail,
    ReviewItem,
    ReviewResult,
    Status,
    Submission,
    Versioned,
)
from app.services import annotations as service
from app.services import contributions
from app.services.documents import get_accessible_document

router = APIRouter(tags=["annotations"])
base = "/documents/{document_id}/annotations/{label_set_id}"
staff = Depends(require_role("admin"))
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/annotations", response_model=Queue)
def queue(
    label_set_id: int,
    db: DbSession,
    user: CurrentUser,
    status: Status | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    """Danh sách tài liệu đã trích xuất của chính người dùng."""
    service.require_set(db, label_set_id, user)
    src = service.scoped_documents(label_set_id, user)
    query = select(src)
    if status:
        query = query.where(src.c.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = (
        db.execute(
            query.order_by(src.c.updated_at.asc().nulls_first(), src.c.document_id)
            .offset(offset)
            .limit(limit)
        )
        .mappings()
        .all()
    )
    return dict(label_set_id=label_set_id, total=total, items=rows)


@router.get("/annotations/stats", response_model=Progress)
def stats(label_set_id: int, db: DbSession, user: CurrentUser):
    service.require_set(db, label_set_id, user)
    return service.progress(db, label_set_id, user)


@router.get(base, response_model=AnnotationOut)
def detail(document_id: int, label_set_id: int, db: DbSession, user: CurrentUser):
    get_accessible_document(db, user, document_id, for_update=True)
    service.require_set(db, label_set_id, user)
    row = db.get(DocumentAnnotation, (document_id, label_set_id))
    return service.view(
        db, document_id, label_set_id, row, service.snapshot(db, document_id, label_set_id)
    )


@router.get(base + "/history", response_model=History)
def history(
    document_id: int,
    label_set_id: int,
    db: DbSession,
    user: CurrentUser,
    limit: Limit = 20,
    offset: Offset = 0,
):
    get_accessible_document(db, user, document_id)
    service.require_set(db, label_set_id, user)
    stmt = select(AnnotationEvent).where(
        AnnotationEvent.document_id == document_id, AnnotationEvent.label_set_id == label_set_id
    )
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(
        stmt.order_by(AnnotationEvent.revision.desc()).offset(offset).limit(limit)
    ).all()
    return dict(total=total, items=items)


@router.post(base + "/start", response_model=AnnotationOut)
def start(document_id: int, label_set_id: int, data: Versioned, db: DbSession, user: CurrentUser):
    doc = get_accessible_document(db, user, document_id, for_update=True)
    return service.transition(db, doc, label_set_id, user, "start", data.expected_revision)


@router.post(base + "/submit", response_model=AnnotationOut)
def submit(document_id: int, label_set_id: int, data: Submission, db: DbSession, user: CurrentUser):
    doc = get_accessible_document(db, user, document_id, for_update=True)
    return service.transition(
        db,
        doc,
        label_set_id,
        user,
        "submit",
        data.expected_revision,
        confirm_empty=data.confirm_empty,
        share_for_training=data.share_for_training,
    )


@router.get("/reviews", response_model=list[ReviewItem], dependencies=[staff])
def reviews(
    label_set_id: int, db: DbSession, user: CurrentUser, limit: Limit = 20, offset: Offset = 0
):
    service.require_set(db, label_set_id, user)
    stmt = service.shared_submissions(label_set_id, user)
    return (
        db.execute(
            stmt.order_by(AnnotationEvent.occurred_at, AnnotationEvent.document_id)
            .offset(offset)
            .limit(limit)
        )
        .mappings()
        .all()
    )


@router.get("/reviews/{document_id}", response_model=ReviewDetail, dependencies=[staff])
def review_detail(document_id: int, label_set_id: int, db: DbSession, user: CurrentUser):
    doc = service.review_document(db, user, document_id, label_set_id)
    row = contributions.pending(db, doc.id, label_set_id)
    submission, text = service.shared_content(db, doc, label_set_id, row.revision)
    return dict(
        document_id=doc.id,
        revision=row.revision,
        text=text,
        labels=[entry["name"] for entry in submission.labels],
    )


@router.post(base + "/review", response_model=ReviewResult, dependencies=[staff])
def review(document_id: int, label_set_id: int, data: Decision, db: DbSession, user: CurrentUser):
    doc = service.review_document(db, user, document_id, label_set_id)
    return service.transition(
        db, doc, label_set_id, user, data.decision, data.expected_revision, note=data.note
    )


@router.post(base + "/reopen", response_model=AnnotationOut)
def reopen(document_id: int, label_set_id: int, data: Reopen, db: DbSession, user: CurrentUser):
    doc = get_accessible_document(db, user, document_id, for_update=True)
    return service.transition(
        db, doc, label_set_id, user, "reopen", data.expected_revision, note=data.note
    )


@router.post(base + "/withdraw", response_model=AnnotationOut)
def withdraw(
    document_id: int, label_set_id: int, data: Versioned, db: DbSession, user: CurrentUser
):
    """Withdraw all training permission for this document and label set."""
    get_accessible_document(db, user, document_id)
    contributions.lock_set(db, label_set_id)
    doc = get_accessible_document(db, user, document_id, for_update=True)
    return service.transition(db, doc, label_set_id, user, "withdraw", data.expected_revision)
