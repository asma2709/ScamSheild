"""Models for analysis_results, saved_reports and uploaded_documents.

Phase 4 only prepares storage. Nothing here produces risk scores or predictions;
the ML phase will create analysis results through `analysis_service.create_analysis_result`.
"""
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import ObjectIdStr, TimestampedRecord

RiskLevel = Literal["Low", "Medium", "High"]
Prediction = Literal["legitimate", "suspicious", "scam", "uncertain"]

ALLOWED_FILE_TYPES = ("image/png", "image/jpeg", "image/webp", "application/pdf")
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # matches the 10 MB limit in the frontend UploadBox


# ---------- analysis_results ----------
class AnalysisResultCreate(BaseModel):
    """Validated input for storing a model's output (used by the future ML phase, not exposed as an API)."""
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    opportunity_id: ObjectIdStr
    risk_score: float = Field(ge=0, le=100)
    risk_level: RiskLevel
    prediction: Prediction
    suspicious_indicators: list[str] = Field(default_factory=list, max_length=50)
    explanation: str = Field(default="", max_length=5000)
    model_version: str = Field(min_length=1, max_length=50)


class AnalysisResultPublic(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    id: str
    user_id: str
    opportunity_id: str
    risk_score: float
    risk_level: RiskLevel
    prediction: Prediction
    suspicious_indicators: list[str]
    explanation: str
    model_version: str
    analyzed_at: datetime


# ---------- saved_reports ----------
class SavedReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_id: ObjectIdStr
    report_title: str = Field(min_length=2, max_length=150)
    report_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("report_title", mode="before")
    @classmethod
    def clean_title(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v


class SavedReportPublic(TimestampedRecord):
    analysis_id: str
    report_title: str
    report_data: dict[str, Any]


# ---------- uploaded_documents ----------
class UploadedDocumentCreate(BaseModel):
    """Metadata only. File bytes live in external storage (Phase 4 stores no binary data in MongoDB)."""
    model_config = ConfigDict(extra="forbid")

    opportunity_id: Optional[ObjectIdStr] = None
    file_name: str = Field(min_length=1, max_length=255)
    file_type: Literal["image/png", "image/jpeg", "image/webp", "application/pdf"]
    file_size: int = Field(gt=0, le=MAX_FILE_SIZE_BYTES)
    storage_path: str = Field(min_length=1, max_length=500)

    @field_validator("file_name")
    @classmethod
    def safe_name(cls, v: str) -> str:
        v = v.strip()
        if not v or "/" in v or "\\" in v or v in (".", ".."):
            raise ValueError("file_name must be a plain file name without folders.")
        return v

    @field_validator("storage_path")
    @classmethod
    def safe_path(cls, v: str) -> str:
        v = v.strip()
        parts = v.replace("\\", "/").split("/")
        if v.startswith(("/", "\\")) or ".." in parts or ":" in parts[0]:
            raise ValueError("storage_path must be a relative path inside the storage area.")
        return v


class UploadedDocumentPublic(BaseModel):
    id: str
    user_id: str
    opportunity_id: Optional[str] = None
    file_name: str
    file_type: str
    file_size: int
    storage_path: str
    uploaded_at: datetime
