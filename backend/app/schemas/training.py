from pydantic import BaseModel, ConfigDict, Field


class TrainConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    max_features: int = Field(30000, ge=1, le=100000)
    ngram_max: int = Field(2, ge=1, le=2)
    c: float = Field(1.0, gt=0, le=1000)
    threshold: float = Field(0.5, gt=0, lt=1)
    balanced: bool = True


class ModelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label_set_id: int
    dataset_version_id: int
    version: int
    status: str
    algorithm: str
    preprocessing_version: str
    config: dict
    metrics: dict
