"""User persistence helpers. All MongoDB access for the `users` collection lives here."""
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

from app.schemas.auth import UserPublic


class DuplicateEmailError(Exception):
    pass


def to_public(doc: dict) -> UserPublic:
    return UserPublic(id=str(doc["_id"]), full_name=doc["full_name"], email=doc["email"],
                      preferred_language=doc.get("preferred_language", "en"),
                      created_at=_aware(doc["created_at"]), updated_at=_aware(doc["updated_at"]))


def _aware(dt: datetime) -> datetime:
    # PyMongo returns naive UTC datetimes by default.
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def create_user(users: Collection, full_name: str, email: str, hashed_password: str, preferred_language: str = "en") -> dict:
    now = datetime.now(timezone.utc)
    doc = {"full_name": full_name, "email": email, "hashed_password": hashed_password,
           "preferred_language": preferred_language, "created_at": now, "updated_at": now}
    try:
        result = users.insert_one(doc)
    except DuplicateKeyError as exc:
        raise DuplicateEmailError(email) from exc
    doc["_id"] = result.inserted_id
    return doc


def find_by_email(users: Collection, email: str) -> Optional[dict]:
    return users.find_one({"email": email})


def find_by_id(users: Collection, user_id: str) -> Optional[dict]:
    try:
        oid = ObjectId(user_id)
    except (InvalidId, TypeError):
        return None
    return users.find_one({"_id": oid})
