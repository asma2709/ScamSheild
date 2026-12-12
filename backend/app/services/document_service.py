"""Metadata for uploaded screenshots/PDFs. File bytes are NOT stored in MongoDB (OCR comes in a later phase)."""
from typing import Any

from pymongo.database import Database

from app.database import collections as C
from app.schemas.records import UploadedDocumentCreate
from app.services.repository import UserOwnedRepository
from app.utils.db_helpers import to_object_id


class DocumentService:
    def __init__(self, db: Database) -> None:
        self.repo = UserOwnedRepository(db[C.UPLOADED_DOCUMENTS], "Document", sort_field="uploaded_at", has_updated_at=False)
        self.opportunities = UserOwnedRepository(db[C.OPPORTUNITIES], "Opportunity")

    def create(self, user_id: Any, data: UploadedDocumentCreate) -> dict:
        doc = data.model_dump()
        if data.opportunity_id is not None:
            doc["opportunity_id"] = self.opportunities.get(user_id, data.opportunity_id)["_id"]
        return self.repo.insert(user_id, doc, timestamp_fields=("uploaded_at",))

    def get(self, user_id: Any, document_id: Any) -> dict:
        return self.repo.get(user_id, document_id)

    def list(self, user_id: Any, skip: int = 0, limit: int = 20, opportunity_id: Any = None) -> tuple[list[dict], int]:
        extra = {"opportunity_id": to_object_id(opportunity_id, "opportunity_id")} if opportunity_id else None
        return self.repo.list(user_id, skip, limit, extra)

    def delete(self, user_id: Any, document_id: Any) -> dict:
        return self.repo.delete(user_id, document_id)
