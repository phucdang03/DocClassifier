from fastapi import APIRouter, HTTPException

from app.api.deps import CurrentUser, DbSession
from app.models.label_set import LabelSet
from app.schemas.document_label import DocumentLabelOut, DocumentLabelsUpdate
from app.services import document_labels as labels_service
from app.services import documents as documents_service

router = APIRouter(prefix="/documents", tags=["document labels"])


@router.get("/{document_id}/labels", response_model=list[DocumentLabelOut])
def get_document_labels(
    document_id: int, db: DbSession, user: CurrentUser, label_set_id: int | None = None
):
    document = documents_service.get_accessible_document(db, user, document_id)
    return labels_service.list_document_labels(db, document.id, label_set_id)


@router.put("/{document_id}/labels", response_model=list[DocumentLabelOut])
def set_document_labels(
    document_id: int,
    data: DocumentLabelsUpdate,
    db: DbSession,
    user: CurrentUser,
    label_set_id: int | None = None,
):
    """Thay nhãn trong bộ được chọn hoặc trên toàn tài liệu nếu bỏ label_set_id. Các bản đã chia sẻ giữ nguyên nhãn của lần gửi."""
    document = documents_service.get_accessible_document(db, user, document_id, for_update=True)
    if label_set_id is not None and db.get(LabelSet, label_set_id) is None:
        raise HTTPException(404, "Label set not found")
    return labels_service.set_document_labels(
        db, document, data.label_ids, user, label_set_id, data.expected_revision
    )
