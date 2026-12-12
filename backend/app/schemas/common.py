"""Shared Pydantic building blocks for Phase 4 database records."""
from datetime import datetime
from typing import Annotated, Generic, TypeVar

from bson import ObjectId
from pydantic import AfterValidator, BaseModel


def _check_object_id(value: str) -> str:
    if not (isinstance(value, str) and len(value) == 24 and ObjectId.is_valid(value)):
        raise ValueError("must be a valid 24-character hexadecimal ID")
    return value.lower()


ObjectIdStr = Annotated[str, AfterValidator(_check_object_id)]
"""A string that must be a valid MongoDB ObjectId (validated, kept as str in API models)."""

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    skip: int
    limit: int


class TimestampedRecord(BaseModel):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
