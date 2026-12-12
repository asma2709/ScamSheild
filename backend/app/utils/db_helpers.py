"""Small helpers shared by the service layer: ObjectId parsing, UTC timestamps, document serialisation."""
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.services.exceptions import InvalidObjectIdError


def utc_now() -> datetime:
    """Current time in UTC, truncated to milliseconds (MongoDB's precision) so stored and returned values match."""
    now = datetime.now(timezone.utc)
    return now.replace(microsecond=(now.microsecond // 1000) * 1000)


def as_aware(dt: datetime) -> datetime:
    """PyMongo returns naive UTC datetimes by default; mark them as UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def to_object_id(value: Any, field: str = "id") -> ObjectId:
    """Convert a 24-character hex string (or ObjectId) to ObjectId, or raise InvalidObjectIdError."""
    if isinstance(value, ObjectId):
        return value
    if isinstance(value, str) and ObjectId.is_valid(value) and len(value) == 24:
        try:
            return ObjectId(value)
        except (InvalidId, TypeError):
            pass
    raise InvalidObjectIdError(field)


def serialize(doc: dict) -> dict:
    """Return a JSON-friendly copy: `_id` becomes `id`, ObjectIds become strings, datetimes become UTC-aware."""
    out: dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            out["id"] = str(value)
        else:
            out[key] = _convert(value)
    return out


def _convert(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return as_aware(value)
    if isinstance(value, list):
        return [_convert(v) for v in value]
    if isinstance(value, dict):
        return {k: _convert(v) for k, v in value.items()}
    return value
