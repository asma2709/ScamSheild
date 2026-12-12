"""Storage for ML analysis results. Phase 4 prepares the collection only; no predictions are generated here."""
from typing import Any

from pymongo.database import Database

from app.database import collections as C
from app.schemas.records import AnalysisResultCreate
from app.services.repository import UserOwnedRepository
from app.utils.db_helpers import to_object_id


class AnalysisService:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.repo = UserOwnedRepository(db[C.ANALYSIS_RESULTS], "Analysis result", sort_field="analyzed_at", has_updated_at=False)
        self.opportunities = UserOwnedRepository(db[C.OPPORTUNITIES], "Opportunity")

    def create_analysis_result(self, user_id: Any, data: AnalysisResultCreate) -> dict:
        """Store a model's output for one of the student's own opportunities (for the ML phase)."""
        opportunity = self.opportunities.get(user_id, data.opportunity_id)  # 404 if missing or not theirs
        doc = data.model_dump()
        doc["opportunity_id"] = opportunity["_id"]
        return self.repo.insert(user_id, doc, timestamp_fields=("analyzed_at",))

    def get(self, user_id: Any, analysis_id: Any) -> dict:
        return self.repo.get(user_id, analysis_id)

    def list(self, user_id: Any, skip: int = 0, limit: int = 20, opportunity_id: Any = None) -> tuple[list[dict], int]:
        extra = {"opportunity_id": to_object_id(opportunity_id, "opportunity_id")} if opportunity_id else None
        return self.repo.list(user_id, skip, limit, extra)
