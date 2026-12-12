"""Dataset validation script for ScamShield AI (Phase 5).

Validates schema conformance, Scope (Job and Internship only; Hackathons rejected),
binary labels (0/1), missing values, duplicates, URLs/emails, source attribution,
class balance, and dataset size. Clearly separates fatal errors from warnings and
never silently alters questionable labels.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from preprocessing import (
    ALLOWED_OPPORTUNITY_TYPES,
    DEFAULT_PROCESSED_PATH,
    normalize_whitespace,
    validate_url,
)

DEFAULT_VALIDATION_JSON = Path(__file__).resolve().parent / "reports" / "validation_report.json"
DEFAULT_VALIDATION_MD = Path(__file__).resolve().parent / "reports" / "validation_report.md"

REQUIRED_COLUMNS = (
    "record_id",
    "opportunity_type",
    "title",
    "company_name",
    "description",
    "requirements",
    "location",
    "salary_or_stipend",
    "application_url",
    "recruiter_email",
    "contact_information",
    "is_remote",
    "source_dataset",
    "source_url",
    "label",
    "label_source",
    "label_confidence",
    "cleaned_description",
    "combined_text",
    "description_fingerprint",
)

NON_EMPTY_REQUIRED_COLUMNS = (
    "record_id",
    "opportunity_type",
    "title",
    "description",
    "source_dataset",
    "source_url",
    "label_source",
    "label_confidence",
    "cleaned_description",
    "combined_text",
    "description_fingerprint",
)

_EMAIL_STRICT_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def _is_blank_series(series: pd.Series) -> pd.Series:
    return series.isna() | series.astype(str).str.strip().eq("")


def validate_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    """Validate a unified ScamShield AI DataFrame and return a structured report."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    def add_error(code: str, message: str, count: int | None = None) -> None:
        item: dict[str, Any] = {"code": code, "message": message}
        if count is not None:
            item["count"] = int(count)
        errors.append(item)

    def add_warning(code: str, message: str, count: int | None = None) -> None:
        item: dict[str, Any] = {"code": code, "message": message}
        if count is not None:
            item["count"] = int(count)
        warnings.append(item)

    if df.empty:
        add_error("EMPTY_DATASET", "Dataset contains zero records.", 0)
        return {
            "passed": False,
            "total_records": 0,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "errors": errors,
            "warnings": warnings,
            "summary": {},
        }

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        add_error("MISSING_COLUMNS", f"Missing required schema columns: {', '.join(missing_cols)}", len(missing_cols))

    # Required non-empty field checks
    for col in NON_EMPTY_REQUIRED_COLUMNS:
        if col in df.columns:
            blank_count = int(_is_blank_series(df[col]).sum())
            if blank_count > 0:
                add_error("MISSING_REQUIRED_VALUE", f"Column '{col}' has {blank_count} empty/missing values.", blank_count)

    # Label validation (strictly integer 0 or 1)
    class_counts: dict[str, int] = {}
    if "label" in df.columns:
        null_labels = int(df["label"].isna().sum())
        if null_labels > 0:
            add_error("MISSING_LABEL", f"Column 'label' has {null_labels} missing values.", null_labels)
        numeric_labels = pd.to_numeric(df["label"], errors="coerce")
        invalid_mask = df["label"].notna() & (~numeric_labels.isin([0, 1]))
        invalid_count = int(invalid_mask.sum())
        if invalid_count > 0:
            add_error("INVALID_LABEL", f"Found {invalid_count} labels outside {{0, 1}}.", invalid_count)
        valid_labels = numeric_labels[numeric_labels.isin([0, 1])].astype(int)
        class_counts = {str(k): int(v) for k, v in valid_labels.value_counts().sort_index().items()}
        if len(class_counts) < 2:
            add_error("SINGLE_CLASS", "Dataset must contain both Legitimate (0) and Fraudulent (1) classes.", len(class_counts))
        else:
            minority_ratio = min(class_counts.values()) / max(1, sum(class_counts.values()))
            if minority_ratio < 0.15:
                add_warning(
                    "CLASS_IMBALANCE",
                    f"Severe class imbalance detected: minority class represents {minority_ratio:.2%} of records.",
                    min(class_counts.values()),
                )

    # Opportunity category validation (strictly Job or Internship; Hackathons excluded)
    category_counts: dict[str, int] = {}
    if "opportunity_type" in df.columns:
        opp_series = df["opportunity_type"].fillna("").astype(str).str.strip()
        unsupported_mask = ~opp_series.isin(ALLOWED_OPPORTUNITY_TYPES)
        unsupported_count = int(unsupported_mask.sum())
        if unsupported_count > 0:
            bad_vals = sorted(opp_series[unsupported_mask].unique().tolist())
            add_error(
                "UNSUPPORTED_CATEGORY",
                f"Found {unsupported_count} records with unsupported opportunity_type {bad_vals}. Only {list(ALLOWED_OPPORTUNITY_TYPES)} are allowed (Hackathons excluded).",
                unsupported_count,
            )
        category_counts = {str(k): int(v) for k, v in opp_series[opp_series.isin(ALLOWED_OPPORTUNITY_TYPES)].value_counts().items()}

    # Duplicate record checks
    if "record_id" in df.columns:
        dup_ids = int(df["record_id"].duplicated().sum())
        if dup_ids > 0:
            add_error("DUPLICATE_RECORD_ID", f"Found {dup_ids} duplicate record_id values.", dup_ids)

    if "cleaned_title" in df.columns and "cleaned_description" in df.columns:
        dup_pairs = int(df.duplicated(subset=["cleaned_title", "cleaned_description"]).sum())
        if dup_pairs > 0:
            add_error("DUPLICATE_RECORDS", f"Found {dup_pairs} duplicate (cleaned_title, cleaned_description) records.", dup_pairs)

    if "description_fingerprint" in df.columns:
        shared_desc = int(len(df) - df["description_fingerprint"].nunique())
        if shared_desc > 0:
            add_warning(
                "SHARED_DESCRIPTIONS",
                f"{shared_desc} records share an identical description with another title; group-aware splitting is required to avoid leakage.",
                shared_desc,
            )

    # URL & email validation on non-empty values
    if "application_url" in df.columns:
        non_empty_urls = df.loc[~_is_blank_series(df["application_url"]), "application_url"]
        invalid_urls = int(sum(1 for u in non_empty_urls if not validate_url(u)))
        if invalid_urls > 0:
            add_error("INVALID_URL", f"Found {invalid_urls} invalid non-empty application_url entries.", invalid_urls)

    if "recruiter_email" in df.columns:
        non_empty_emails = df.loc[~_is_blank_series(df["recruiter_email"]), "recruiter_email"]
        invalid_emails = int(sum(1 for e in non_empty_emails if not _EMAIL_STRICT_RE.match(normalize_whitespace(e))))
        if invalid_emails > 0:
            add_error("INVALID_EMAIL", f"Found {invalid_emails} invalid non-empty recruiter_email entries.", invalid_emails)

    # Source provenance validation
    if "source_url" in df.columns:
        bad_src_urls = int(sum(1 for u in df["source_url"].fillna("") if not validate_url(u)))
        if bad_src_urls > 0:
            add_error("INVALID_SOURCE_URL", f"Found {bad_src_urls} invalid source_url values.", bad_src_urls)

    # Optional column missingness warnings
    optional_cols = ("company_name", "requirements", "location", "salary_or_stipend", "application_url", "recruiter_email")
    missing_summary: dict[str, dict[str, Any]] = {}
    for col in df.columns:
        miss = int(_is_blank_series(df[col]).sum())
        pct = round((miss / len(df)) * 100.0, 2)
        missing_summary[col] = {"missing_count": miss, "missing_pct": pct}
        if col in optional_cols and pct > 30.0:
            add_warning("HIGH_MISSING_RATE", f"Optional column '{col}' is empty in {pct:.2f}% of records ({miss}/{len(df)}).", miss)

    # Text-quality checks (warnings only; never alter or drop rows)
    if "combined_text" in df.columns:
        texts = df["combined_text"].fillna("").astype(str)
        short_count = int(sum(1 for t in texts if len(t.split()) < 15))
        if short_count > 0:
            add_warning(
                "SHORT_COMBINED_TEXT",
                f"{short_count} records have fewer than 15 words in combined_text.",
                short_count,
            )
        low_alpha_count = int(
            sum(
                1
                for t in texts
                if len(t.strip()) > 0 and (sum(ch.isalpha() for ch in t) / max(1, len(t))) < 0.30
            )
        )
        if low_alpha_count > 0:
            add_warning(
                "HIGH_NON_ALPHA_TEXT",
                f"{low_alpha_count} records have less than 30% alphabetic characters in combined_text.",
                low_alpha_count,
            )

    # Dataset size & internship coverage warnings
    if len(df) < 500:
        add_warning("SMALL_DATASET", f"Dataset has only {len(df)} records (< 500 recommended minimum).", len(df))

    if "opportunity_type" in df.columns and "label" in df.columns:
        intern_fraud = int(((df["opportunity_type"] == "Internship") & (df["label"] == 1)).sum())
        if intern_fraud < 50:
            add_warning(
                "LOW_INTERNSHIP_FRAUD_SAMPLES",
                f"Only {intern_fraud} fraudulent Internship records are available; internship-specific fraud coverage is limited.",
                intern_fraud,
            )

    return {
        "passed": len(errors) == 0,
        "total_records": int(len(df)),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "class_counts": class_counts,
            "opportunity_type_counts": category_counts,
            "sources": {str(k): int(v) for k, v in df["source_dataset"].value_counts().items()} if "source_dataset" in df.columns else {},
            "missing_summary": missing_summary,
        },
    }


def validate_train_test_separation(train_df: pd.DataFrame, test_df: pd.DataFrame) -> dict[str, Any]:
    """Verify zero train/test leakage and provenance completeness across splits."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    train_ids = set(train_df["record_id"].astype(str)) if "record_id" in train_df.columns else set()
    test_ids = set(test_df["record_id"].astype(str)) if "record_id" in test_df.columns else set()
    id_overlap = len(train_ids & test_ids)
    if id_overlap > 0:
        errors.append({
            "code": "TRAIN_TEST_ID_OVERLAP",
            "message": f"Found {id_overlap} overlapping record_id values between train and test.",
            "count": id_overlap,
        })

    train_fps = set(train_df["description_fingerprint"].astype(str)) if "description_fingerprint" in train_df.columns else set()
    test_fps = set(test_df["description_fingerprint"].astype(str)) if "description_fingerprint" in test_df.columns else set()
    fp_overlap = len(train_fps & test_fps)
    if fp_overlap > 0:
        errors.append({
            "code": "TRAIN_TEST_FINGERPRINT_OVERLAP",
            "message": f"Found {fp_overlap} overlapping description_fingerprint values between train and test.",
            "count": fp_overlap,
        })

    if "combined_text" in train_df.columns and "combined_text" in test_df.columns:
        train_texts = {normalize_whitespace(t).lower() for t in train_df["combined_text"].astype(str) if t.strip()}
        test_texts = {normalize_whitespace(t).lower() for t in test_df["combined_text"].astype(str) if t.strip()}
        text_overlap = len(train_texts & test_texts)
        if text_overlap > 0:
            warnings.append({
                "code": "TRAIN_TEST_TEXT_OVERLAP",
                "message": f"Found {text_overlap} identical normalized combined_text strings between train and test.",
                "count": text_overlap,
            })

    for col in ("source_dataset", "source_url", "label_source", "label_confidence"):
        if col not in train_df.columns:
            errors.append({"code": "MISSING_PROVENANCE_COLUMN", "message": f"Missing provenance column '{col}'."})
        else:
            blank = int(_is_blank_series(train_df[col]).sum())
            if blank > 0:
                errors.append({
                    "code": "EMPTY_PROVENANCE_VALUE",
                    "message": f"Provenance column '{col}' has {blank} empty values in train.",
                    "count": blank,
                })

    return {
        "passed": len(errors) == 0,
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "overlapping_record_ids": id_overlap,
        "overlapping_description_fingerprints": fp_overlap,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def format_validation_markdown(report: dict[str, Any]) -> str:
    """Format validation report dictionary as readable Markdown."""
    status = "PASSED" if report["passed"] else "FAILED"
    lines = [
        "# ScamShield AI – Dataset Validation Report",
        "",
        f"- **Validation Status:** {status}",
        f"- **Total Records:** {report['total_records']:,}",
        f"- **Errors:** {report['error_count']}",
        f"- **Warnings:** {report['warning_count']}",
        "",
        "## Errors",
        "",
    ]
    if report["errors"]:
        for err in report["errors"]:
            lines.append(f"- **[{err['code']}]** {err['message']}")
    else:
        lines.append("- None. All structural, schema, label, and scope checks passed.")

    lines.extend(["", "## Warnings", ""])
    if report["warnings"]:
        for warn in report["warnings"]:
            lines.append(f"- **[{warn['code']}]** {warn['message']}")
    else:
        lines.append("- None.")

    summary = report.get("summary", {})
    if summary:
        lines.extend(["", "## Distribution Summary", ""])
        lines.append(f"- **Class counts:** `{summary.get('class_counts', {})}`")
        lines.append(f"- **Opportunity types:** `{summary.get('opportunity_type_counts', {})}`")
        lines.append(f"- **Sources:** `{summary.get('sources', {})}`")
    return "\n".join(lines) + "\n"


def run_validation(
    dataset_path: Path = DEFAULT_PROCESSED_PATH,
    json_out: Path = DEFAULT_VALIDATION_JSON,
    md_out: Path = DEFAULT_VALIDATION_MD,
) -> dict[str, Any]:
    """Load dataset CSV, validate, and write JSON + Markdown reports."""
    df = pd.read_csv(dataset_path, keep_default_na=False)
    report = validate_dataframe(df)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_out.write_text(format_validation_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate cleaned ScamShield AI dataset.")
    parser.add_argument("--data", type=Path, default=DEFAULT_PROCESSED_PATH, help="Path to cleaned CSV.")
    parser.add_argument("--json", type=Path, default=DEFAULT_VALIDATION_JSON, help="Output JSON report path.")
    parser.add_argument("--md", type=Path, default=DEFAULT_VALIDATION_MD, help="Output Markdown report path.")
    args = parser.parse_args()
    report = run_validation(args.data, args.json, args.md)
    print(json.dumps({"passed": report["passed"], "errors": report["error_count"], "warnings": report["warning_count"]}, indent=2))
    if not report["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
