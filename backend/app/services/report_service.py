"""Business logic for the `saved_reports` collection."""
from typing import Any

from pymongo.database import Database

from app.database import collections as C
from app.schemas.records import SavedReportCreate
from app.services.repository import UserOwnedRepository


class ReportService:
    def __init__(self, db: Database) -> None:
        self.repo = UserOwnedRepository(db[C.SAVED_REPORTS], "Saved report",
                                        duplicate_message="You have already saved a report for this analysis.")
        self.analyses = UserOwnedRepository(db[C.ANALYSIS_RESULTS], "Analysis result", sort_field="analyzed_at", has_updated_at=False)

    def create(self, user_id: Any, data: SavedReportCreate) -> dict:
        analysis = self.analyses.get(user_id, data.analysis_id)  # 404 if missing or not theirs
        doc = data.model_dump()
        doc["analysis_id"] = analysis["_id"]
        return self.repo.insert(user_id, doc)

    def get(self, user_id: Any, report_id: Any) -> dict:
        return self.repo.get(user_id, report_id)

    def list(self, user_id: Any, skip: int = 0, limit: int = 20) -> tuple[list[dict], int]:
        return self.repo.list(user_id, skip, limit)

    def rename(self, user_id: Any, report_id: Any, report_title: str) -> dict:
        return self.repo.update(user_id, report_id, {"report_title": report_title})

    def delete(self, user_id: Any, report_id: Any) -> dict:
        return self.repo.delete(user_id, report_id)
