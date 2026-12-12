"""Read access to analysis results, saved reports and uploaded-document metadata (Phase 4).

Creating analysis results is reserved for the ML phase, so there is no POST here.
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import PlainTextResponse
from pymongo.database import Database

from app.routes.deps import database, get_current_user
from app.schemas.analysis import SaveReportRequest, SavedReportRich, UpdateReportRequest
from app.schemas.auth import MessageResponse
from app.schemas.common import PaginatedResponse
from app.schemas.records import AnalysisResultPublic, UploadedDocumentPublic
from app.services.analysis_service import AnalysisService
from app.services.analyze_workflow import delete_history_item, enrich_saved_report, get_enriched_analysis, save_report_for_user
from app.services.document_service import DocumentService
from app.services.report_service import ReportService
from app.utils.db_helpers import serialize, to_object_id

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


@analyses_router.delete("/{analysis_id}", response_model=MessageResponse)
def delete_analysis(analysis_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    delete_history_item(db, user["_id"], analysis_id)
    return MessageResponse(message="Analysis deleted.")


# ---------- saved_reports ----------
@reports_router.post("", response_model=SavedReportRich, status_code=status.HTTP_201_CREATED)
def create_report(
    body: SaveReportRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> SavedReportRich:
    return SavedReportRich(**save_report_for_user(db, user["_id"], analysis_id=body.analysis_id, title=body.title, notes=body.notes))


@reports_router.get("", response_model=PaginatedResponse[SavedReportRich])
def list_reports(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                 user: dict = Depends(get_current_user), db: Database = Depends(database)):
    docs, total = ReportService(db).list(user["_id"], skip, limit)
    uid = to_object_id(user["_id"], "user_id")
    items = [SavedReportRich(**enrich_saved_report(db, uid, d)) for d in docs]
    return PaginatedResponse[SavedReportRich](items=items, total=total, skip=skip, limit=limit)


@reports_router.get("/{report_id}", response_model=SavedReportRich)
def get_report(report_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    doc = ReportService(db).get(user["_id"], report_id)
    uid = to_object_id(user["_id"], "user_id")
    return SavedReportRich(**enrich_saved_report(db, uid, doc))


@reports_router.patch("/{report_id}", response_model=SavedReportRich)
def update_report(
    report_id: str,
    body: UpdateReportRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> SavedReportRich:
    changes = {"title": body.title, "report_title": body.title}
    if body.notes is not None:
        changes["notes"] = body.notes.strip() or None
    updated = ReportService(db).repo.update(user["_id"], report_id, changes)
    uid = to_object_id(user["_id"], "user_id")
    return SavedReportRich(**enrich_saved_report(db, uid, updated))


@reports_router.get("/{report_id}/download", response_class=PlainTextResponse)
def download_report(report_id: str, user: dict = Depends(get_current_user), db: Database = Depends(database)):
    doc = ReportService(db).get(user["_id"], report_id)
    analysis = get_enriched_analysis(db, user["_id"], str(doc["analysis_id"]))
    title = doc.get("title") or doc.get("report_title") or analysis["title"]
    lines = [
        "SCAMSHIELD AI - SAVED SECURITY REPORT",
        "=====================================",
        f"Report Title: {title}",
        f"Category: {analysis['opportunity_type'].title()}",
        f"Prediction: {analysis['prediction']}",
        f"Risk Score: {analysis['risk_score']}/100 ({analysis['risk_level'].upper()} RISK)",
        "",
        "EXPLANATION:",
        analysis["explanation"],
        "",
        "EVIDENCE:",
        *([f"- {e}" for e in analysis.get("evidence", [])] or ["- None detected"]),
        "",
        "NEXT STEPS:",
        *[f"- {s}" for s in analysis.get("next_steps", [])],
    ]
    return PlainTextResponse(
        "\n".join(lines),
        headers={"Content-Disposition": f'attachment; filename="scamshield-report-{report_id}.txt"'},
    )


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
