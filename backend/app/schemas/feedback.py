from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.annotation import Versioned
from app.schemas.training import TrainConfig


class Feedback(Versioned):
    share_for_training: bool = Field(default=False, strict=True)
    confirm_empty: bool = Field(default=False, strict=True)
    decision: Literal["accept", "correct"]
    label_ids: list[Annotated[int, Field(strict=True, gt=0)]] | None = None
    note: str | None = Field(None, min_length=1, max_length=2000)

    @model_validator(mode="after")
    def check_labels(self):
        if (self.decision == "correct") != (self.label_ids is not None):
            raise ValueError("Chỉ gửi label_ids khi sửa dự đoán")
        return self


class Retrain(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    include_empty: bool = False
    training: TrainConfig | None = None
