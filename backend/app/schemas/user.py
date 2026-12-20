from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    email: EmailStr
    # bcrypt chỉ dùng tối đa 72 byte đầu của mật khẩu
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def valid_length(cls, value):
        if len(value.encode()) > 72:
            raise ValueError("Mật khẩu tối đa 72 byte UTF-8")
        return value


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: Literal["user", "admin"]
    created_at: datetime


class Token(BaseModel):
    session_id: str
    access_token: str
    token_type: str = "bearer"
