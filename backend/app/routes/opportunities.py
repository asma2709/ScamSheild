"""Opportunity endpoints. Every operation is scoped to the authenticated student."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from pymongo.database import Database

from app.routes.deps import database, get_current_user
from app.schemas.common import PaginatedResponse
from app.schemas.opportunity import OpportunityCreate, OpportunityPublic, OpportunityType, OpportunityUpdate
from app.services.opportunity_service import OpportunityService
from app.utils.db_helpers import serialize

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])


class DeleteResponse(BaseModel):
    message: str
    deleted: dict[str, int]


def _service(db: Database = Depends(database)) -> OpportunityService:
    return OpportunityService(db)


@router.post("", response_model=OpportunityPublic, status_code=status.HTTP_201_CREATED)
def create_opportunity(body: OpportunityCreate, user: dict = Depends(get_current_user),
                       svc: OpportunityService = Depends(_service)) -> OpportunityPublic:
    return OpportunityPublic(**serialize(svc.create(user["_id"], body)))


@router.get("", response_model=PaginatedResponse[OpportunityPublic])
def list_opportunities(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                       opportunity_type: Optional[OpportunityType] = None,
                       user: dict = Depends(get_current_user), svc: OpportunityService = Depends(_service)):
    docs, total = svc.list(user["_id"], skip, limit, opportunity_type)
    return PaginatedResponse[OpportunityPublic](items=[OpportunityPublic(**serialize(d)) for d in docs],
                                                total=total, skip=skip, limit=limit)


@router.get("/{opportunity_id}", response_model=OpportunityPublic)
def get_opportunity(opportunity_id: str, user: dict = Depends(get_current_user),
                    svc: OpportunityService = Depends(_service)) -> OpportunityPublic:
    return OpportunityPublic(**serialize(svc.get(user["_id"], opportunity_id)))


@router.patch("/{opportunity_id}", response_model=OpportunityPublic)
def update_opportunity(opportunity_id: str, body: OpportunityUpdate, user: dict = Depends(get_current_user),
                       svc: OpportunityService = Depends(_service)) -> OpportunityPublic:
    return OpportunityPublic(**serialize(svc.update(user["_id"], opportunity_id, body)))


@router.delete("/{opportunity_id}", response_model=DeleteResponse)
def delete_opportunity(opportunity_id: str, user: dict = Depends(get_current_user),
                       svc: OpportunityService = Depends(_service)) -> DeleteResponse:
    counts = svc.delete(user["_id"], opportunity_id)
    return DeleteResponse(message="Opportunity deleted.", deleted=counts)
