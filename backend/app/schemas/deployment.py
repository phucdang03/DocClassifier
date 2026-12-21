from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    expected_revision: int = Field(ge=0)
    note: str = Field(min_length=1, max_length=500)


class Deploy(Change):
    model_id: int = Field(gt=0)


class State(BaseModel):
    label_set_id: int
    revision: int
    active_id: int | None


class DeploymentStatus(State):
    withdrawal_affected: bool = False


class Event(State):
    model_config = ConfigDict(from_attributes=True)
    previous_id: int | None
    action: str
    note: str
    actor_id: int | None
    created_at: datetime
