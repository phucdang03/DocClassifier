from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.routes import analysis, discovery
from app.schemas.document_label import DocumentLabelOut, DocumentLabelsUpdate
from app.services import document_labels as labels_service
from app.services import documents as documents_service
from app.services.taxonomy import require_set

router = APIRouter(prefix="/documents", tags=["document labels"])
router.include_router(discovery.router)
router.include_router(analysis.router)


@router.get("/{document_id}/labels", response_model=list[DocumentLabelOut])
def get_document_labels(
    document_id: int, db: DbSession, user: CurrentUser, label_set_id: int | None = None
):
    document = documents_service.get_accessible_document(db, user, document_id)
    if label_set_id is not None:
        require_set(db, label_set_id, user)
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
    if label_set_id is not None:
        require_set(db, label_set_id, user)
    return labels_service.set_document_labels(
        db, document, data.label_ids, user, label_set_id, data.expected_revision
    )
