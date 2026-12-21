from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.taxonomy import clean


def _clean_name(value: str) -> str:
    value = clean(value)  # bỏ khoảng trắng thừa
    if len(value) > 100:
        raise ValueError("Tên quá dài")
    if not value:
        raise ValueError("Tên label không được để trống")
    return value


class LabelCreate(BaseModel):
    label_set_id: int = Field(default=1, gt=0)
    name: str = Field(max_length=100)
    description: str | None = None
    threshold: float = Field(default=0.5, ge=0, le=1)
    is_active: bool = True

    _normalize_name = field_validator("name")(_clean_name)


class LabelUpdate(BaseModel):
    """Cập nhật một phần: chỉ field nào được gửi lên mới bị đổi."""

    name: str | None = Field(default=None, max_length=100)
    description: str | None = None
    threshold: float | None = Field(default=None, ge=0, le=1)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def _normalize_name(cls, value: str | None) -> str | None:
        return None if value is None else _clean_name(value)


class LabelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label_set_id: int
    name: str
    description: str | None
    threshold: float
    is_active: bool
    created_at: datetime


class LabelStat(BaseModel):
    label_set_id: int
    label_id: int
    name: str
    is_active: bool
    labeled_documents: int  # số tài liệu đã trích xuất xong và được gán label này


class LabelStats(BaseModel):
    total_extracted_documents: int
    unlabeled_documents: int  # đã trích xuất nhưng chưa có label nào
    labels: list[LabelStat]
