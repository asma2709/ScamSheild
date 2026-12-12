"""Collection names and index definitions for every ScamShield AI collection (Phase 4).

Keeping these in one place means services never hard-code collection names and the
index set can be reviewed (and documented) at a glance.
"""
from dataclasses import dataclass, field

USERS = "users"
OPPORTUNITIES = "opportunities"
ANALYSIS_RESULTS = "analysis_results"
SAVED_REPORTS = "saved_reports"
UPLOADED_DOCUMENTS = "uploaded_documents"

ALL_COLLECTIONS: tuple[str, ...] = (USERS, OPPORTUNITIES, ANALYSIS_RESULTS, SAVED_REPORTS, UPLOADED_DOCUMENTS)


@dataclass(frozen=True)
class IndexSpec:
    collection: str
    keys: tuple[tuple[str, int], ...]
    name: str
    unique: bool = False
    purpose: str = ""
    options: dict = field(default_factory=dict)


INDEXES: tuple[IndexSpec, ...] = (
    # users: keep the exact Phase 3 index name so the existing Atlas index is recognised, not duplicated.
    IndexSpec(USERS, (("email", 1),), "uniq_email", unique=True,
              purpose="One account per email address (emails are stored lower-cased)."),

    IndexSpec(OPPORTUNITIES, (("user_id", 1), ("created_at", -1)), "user_id_created_at",
              purpose="List a student's opportunities, newest first (also serves plain user_id lookups)."),
    IndexSpec(OPPORTUNITIES, (("user_id", 1), ("fingerprint", 1)), "uniq_user_opportunity_fingerprint", unique=True,
              purpose="Stops the same student saving the identical opportunity twice."),

    IndexSpec(ANALYSIS_RESULTS, (("user_id", 1), ("analyzed_at", -1)), "user_id_analyzed_at",
              purpose="List a student's analysis results, newest first (also serves plain user_id lookups)."),
    IndexSpec(ANALYSIS_RESULTS, (("opportunity_id", 1),), "opportunity_id",
              purpose="Find the analyses of one opportunity."),

    IndexSpec(SAVED_REPORTS, (("user_id", 1), ("created_at", -1)), "user_id_created_at",
              purpose="List a student's saved reports, newest first (also serves plain user_id lookups)."),
    IndexSpec(SAVED_REPORTS, (("user_id", 1), ("analysis_id", 1)), "uniq_user_analysis_report", unique=True,
              purpose="A student can save each analysis as a report only once."),

    IndexSpec(UPLOADED_DOCUMENTS, (("user_id", 1), ("uploaded_at", -1)), "user_id_uploaded_at",
              purpose="List a student's uploaded document metadata, newest first (also serves plain user_id lookups)."),
    IndexSpec(UPLOADED_DOCUMENTS, (("opportunity_id", 1),), "opportunity_id",
              purpose="Find the documents attached to one opportunity."),
)
