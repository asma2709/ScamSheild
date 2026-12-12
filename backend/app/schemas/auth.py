"""Request/response models for authentication."""
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


def _check_password_strength(p: str) -> str:
    if len(p) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if len(p.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes.")
    if not re.search(r"[A-Za-z]", p) or not re.search(r"\d", p):
        raise ValueError("Password must include at least one letter and one number.")
    return p


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str
    confirm_password: str

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        return _check_password_strength(v)

    @model_validator(mode="after")
    def match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()


class UserPublic(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    preferred_language: Literal["en", "ta"] = "en"
    created_at: datetime
    updated_at: datetime


class RegisterResponse(BaseModel):
    message: str
    user: UserPublic


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserPublic


class MessageResponse(BaseModel):
    message: str
