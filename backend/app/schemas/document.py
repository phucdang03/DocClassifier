from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LabelBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    label_set_id: int


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    filename: str
    trashed_at: datetime | None = None
    purge_pending: bool = False
    folder: str | None = None
    favorite: bool = False
    snippet: str | None = None
    file_type: str
    file_size: int
    status: str
    extraction_attempts: int | None = None
    error_message: str | None
    created_at: datetime
    labels: list[LabelBrief] = []


class DocumentList(BaseModel):
    items: list[DocumentOut]
    total: int


class DocumentContentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    document_id: int
    title: str | None
    text: str
    metadata: dict = Field(validation_alias="meta")
