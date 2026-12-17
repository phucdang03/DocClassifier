from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.core.config import settings


class RequestPrediction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    label_set_id: int = Field(gt=0)


class Preview(RequestPrediction):
    text: str = Field(min_length=1, max_length=settings.max_text_chars)


class Score(BaseModel):
    label_id: int
    name: str
    probability: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    selected: bool


class Result(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    label_set_id: int
    model_version_id: int
    model_version: int
    no_features: bool
    scores: list[Score]

    @computed_field
    @property
    def predicted_label_ids(self) -> list[int]:
        return [s.label_id for s in self.scores if s.selected]


class PredictionOut(Result):
    id: int
    document_id: int
    actor_id: int | None
    text_sha256: str
    created_at: datetime
