from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Split = Literal["train", "validation", "test"]


class DatasetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    label_set_id: int = Field(gt=0, strict=True)


class Build(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(default=42, ge=0, le=2147483647)
    validation_percent: int = Field(default=10, ge=0, lt=100)
    test_percent: int = Field(default=10, ge=0, lt=100)
    include_empty: bool = False

    @model_validator(mode="after")
    def ensure_train(self):
        if self.validation_percent + self.test_percent >= 100:
            raise ValueError("Cần dành ít nhất 1% cho train")
        return self


class DatasetOut(BaseModel):
    id: int
    name: str
    label_set_id: int


class VersionOut(BaseModel):
    id: int
    dataset_id: int
    label_set_id: int
    version: int
    status: Literal["draft", "frozen"]
    withdrawal_affected: bool
