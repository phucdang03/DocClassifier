from datetime import datetime

from pydantic import BaseModel, Field, PositiveInt


class DocumentLabelsUpdate(BaseModel):
    """Danh sách label đầy đủ mong muốn của tài liệu (thay thế toàn bộ)."""

    expected_revision: int | None = Field(default=None, ge=0)
    label_ids: list[PositiveInt] = Field(max_length=200)


class DocumentLabelOut(BaseModel):
    label_set_id: int
    label_id: int
    name: str
    labeled_by: int | None
    labeled_at: datetime
    source: str
