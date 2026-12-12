"""Business logic for the `opportunities` collection (student-submitted jobs, internships, hackathons)."""
import hashlib
from typing import Any

from pymongo.database import Database

from app.database import collections as C
from app.schemas.opportunity import OpportunityCreate, OpportunityUpdate
from app.services.repository import UserOwnedRepository
from app.utils.db_helpers import to_object_id, utc_now

DUPLICATE_MESSAGE = "You have already saved this opportunity."


def fingerprint(doc: dict) -> str:
    """Stable hash of the fields that identify an opportunity, used by a unique (user_id, fingerprint) index."""
    parts = [
        str(doc.get("opportunity_type") or ""),
        " ".join(str(doc.get("opportunity_title") or "").lower().split()),
        " ".join(str(doc.get("company_name") or "").lower().split()),
        str(doc.get("application_url") or "").strip().lower(),
        " ".join(str(doc.get("description") or "").lower().split()),
    ]
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def _to_storage(values: dict) -> dict:
    out = dict(values)
    if out.get("application_url") is not None:
        out["application_url"] = str(out["application_url"])
    return out


class OpportunityService:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.repo = UserOwnedRepository(db[C.OPPORTUNITIES], "Opportunity", duplicate_message=DUPLICATE_MESSAGE)

    def create(self, user_id: Any, data: OpportunityCreate) -> dict:
        doc = _to_storage(data.model_dump())
        doc["fingerprint"] = fingerprint(doc)
        doc["submitted_at"] = utc_now()
        return self.repo.insert(user_id, doc)

    def get(self, user_id: Any, opportunity_id: Any) -> dict:
        return self.repo.get(user_id, opportunity_id)

    def list(self, user_id: Any, skip: int = 0, limit: int = 20, opportunity_type: str | None = None) -> tuple[list[dict], int]:
        extra = {"opportunity_type": opportunity_type} if opportunity_type else None
        return self.repo.list(user_id, skip, limit, extra)

    def update(self, user_id: Any, opportunity_id: Any, data: OpportunityUpdate) -> dict:
        changes = _to_storage(data.model_dump(exclude_unset=True))
        current = self.repo.get(user_id, opportunity_id)  # ownership check + current values for the fingerprint
        changes["fingerprint"] = fingerprint({**current, **changes})
        return self.repo.update(user_id, opportunity_id, changes)

    def delete(self, user_id: Any, opportunity_id: Any) -> dict:
        """Delete the opportunity and the student's records that depend on it. Returns counts per collection."""
        doc = self.repo.delete(user_id, opportunity_id)
        oid = doc["_id"]
        uid = to_object_id(user_id, "user_id")
        analyses = self.db[C.ANALYSIS_RESULTS]
        analysis_ids = [a["_id"] for a in analyses.find({"user_id": uid, "opportunity_id": oid}, {"_id": 1})]
        reports = self.db[C.SAVED_REPORTS].delete_many({"user_id": uid, "analysis_id": {"$in": analysis_ids}}).deleted_count if analysis_ids else 0
        removed = analyses.delete_many({"user_id": uid, "opportunity_id": oid}).deleted_count
        documents = self.db[C.UPLOADED_DOCUMENTS].delete_many({"user_id": uid, "opportunity_id": oid}).deleted_count
        return {"opportunities": 1, "analysis_results": removed, "saved_reports": reports, "uploaded_documents": documents}
