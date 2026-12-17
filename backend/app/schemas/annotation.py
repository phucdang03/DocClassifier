from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Status = Literal["pending", "in_progress", "completed", "approved", "rejected"]


class Versioned(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    expected_revision: int = Field(ge=0, strict=True)


class Submission(Versioned):
    confirm_empty: bool = Field(default=False, strict=True)


class Decision(Versioned):
    decision: Literal["approve", "reject"]
    note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def needs_reason(self):
        if self.decision == "reject" and not self.note:
            raise ValueError("Cần ghi lý do trả lại")
        return self


class Reopen(Versioned):
    note: str = Field(min_length=1, max_length=2000)


class LabelSnapshot(BaseModel):
    label_id: int
    name: str
    source: Literal["manual", "imported", "legacy"]
    labeled_by: int | None


class AnnotationOut(BaseModel):
    document_id: int
    label_set_id: int
    revision: int
    status: Status
    annotated_by: int | None = None
    completed_by: int | None = None
    completed_at: datetime | None = None
    reviewed_by: int | None = None
    reviewed_at: datetime | None = None
    review_note: str | None = None
    updated_at: datetime | None = None
    confirmed_empty: bool = False
    labels: list[LabelSnapshot]


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    revision: int
    prediction_id: int | None
    action: str
    status: Status
    actor_id: int | None
    occurred_at: datetime
    note: str | None
    confirmed_empty: bool
    labels: list[LabelSnapshot]


class History(BaseModel):
    total: int
    items: list[EventOut]


class QueueItem(BaseModel):
    document_id: int
    filename: str
    status: Status
    revision: int
    confirmed_empty: bool
    updated_at: datetime | None
    completed_by: int | None


class Queue(BaseModel):
    label_set_id: int
    total: int
    items: list[QueueItem]


class Progress(BaseModel):
    label_set_id: int
    total: int
    pending: int
    in_progress: int
    completed: int
    rejected: int
    approved: int
    approved_empty: int
