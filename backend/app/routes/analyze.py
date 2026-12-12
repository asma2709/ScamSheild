"""Analysis endpoints: text, URL, and screenshot/PDF upload."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pymongo.database import Database

from app.database import collections as C
from app.middleware.rate_limit import rate_limit_analyze
from app.routes.deps import database, get_current_user
from app.schemas.analysis import (
    AnalyzeResponse,
    AnalyzeTextRequest,
    AnalyzeUrlRequest,
    OpportunityCategory,
    UploadAnalyzeResponse,
)
from app.services.analyze_workflow import run_and_store_analysis
from app.services.ocr_service import FileValidationError, extract_text_from_upload
from app.services.url_analyzer import UnsafeURLError, fetch_and_extract_url
from app.utils.db_helpers import to_object_id, utc_now

router = APIRouter(prefix="/analyze", tags=["Analysis"])


@router.post("", response_model=AnalyzeResponse, dependencies=[Depends(rate_limit_analyze)])
def analyze_text(
    body: AnalyzeTextRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> AnalyzeResponse:
    """Analyze job, internship, or hackathon text using the startup-loaded ML model and verification engine."""
    result = run_and_store_analysis(
        db,
        user["_id"],
        opportunity_type=body.opportunity_type,
        title=body.title,
        company_name=body.company_name,
        recruiter_name=body.recruiter_name,
        recruiter_email=body.recruiter_email,
        description=body.description,
        application_url=body.application_url,
        source_channel=body.source_channel or "text",
    )
    return AnalyzeResponse(**result)


@router.post("/url", response_model=AnalyzeResponse, dependencies=[Depends(rate_limit_analyze)])
async def analyze_url(
    body: AnalyzeUrlRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> AnalyzeResponse:
    """Validate a public URL (SSRF-protected), extract page content if reachable, and run ML + fraud checks."""
    try:
        fetch_meta = await fetch_and_extract_url(body.url)
    except UnsafeURLError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    extracted_title = body.title or fetch_meta.get("title") or ""
    page_text = fetch_meta.get("text") or ""
    combined_description = "\n\n".join(
        p for p in [body.description.strip(), page_text.strip(), f"Application URL: {body.url}"] if p
    )
    if len(combined_description) < 15:
        combined_description = f"Opportunity URL submitted for verification: {body.url}"

    result = run_and_store_analysis(
        db,
        user["_id"],
        opportunity_type=body.opportunity_type,
        title=extracted_title,
        company_name=body.company_name,
        recruiter_name=body.recruiter_name,
        recruiter_email=body.recruiter_email,
        description=combined_description,
        application_url=body.url,
        source_channel="url",
        extra_urls=fetch_meta.get("links") or [],
        fetch_metadata={
            "fetched": bool(fetch_meta.get("fetched")),
            "final_url": fetch_meta.get("final_url"),
            "status_code": fetch_meta.get("status_code"),
            "error": fetch_meta.get("error"),
        },
    )
    return AnalyzeResponse(**result)


@router.post("/upload", response_model=UploadAnalyzeResponse, dependencies=[Depends(rate_limit_analyze)])
async def analyze_upload(
    file: UploadFile = File(...),
    opportunity_type: OpportunityCategory = Form("job"),
    title: str = Form(""),
    company_name: str = Form(""),
    extracted_text: str = Form(""),
    extract_only: bool = Form(False),
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> UploadAnalyzeResponse:
    """Upload a screenshot or PDF, extract text (PyMuPDF / Tesseract when available), and optionally run ML analysis."""
    data = await file.read()
    filename = file.filename or "upload"
    try:
        extraction = extract_text_from_upload(filename, file.content_type, data)
    except FileValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    uid = to_object_id(user["_id"], "user_id")
    final_text = extracted_text.strip() or extraction["extracted_text"].strip()

    now = utc_now()
    doc_record = {
        "user_id": uid,
        "opportunity_id": None,
        "filename": filename[:255],
        "content_type": file.content_type or ("application/pdf" if extraction["file_kind"] == "pdf" else "image/png"),
        "size_bytes": len(data),
        "extracted_text": final_text[:12000] or None,
        "ocr_status": "done" if final_text else ("unavailable" if not extraction["ocr_available"] else "empty"),
        "uploaded_at": now,
        "created_at": now,
        "updated_at": now,
    }
    inserted_doc = db[C.UPLOADED_DOCUMENTS].insert_one(doc_record)
    doc_id = str(inserted_doc.inserted_id)

    analysis_obj: AnalyzeResponse | None = None
    if not extract_only and len(final_text) >= 15:
        res = run_and_store_analysis(
            db,
            uid,
            opportunity_type=opportunity_type,
            title=title or filename.rsplit(".", 1)[0],
            company_name=company_name,
            description=final_text,
            source_channel=extraction["file_kind"],
        )
        db[C.UPLOADED_DOCUMENTS].update_one(
            {"_id": inserted_doc.inserted_id},
            {"$set": {"opportunity_id": to_object_id(res["opportunity_id"], "opportunity_id")}},
        )
        analysis_obj = AnalyzeResponse(**res)

    return UploadAnalyzeResponse(
        file_kind=extraction["file_kind"],
        filename=filename,
        file_size_bytes=len(data),
        extracted_text=final_text,
        extraction_method=extraction["extraction_method"],
        ocr_available=extraction["ocr_available"],
        message=extraction["message"],
        document_id=doc_id,
        analysis=analysis_obj,
    )
