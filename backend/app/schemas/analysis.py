"""Pydantic schemas for ML analysis, URL/upload checks, history, dashboard, and profile."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

OpportunityCategory = Literal["job", "internship", "hackathon"]
RiskLevel = Literal["low", "medium", "high", "critical"]


class AnalyzeTextRequest(BaseModel):
    opportunity_type: OpportunityCategory = "job"
    title: str = Field(default="", max_length=150)
    company_name: str = Field(default="", max_length=150)
    recruiter_name: str = Field(default="", max_length=120)
    recruiter_email: str = Field(default="", max_length=150)
    description: str = Field(min_length=15, max_length=12000)
    application_url: str = Field(default="", max_length=500)
    source_channel: str = Field(default="text", max_length=60)

    @field_validator("title", "company_name", "recruiter_name", "recruiter_email", "description", "application_url", "source_channel")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


class AnalyzeUrlRequest(BaseModel):
    opportunity_type: OpportunityCategory = "job"
    url: str = Field(min_length=8, max_length=500)
    title: str = Field(default="", max_length=150)
    company_name: str = Field(default="", max_length=150)
    recruiter_name: str = Field(default="", max_length=120)
    recruiter_email: str = Field(default="", max_length=150)
    description: str = Field(default="", max_length=12000)

    @field_validator("url", "title", "company_name", "recruiter_name", "recruiter_email", "description")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


class AnalysisIndicator(BaseModel):
    id: str
    label: str
    category: str
    severity: str
    weight: int = 0
    matched_text: str = ""
    reason: str


class HighlightedSegment(BaseModel):
    text: str
    reason: str
    severity: str = "medium"


class VerificationCheck(BaseModel):
    name: str
    status: Literal["pass", "warn", "fail"]
    detail: str


class VerificationEntityStatus(BaseModel):
    status: Literal["verified", "unverified", "suspicious", "unavailable"]
    detail: str


class VerificationSummary(BaseModel):
    company: VerificationEntityStatus
    recruiter: VerificationEntityStatus
    email: VerificationEntityStatus
    url: VerificationEntityStatus


class MLFeatureContribution(BaseModel):
    feature: str
    contribution: float
    direction: Literal["fraud", "legitimate"]


class AdaptionStatusInfo(BaseModel):
    configured: bool
    inference_available: bool
    model_name: Optional[str] = None
    detail: str


class AnalyzeResponse(BaseModel):
    id: str
    opportunity_id: str
    opportunity_type: OpportunityCategory
    title: str
    company_name: Optional[str] = None
    application_url: Optional[str] = None
    source_channel: str = "text"
    analyzed_text: str = ""
    prediction: Literal["Legitimate", "Potentially Fraudulent"]
    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    confidence: float = Field(ge=0.0, le=1.0)
    ml_prediction: str
    ml_fraud_probability: float
    ml_risk_score: int
    rule_risk_score: int
    model_version: str
    model_provider: str = "linear_svm"
    adaption_status: Optional[AdaptionStatusInfo] = None
    suspicious_indicators: list[AnalysisIndicator] = Field(default_factory=list)
    highlighted_segments: list[HighlightedSegment] = Field(default_factory=list)
    verification_checks: list[VerificationCheck] = Field(default_factory=list)
    verification_summary: Optional[VerificationSummary] = None
    positive_indicators: list[str] = Field(default_factory=list)
    top_ml_features: list[MLFeatureContribution] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    explanation: str
    next_steps: list[str] = Field(default_factory=list)
    is_saved: bool = False
    saved_report_id: Optional[str] = None
    analyzed_at: datetime
    fetch_metadata: Optional[dict[str, Any]] = None


class UploadAnalyzeResponse(BaseModel):
    file_kind: Literal["image", "pdf"]
    filename: str
    file_size_bytes: int
    extracted_text: str
    extraction_method: str
    ocr_available: bool
    message: str
    document_id: Optional[str] = None
    analysis: Optional[AnalyzeResponse] = None


class HistoryItem(BaseModel):
    id: str
    opportunity_id: str
    title: str
    company_name: Optional[str] = None
    opportunity_type: OpportunityCategory
    prediction: str
    risk_score: int
    risk_level: RiskLevel
    source_channel: str = "text"
    analyzed_at: datetime
    is_saved: bool = False


class HistoryListResponse(BaseModel):
    items: list[HistoryItem]
    total: int
    skip: int
    limit: int


class DashboardResponse(BaseModel):
    total_analyses: int
    safe_opportunities: int
    suspicious_opportunities: int
    saved_reports: int
    risk_distribution: dict[str, int]
    category_breakdown: list[dict[str, Any]]
    recent_analyses: list[HistoryItem]


class SaveReportRequest(BaseModel):
    analysis_id: str
    title: Optional[str] = Field(default=None, max_length=150)
    notes: Optional[str] = Field(default=None, max_length=2000)


class UpdateReportRequest(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    notes: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if len(cleaned) < 2:
            raise ValueError("Title must be at least 2 characters.")
        return cleaned


class SavedReportRich(BaseModel):
    id: str
    analysis_id: str
    opportunity_id: Optional[str] = None
    title: str
    notes: Optional[str] = None
    opportunity_type: OpportunityCategory = "job"
    risk_score: int = 0
    risk_level: RiskLevel = "medium"
    prediction: str = "Legitimate"
    created_at: datetime


class UserPreferences(BaseModel):
    auto_save: bool = True
    voice_read: bool = False
    email_alerts: bool = False


class UserProfilePublic(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    preferred_language: Literal["en", "ta"] = "en"
    institution: str = ""
    course: str = ""
    year_of_study: str = ""
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: datetime
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    preferred_language: Optional[Literal["en", "ta"]] = None
    institution: Optional[str] = Field(default=None, max_length=150)
    course: Optional[str] = Field(default=None, max_length=150)
    year_of_study: Optional[str] = Field(default=None, max_length=50)
    preferences: Optional[UserPreferences] = None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(min_length=8, max_length=72)


class DeleteAccountRequest(BaseModel):
    confirm_text: str
