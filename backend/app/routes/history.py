"""History and dashboard endpoints scoped to the authenticated student."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.routes.deps import database, get_current_user
from app.schemas.analysis import (
    AnalyzeResponse,
    DashboardResponse,
    HistoryListResponse,
    OpportunityCategory,
    RiskLevel,
)
from app.schemas.auth import MessageResponse
from app.services.analyze_workflow import delete_history_item, get_dashboard_summary, get_enriched_analysis, list_history

router = APIRouter(tags=["History & Dashboard"])


@router.get("/history", response_model=HistoryListResponse)
def get_history(
    q: str = Query("", max_length=150),
    opportunity_type: Optional[OpportunityCategory] = None,
    risk_level: Optional[RiskLevel] = None,
    sort: str = Query("newest", pattern="^(newest|oldest|score_desc|score_asc)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> HistoryListResponse:
    data = list_history(
        db,
        user["_id"],
        q=q,
        opportunity_type=opportunity_type,
        risk_level=risk_level,
        sort=sort,
        skip=skip,
        limit=limit,
    )
    return HistoryListResponse(**data)


@router.get("/history/{analysis_id}", response_model=AnalyzeResponse)
def get_history_detail(
    analysis_id: str,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> AnalyzeResponse:
    return AnalyzeResponse(**get_enriched_analysis(db, user["_id"], analysis_id))


@router.delete("/history/{analysis_id}", response_model=MessageResponse)
def delete_history(
    analysis_id: str,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> MessageResponse:
    delete_history_item(db, user["_id"], analysis_id)
    return MessageResponse(message="Analysis removed from history.")


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> DashboardResponse:
    return DashboardResponse(**get_dashboard_summary(db, user["_id"]))
