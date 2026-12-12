"""Read access to analysis results, saved reports and uploaded-document metadata (Phase 4).

Creating analysis results is reserved for the ML phase, so there is no POST here.
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.routes.deps import database, get_current_user
from app.schemas.auth import MessageResponse
from app.schemas.common import PaginatedResponse
from app.schemas.records import AnalysisResultPublic, SavedReportPublic, UploadedDocumentPublic
from app.services.analysis_service import AnalysisService
from app.services.document_service import DocumentService
from app.services.report_service import ReportService
from app.utils.db_helpers import serialize

analyses_router = APIRouter(prefix="/analyses", tags=["Analysis results"])
reports_router = APIRouter(prefix="/reports", tags=["Saved reports"])
documents_router = APIRouter(prefix="/documents", tags=["Uploaded documents"])


# ---------- analysis_results ----------
@analyses_router.get("", response_model=PaginatedResponse[AnalysisResultPublic])
def list_analyses(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), opportunity_id: Optional[str] = None,
                  user: dict = Depends(get_current_user), db: Database = Depends(database)):
    docs, total = AnalysisService(db).list(user["_id"], skip, limit, opportunity_id)
    return PaginatedResponse[AnalysisResultPublic](items=[AnalysisResultPublic(**serialize(d)) for d in docs],
                                                   total=total, skip=skip, limit=limit)


@analyses_router.get("/{analysis_id}", response_model=AnalysisResultPublic)
def get_analysis(analysis_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    return AnalysisResultPublic(**serialize(AnalysisService(db).get(user["_id"], analysis_id)))


# ---------- saved_reports ----------
@reports_router.get("", response_model=PaginatedResponse[SavedReportPublic])
def list_reports(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                 user: dict = Depends(get_current_user), db: Database = Depends(database)):
    docs, total = ReportService(db).list(user["_id"], skip, limit)
    return PaginatedResponse[SavedReportPublic](items=[SavedReportPublic(**serialize(d)) for d in docs],
                                                total=total, skip=skip, limit=limit)


@reports_router.get("/{report_id}", response_model=SavedReportPublic)
def get_report(report_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    return SavedReportPublic(**serialize(ReportService(db).get(user["_id"], report_id)))


@reports_router.delete("/{report_id}", response_model=MessageResponse)
def delete_report(report_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    ReportService(db).delete(user["_id"], report_id)
    return MessageResponse(message="Report deleted.")


# ---------- uploaded_documents ----------
@documents_router.get("", response_model=PaginatedResponse[UploadedDocumentPublic])
def list_documents(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), opportunity_id: Optional[str] = None,
                   user: dict = Depends(get_current_user), db: Database = Depends(database)):
    docs, total = DocumentService(db).list(user["_id"], skip, limit, opportunity_id)
    return PaginatedResponse[UploadedDocumentPublic](items=[UploadedDocumentPublic(**serialize(d)) for d in docs],
                                                     total=total, skip=skip, limit=limit)


@documents_router.get("/{document_id}", response_model=UploadedDocumentPublic)
def get_document(document_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    return UploadedDocumentPublic(**serialize(DocumentService(db).get(user["_id"], document_id)))


@documents_router.delete("/{document_id}", response_model=MessageResponse)
def delete_document(document_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    DocumentService(db).delete(user["_id"], document_id)
    return MessageResponse(message="Document metadata deleted.")
