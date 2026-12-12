"""Request/response models for the `opportunities` collection."""
from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, HttpUrl, model_validator

from app.schemas.common import TimestampedRecord

OPPORTUNITY_TYPES = ("Job", "Internship", "Hackathon")
SOURCE_TYPES = ("text", "url", "email", "screenshot", "pdf", "other")

OpportunityType = Literal["Job", "Internship", "Hackathon"]
SourceType = Literal["text", "url", "email", "screenshot", "pdf", "other"]


def _normalise_type(v):
    """Accept 'job', 'JOB', 'Job' (the frontend uses lower-case values) and store 'Job'."""
    if isinstance(v, str):
        for allowed in OPPORTUNITY_TYPES:
            if v.strip().lower() == allowed.lower():
                return allowed
    return v


def _collapse_spaces(v):
    return " ".join(v.split()) if isinstance(v, str) else v


def _strip(v):
    return v.strip() if isinstance(v, str) else v


def _blank_to_none(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def _email(v):
    v = _blank_to_none(v)
    return v.lower() if isinstance(v, str) else v


TypeField = Annotated[OpportunityType, BeforeValidator(_normalise_type)]
TitleField = Annotated[str, BeforeValidator(_collapse_spaces), Field(min_length=2, max_length=200)]
CompanyField = Annotated[Optional[Annotated[str, Field(max_length=150)]], BeforeValidator(lambda v: _blank_to_none(_collapse_spaces(v)))]
DescriptionField = Annotated[str, BeforeValidator(_strip), Field(min_length=10, max_length=20000)]
UrlField = Annotated[Optional[HttpUrl], BeforeValidator(_blank_to_none)]
EmailField = Annotated[Optional[EmailStr], BeforeValidator(_email)]


class OpportunityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opportunity_type: TypeField
    opportunity_title: TitleField
    company_name: CompanyField = None
    description: DescriptionField
    application_url: UrlField = None
    recruiter_email: EmailField = None
    source_type: SourceType = "text"


class OpportunityUpdate(BaseModel):
    """Partial update: only the fields sent are changed. Required fields cannot be cleared."""
    model_config = ConfigDict(extra="forbid")

    opportunity_type: Optional[TypeField] = None
    opportunity_title: Optional[TitleField] = None
    company_name: CompanyField = None
    description: Optional[DescriptionField] = None
    application_url: UrlField = None
    recruiter_email: EmailField = None
    source_type: Optional[SourceType] = None

    @model_validator(mode="after")
    def not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")
        for required in ("opportunity_type", "opportunity_title", "description", "source_type"):
            if required in self.model_fields_set and getattr(self, required) is None:
                raise ValueError(f"{required} cannot be empty.")
        return self


class OpportunityPublic(TimestampedRecord):
    opportunity_type: OpportunityType
    opportunity_title: str
    company_name: Optional[str] = None
    description: str
    application_url: Optional[str] = None
    recruiter_email: Optional[str] = None
    source_type: SourceType
    submitted_at: datetime
