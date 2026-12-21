"""Cập nhật nhãn hiện hành và lịch sử theo từng bộ."""

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.annotation import DocumentAnnotation
from app.models.document import Document
from app.models.document_label import DocumentLabel
from app.models.label import Label
from app.models.user import User
from app.services import annotations
from app.services.taxonomy import accessible_ids


def list_document_labels(
    db: Session, document_id: int, label_set_id: int | None = None
) -> list[dict]:
    rows = db.execute(
        select(
            Label.id.label("label_id"),
            Label.name,
            Label.label_set_id,
            DocumentLabel.source,
            DocumentLabel.labeled_by,
            DocumentLabel.labeled_at,
        )
        .join(DocumentLabel, DocumentLabel.label_id == Label.id)
        .where(DocumentLabel.document_id == document_id)
        .where(True if label_set_id is None else Label.label_set_id == label_set_id)
        .order_by(Label.name)
    ).all()
    return [dict(row._mapping) for row in rows]


def set_document_labels(
    db: Session,
    document: Document,
    label_ids: list[int],
    user: User,
    label_set_id: int | None = None,
    expected_revision: int | None = None,
    *,
    commit: bool = True,
    prediction_id: int | None = None,
    note: str | None = None,
) -> list[dict]:
    """Đặt tập nhãn của tài liệu đúng bằng label_ids (thay thế toàn bộ).

    - Idempotent: gửi lại cùng danh sách thì không có gì thay đổi.
    - Nguyên tử: lỗi ở bất kỳ label nào thì không thay đổi gì cả.
    - Nhãn giữ nguyên thì giữ nguyên người gán và thời điểm gán ban đầu.
    Caller phải khóa dòng tài liệu (for_update) để các request song song xếp hàng.
    """
    if expected_revision is not None:
        if label_set_id is None:
            raise HTTPException(422, "Cần label_set_id khi dùng expected_revision")
        annotations.check_revision(
            db.get(DocumentAnnotation, (document.id, label_set_id)), expected_revision
        )
    wanted = set(label_ids)
    labels = (
        {
            label.id: label
            for label in db.scalars(
                select(Label)
                .where(Label.id.in_(wanted), Label.label_set_id.in_(accessible_ids(user)))
                .order_by(Label.id)
                .with_for_update(read=True)
            )
        }
        if wanted
        else {}
    )

    unknown = sorted(wanted - labels.keys())
    if unknown:
        raise HTTPException(422, f"Label không tồn tại: {unknown}")

    if label_set_id is not None and any(
        label.label_set_id != label_set_id for label in labels.values()
    ):
        raise HTTPException(422, "Label belongs to another label set")
    assigned = (
        select(DocumentLabel.label_id, Label.label_set_id)
        .join(Label, Label.id == DocumentLabel.label_id)
        .where(DocumentLabel.document_id == document.id)
    )
    if label_set_id is not None:
        assigned = assigned.where(Label.label_set_id == label_set_id)
    current = dict(db.execute(assigned).all())
    to_add = wanted - current.keys()
    to_remove = current.keys() - wanted
    changed_sets = {labels[key].label_set_id for key in to_add} | {
        current[key] for key in to_remove
    }

    # Label đã tắt không được gán MỚI; nhãn đã gán từ trước vẫn được giữ.
    disabled = sorted(i for i in to_add if not labels[i].is_active)
    if disabled:
        raise HTTPException(422, f"Label đã bị tắt, không thể gán thêm: {disabled}")

    if to_remove:
        db.execute(
            delete(DocumentLabel).where(
                DocumentLabel.document_id == document.id,
                DocumentLabel.label_id.in_(to_remove),
            )
        )
    db.add_all(
        DocumentLabel(document_id=document.id, label_id=i, labeled_by=user.id)
        for i in sorted(to_add)
    )
    db.flush()
    if prediction_id is not None:
        # An explicit AI save is auditable even when the selected set is unchanged.
        if label_set_id is None:
            raise HTTPException(422, "Cần bộ nhãn cho dự đoán")
        changed_sets.add(label_set_id)
    for sid in sorted(changed_sets):
        annotations.draft(
            db,
            document.id,
            sid,
            user.id,
            annotations.snapshot(db, document.id, sid),
            "feedback_saved" if prediction_id is not None else "labels_changed",
            prediction_id=prediction_id,
            note=note,
        )
    if commit:
        db.commit()
    else:
        db.flush()
    db.expire(document, ["labels"])  # quan hệ viewonly cần nạp lại
    return list_document_labels(db, document.id, label_set_id)
