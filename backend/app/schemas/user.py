from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    # bcrypt chỉ dùng tối đa 72 byte đầu của mật khẩu
    password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: Literal["user", "admin"]
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
