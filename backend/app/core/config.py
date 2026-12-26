from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True, env_file=".env", extra="ignore")

    agent_max_steps: int = Field(default=12, ge=1, le=32)
    agent_timeout_seconds: float = Field(default=8, gt=0, le=60)
    agent_budget_micro_usd: int = Field(default=0, ge=0)
    lab_log_group: str = ""
    database_url: str
    e5_dir: Path | None = None
    llm_enabled: bool = False
    llm_api_key: str = Field(default="", repr=False)
    llm_input_usd_per_million: float = Field(default=0, ge=0, le=1000)
    llm_output_usd_per_million: float = Field(default=0, ge=0, le=1000)
    llm_daily_micro_usd: int = Field(default=0, ge=0, le=1000000000)
    llm_daily_calls: int = Field(default=0, ge=0, le=100000)
    llm_timeout_seconds: int = Field(default=15, ge=1, le=60)
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: list[str] = ["http://localhost:5173"]

    inline_extraction: bool = False
    extraction_timeout_seconds: int = Field(default=1800, ge=1)

    # Upload & trích xuất
    original_store: Literal["disk", "s3"] = "disk"
    s3_region: str = ""
    s3_bucket: str = ""
    storage_dir: Path = Path("storage")  # file lưu tại <storage_dir>/uploads/
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB
    max_pdf_pages: int = 300  # chỉ đọc tối đa số trang này
    max_text_chars: int = 2_000_000  # cắt bớt text vượt ngưỡng này

    @model_validator(mode="after")
    def check_lab(self):
        if self.lab_log_group:
            from sqlalchemy.engine import make_url

            url = make_url(self.database_url)
            if (
                url.drivername != "postgresql+psycopg"
                or url.query.get("sslmode") != "verify-full"
                or url.query.get("sslrootcert") != "/run/rds-ca.pem"
            ):
                raise ValueError("Lab requires verified RDS TLS")
        return self


settings = Settings()
