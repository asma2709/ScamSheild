"""Generic repository for collections whose records belong to one student.

Every read, update and delete filters on BOTH `_id` and `user_id`, so one student can never
reach another student's record: a record owned by someone else behaves exactly like a missing one.
"""
from __future__ import annotations

from typing import Any, Optional

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

from app.services.exceptions import DuplicateRecordError, EmptyUpdateError, RecordNotFoundError
from app.utils.db_helpers import to_object_id, utc_now

MAX_PAGE_SIZE = 100


class UserOwnedRepository:
    def __init__(self, collection: Collection, record_name: str, sort_field: str = "created_at",
                 has_updated_at: bool = True, duplicate_message: str = "This record already exists.") -> None:
        self.collection = collection
        self.record_name = record_name
        self.sort_field = sort_field
        self.has_updated_at = has_updated_at
        self.duplicate_message = duplicate_message

    def _owner_filter(self, user_id: Any, record_id: Any, id_field: str = "id") -> dict:
        return {"_id": to_object_id(record_id, id_field), "user_id": to_object_id(user_id, "user_id")}

    def insert(self, user_id: Any, data: dict, timestamp_fields: tuple[str, ...] = ("created_at", "updated_at")) -> dict:
        now = utc_now()
        doc = {**data, "user_id": to_object_id(user_id, "user_id")}
        for name in timestamp_fields:
            doc.setdefault(name, now)
        try:
            result = self.collection.insert_one(doc)
        except DuplicateKeyError as exc:
            raise DuplicateRecordError(self.duplicate_message) from exc
        doc["_id"] = result.inserted_id
        return doc

    def get(self, user_id: Any, record_id: Any) -> dict:
        doc = self.collection.find_one(self._owner_filter(user_id, record_id))
        if doc is None:
            raise RecordNotFoundError(self.record_name)
        return doc

    def find_one(self, user_id: Any, extra_filter: dict) -> Optional[dict]:
        return self.collection.find_one({**extra_filter, "user_id": to_object_id(user_id, "user_id")})

    def list(self, user_id: Any, skip: int = 0, limit: int = 20, extra_filter: Optional[dict] = None) -> tuple[list[dict], int]:
        skip = max(0, int(skip))
        limit = max(1, min(int(limit), MAX_PAGE_SIZE))
        query = {**(extra_filter or {}), "user_id": to_object_id(user_id, "user_id")}
        total = self.collection.count_documents(query)
        cursor = self.collection.find(query).sort([(self.sort_field, -1), ("_id", -1)]).skip(skip).limit(limit)
        return list(cursor), total

    def update(self, user_id: Any, record_id: Any, changes: dict) -> dict:
        if not changes:
            raise EmptyUpdateError()
        update = {**changes}
        if self.has_updated_at:
            update["updated_at"] = utc_now()
        try:
            doc = self.collection.find_one_and_update(self._owner_filter(user_id, record_id), {"$set": update},
                                                      return_document=ReturnDocument.AFTER)
        except DuplicateKeyError as exc:
            raise DuplicateRecordError(self.duplicate_message) from exc
        if doc is None:
            raise RecordNotFoundError(self.record_name)
        return doc

    def delete(self, user_id: Any, record_id: Any) -> dict:
        doc = self.collection.find_one_and_delete(self._owner_filter(user_id, record_id))
        if doc is None:
            raise RecordNotFoundError(self.record_name)
        return doc

    def delete_many(self, user_id: Any, extra_filter: dict) -> int:
        query = {**extra_filter, "user_id": to_object_id(user_id, "user_id")}
        return self.collection.delete_many(query).deleted_count

    def ids(self, user_id: Any, extra_filter: dict) -> list[ObjectId]:
        query = {**extra_filter, "user_id": to_object_id(user_id, "user_id")}
        return [d["_id"] for d in self.collection.find(query, {"_id": 1})]
