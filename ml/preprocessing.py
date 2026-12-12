"""Dataset cleaning and text preprocessing for ScamShield AI (Phase 5).

Preserves the Phase 1 `clean_text()` API and adds reusable dataset cleaning,
HTML stripping, URL/email extraction, tokenization with fraud-phrase protection,
and transformation into the ScamShield AI Unified Dataset Schema (Job & Internship only).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd

# --- Scope constants (Jobs & Internships only; Hackathons excluded) ---
ALLOWED_OPPORTUNITY_TYPES = ("Job", "Internship")
EXCLUDED_OPPORTUNITY_TYPES = ("hackathon",)

EMSCAD_SOURCE_NAME = "EMSCAD"
EMSCAD_SOURCE_URL = "https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction"
EMSCAD_LABEL_SOURCE = "EMSCAD human-annotated fraudulent flag"

DEFAULT_RAW_PATH = Path(__file__).resolve().parent / "datasets" / "raw" / "emscad_fake_job_postings.csv"
DEFAULT_PROCESSED_PATH = Path(__file__).resolve().parent / "datasets" / "processed" / "opportunities_cleaned.csv"
DEFAULT_CLEANING_REPORT_PATH = Path(__file__).resolve().parent / "reports" / "cleaning_report.json"

# --- Regex patterns ---
_HTML_BLOCK_RE = re.compile(r"</?(?:p|div|br|li|tr|h[1-6]|ul|ol|section|article)\b[^>]*>", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_EMSCAD_URL_RE = re.compile(r"(?:https?://[^\s#]*)?#URL_[a-f0-9]+#", re.IGNORECASE)
_EMSCAD_EMAIL_RE = re.compile(r"#EMAIL_[a-f0-9]+#", re.IGNORECASE)
_EMSCAD_PHONE_RE = re.compile(r"#PHONE_[a-f0-9]+#", re.IGNORECASE)
_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"'\]\)]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-().]{8,}\d)")
_INTERNSHIP_WORD_RE = re.compile(r"\bintern(?:ship)?s?\b", re.IGNORECASE)
_HACKATHON_WORD_RE = re.compile(r"\bhackathon\b", re.IGNORECASE)
_SPECIAL_CHAR_RE = re.compile(r"[^\w\s₹$€£%.,!?/-]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[a-zA-Z0-9₹$€£]+(?:['’-][a-zA-Z0-9]+)?")

# Stopwords that exclude negation, urgency, payment, and quantity terms critical to scam detection.
_BASE_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "for",
    "from", "has", "have", "he", "her", "hers", "him", "his", "i", "in", "is",
    "it", "its", "me", "my", "of", "on", "or", "our", "ours", "she", "that",
    "the", "their", "theirs", "them", "they", "this", "those", "these", "to",
    "us", "was", "we", "were", "what", "which", "who", "whom", "with", "you",
    "your", "yours",
})

# Words preserved even when stopword removal is enabled so key fraud expressions stay intact.
PROTECTED_FRAUD_WORDS = frozenset({
    "no", "not", "never", "without", "only", "first", "pay", "paid", "fee",
    "fees", "deposit", "registration", "processing", "security", "urgent",
    "urgently", "immediately", "guaranteed", "guarantee", "experience",
    "required", "free", "before", "upfront", "refundable",
})

FRAUD_EXPRESSION_PATTERNS = (
    "registration fee",
    "processing fee",
    "security deposit",
    "guaranteed selection",
    "pay first",
    "urgent payment",
    "no experience required",
    "refundable fee",
    "training fee",
    "upfront fee",
)


def strip_html(text: Any) -> str:
    """Decode HTML entities and remove HTML tags while preserving sentence boundaries."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    s = str(text)
    if not s:
        return ""
    s = html.unescape(s)
    s = _HTML_BLOCK_RE.sub(" ", s)
    s = _HTML_TAG_RE.sub(" ", s)
    return s


def normalize_whitespace(text: Any) -> str:
    """Normalize unicode compatibility forms and collapse consecutive whitespace."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    s = unicodedata.normalize("NFKC", str(text))
    s = s.replace("\u00a0", " ").replace("\u200b", " ")
    return _SPACE_RE.sub(" ", s).strip()


def extract_urls(text: Any) -> list[str]:
    """Extract non-anonymized http(s)/www URLs from text, preserving first-seen order."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return []
    cleaned = _EMSCAD_URL_RE.sub(" ", strip_html(str(text)))
    seen: set[str] = set()
    urls: list[str] = []
    for match in _URL_RE.findall(cleaned):
        candidate = match.rstrip(".,;:!?)\"'")
        if candidate.lower().startswith("www."):
            candidate = "https://" + candidate
        valid = validate_url(candidate)
        if valid and valid.lower() not in seen:
            seen.add(valid.lower())
            urls.append(valid)
    return urls


def extract_emails(text: Any) -> list[str]:
    """Extract email addresses from text (lower-cased, deduplicated in order)."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return []
    cleaned = _EMSCAD_EMAIL_RE.sub(" ", strip_html(str(text)))
    seen: set[str] = set()
    emails: list[str] = []
    for match in _EMAIL_RE.findall(cleaned):
        addr = match.lower().strip()
        if addr not in seen:
            seen.add(addr)
            emails.append(addr)
    return emails


def validate_url(url: Any) -> str:
    """Return a clean http/https URL if valid, otherwise empty string."""
    if url is None or (isinstance(url, float) and pd.isna(url)):
        return ""
    s = normalize_whitespace(url)
    if not s:
        return ""
    parsed = urlparse(s)
    if parsed.scheme.lower() not in ("http", "https"):
        return ""
    if not parsed.netloc or "." not in parsed.netloc or " " in parsed.netloc:
        return ""
    return s


def normalize_text(text: Any, lowercase: bool = True, replace_contacts: bool = True) -> str:
    """Clean HTML, special chars, and contact tokens while preserving fraud-related wording."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    s = strip_html(str(text))
    s = unicodedata.normalize("NFKC", s)

    # Replace EMSCAD anonymized contact tokens first so their hex hashes don't become noise.
    s = _EMSCAD_URL_RE.sub(" urltoken " if replace_contacts else " ", s)
    s = _EMSCAD_EMAIL_RE.sub(" emailtoken " if replace_contacts else " ", s)
    s = _EMSCAD_PHONE_RE.sub(" phonetoken " if replace_contacts else " ", s)

    if replace_contacts:
        s = _URL_RE.sub(" urltoken ", s)
        s = _EMAIL_RE.sub(" emailtoken ", s)
        s = _PHONE_RE.sub(" phonetoken ", s)

    s = _SPECIAL_CHAR_RE.sub(" ", s)
    if lowercase:
        s = s.lower()
    return normalize_whitespace(s)


def clean_text(text: str) -> str:
    """Lower-case text and replace URLs, emails and phone numbers with tokens (Phase 1 API)."""
    if not text:
        return ""
    return normalize_text(text, lowercase=True, replace_contacts=True)


def tokenize(text: Any, remove_stopwords: bool = False, preserve_fraud_phrases: bool = True) -> list[str]:
    """Tokenize normalized text with optional stopword removal that preserves fraud expressions."""
    normalized = normalize_text(text, lowercase=True, replace_contacts=False)
    tokens = _TOKEN_RE.findall(normalized)
    if not remove_stopwords:
        return tokens
    stopwords = _BASE_STOPWORDS - PROTECTED_FRAUD_WORDS if preserve_fraud_phrases else _BASE_STOPWORDS
    return [tok for tok in tokens if tok not in stopwords]


def contains_fraud_expressions(text: Any) -> list[str]:
    """Return known fraud-related indicator phrases found in cleaned text."""
    normalized = normalize_text(text, lowercase=True, replace_contacts=False)
    return [expr for expr in FRAUD_EXPRESSION_PATTERNS if expr in normalized]


def normalize_opportunity_type(
    raw_type: Any = None,
    title: Any = "",
    required_experience: Any = "",
) -> str | None:
    """Map source category/title/experience to 'Job' or 'Internship'; return None for Hackathon."""
    raw_str = normalize_whitespace(raw_type).lower()
    title_str = normalize_whitespace(title)
    exp_str = normalize_whitespace(required_experience)

    if raw_str in EXCLUDED_OPPORTUNITY_TYPES or _HACKATHON_WORD_RE.search(title_str):
        return None
    if raw_str == "internship" or exp_str.lower() == "internship" or _INTERNSHIP_WORD_RE.search(title_str):
        return "Internship"
    if raw_str in ("", "job", "full-time", "part-time", "contract", "temporary", "other"):
        return "Job"
    return "Job"


def normalize_label(raw_label: Any) -> int | None:
    """Normalize binary labels to 0 (Legitimate) or 1 (Fraudulent), or None if unreliable."""
    if raw_label is None or (isinstance(raw_label, float) and pd.isna(raw_label)):
        return None
    if isinstance(raw_label, bool):
        return int(raw_label)
    if isinstance(raw_label, (int, float)) and raw_label in (0, 1):
        return int(raw_label)
    s = normalize_whitespace(raw_label).lower()
    if s in ("0", "0.0", "false", "legitimate", "legit", "real", "genuine"):
        return 0
    if s in ("1", "1.0", "true", "fraudulent", "fraud", "scam", "fake"):
        return 1
    return None


def compute_text_fingerprint(text: str) -> str:
    """Stable SHA-256 hash of normalized text for deduplication and leakage prevention."""
    norm = normalize_whitespace(text).lower()
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def _safe_str(val: Any) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    return normalize_whitespace(val)


def _safe_flag(val: Any) -> int:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0
    try:
        return 1 if int(float(val)) == 1 else 0
    except (TypeError, ValueError):
        return 0


def load_raw_emscad(path: Path = DEFAULT_RAW_PATH) -> pd.DataFrame:
    """Load the raw EMSCAD CSV without modifying the original file."""
    return pd.read_csv(path)


def clean_and_transform_emscad(
    raw_df: pd.DataFrame,
    source_url: str = EMSCAD_SOURCE_URL,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw EMSCAD records and transform them into the Unified Dataset Schema.

    Returns (cleaned_dataframe, cleaning_report_dict). Never silently discards rows.
    """
    audit: dict[str, Any] = {
        "source_dataset": EMSCAD_SOURCE_NAME,
        "source_url": source_url,
        "raw_record_count": int(len(raw_df)),
        "removed_excluded_hackathon": 0,
        "removed_invalid_label": 0,
        "removed_empty_description": 0,
        "removed_conflicting_label_duplicates": 0,
        "removed_duplicate_records": 0,
        "invalid_urls_cleared": 0,
        "html_entities_or_tags_cleaned": 0,
        "final_record_count": 0,
    }

    records: list[dict[str, Any]] = []
    for idx, row in raw_df.iterrows():
        raw_title = _safe_str(row.get("title"))
        raw_exp = _safe_str(row.get("required_experience"))
        raw_emp = _safe_str(row.get("employment_type"))
        opp_type = normalize_opportunity_type(raw_emp, raw_title, raw_exp)
        if opp_type is None:
            audit["removed_excluded_hackathon"] += 1
            continue

        label = normalize_label(row.get("fraudulent"))
        if label is None:
            audit["removed_invalid_label"] += 1
            continue

        raw_desc = row.get("description")
        desc_text = "" if raw_desc is None or (isinstance(raw_desc, float) and pd.isna(raw_desc)) else str(raw_desc).strip()
        cleaned_desc = normalize_text(desc_text, lowercase=True, replace_contacts=True)
        if not cleaned_desc:
            audit["removed_empty_description"] += 1
            continue

        raw_profile = _safe_str(row.get("company_profile"))
        raw_reqs = _safe_str(row.get("requirements"))
        raw_benefits = _safe_str(row.get("benefits"))
        combined_raw_fields = " ".join(p for p in (raw_title, raw_profile, desc_text, raw_reqs, raw_benefits) if p)

        if combined_raw_fields != html.unescape(combined_raw_fields) or _HTML_TAG_RE.search(combined_raw_fields):
            audit["html_entities_or_tags_cleaned"] += 1

        urls = extract_urls(combined_raw_fields)
        emails = extract_emails(combined_raw_fields)
        app_url = validate_url(urls[0]) if urls else ""
        if urls and not app_url:
            audit["invalid_urls_cleared"] += 1

        # Also track raw invalid URL strings explicitly if present
        raw_url_candidates = _URL_RE.findall(_EMSCAD_URL_RE.sub(" ", combined_raw_fields))
        for cand in raw_url_candidates:
            cand_clean = cand.rstrip(".,;:!?)\"'")
            if cand_clean.lower().startswith("www."):
                cand_clean = "https://" + cand_clean
            if not validate_url(cand_clean):
                audit["invalid_urls_cleared"] += 1

        recruiter_email = emails[0] if emails else ""
        contact_parts: list[str] = []
        if urls:
            contact_parts.append(f"urls={len(urls)}")
        if emails:
            contact_parts.append(f"emails={len(emails)}")
        if _EMSCAD_URL_RE.search(combined_raw_fields):
            contact_parts.append("anonymized_url_token")
        if _EMSCAD_EMAIL_RE.search(combined_raw_fields):
            contact_parts.append("anonymized_email_token")
        if _EMSCAD_PHONE_RE.search(combined_raw_fields):
            contact_parts.append("anonymized_phone_token")
        contact_info = "; ".join(contact_parts)

        cleaned_title = normalize_text(raw_title, lowercase=True, replace_contacts=True)
        cleaned_reqs = normalize_text(raw_reqs, lowercase=True, replace_contacts=True)
        cleaned_profile = normalize_text(raw_profile, lowercase=True, replace_contacts=True)
        cleaned_benefits = normalize_text(raw_benefits, lowercase=True, replace_contacts=True)
        combined_text = normalize_whitespace(
            " ".join(p for p in (cleaned_title, cleaned_profile, cleaned_desc, cleaned_reqs, cleaned_benefits) if p)
        )

        job_id = row.get("job_id")
        record_id = f"emscad_{int(job_id)}" if pd.notna(job_id) else f"emscad_row_{idx + 1}"

        records.append({
            "record_id": record_id,
            "opportunity_type": opp_type,
            "title": raw_title,
            "company_name": "",  # EMSCAD provides company_profile, not a separate company_name column
            "description": normalize_whitespace(strip_html(desc_text)),
            "requirements": normalize_whitespace(strip_html(raw_reqs)),
            "location": _safe_str(row.get("location")),
            "salary_or_stipend": _safe_str(row.get("salary_range")),
            "application_url": app_url,
            "recruiter_email": recruiter_email,
            "contact_information": contact_info,
            "is_remote": bool(_safe_flag(row.get("telecommuting"))),
            "source_dataset": EMSCAD_SOURCE_NAME,
            "source_url": source_url,
            "label": int(label),
            "label_source": EMSCAD_LABEL_SOURCE,
            "label_confidence": "high",
            "company_profile": normalize_whitespace(strip_html(raw_profile)),
            "benefits": normalize_whitespace(strip_html(raw_benefits)),
            "employment_type": raw_emp,
            "required_experience": raw_exp,
            "required_education": _safe_str(row.get("required_education")),
            "industry": _safe_str(row.get("industry")),
            "function": _safe_str(row.get("function")),
            "has_company_logo": _safe_flag(row.get("has_company_logo")),
            "has_questions": _safe_flag(row.get("has_questions")),
            "extracted_urls": "; ".join(urls),
            "extracted_emails": "; ".join(emails),
            "cleaned_title": cleaned_title,
            "cleaned_description": cleaned_desc,
            "cleaned_requirements": cleaned_reqs,
            "combined_text": combined_text,
            "description_fingerprint": compute_text_fingerprint(cleaned_desc),
        })

    df_out = pd.DataFrame(records)
    if df_out.empty:
        return df_out, audit

    # Identify conflicting labels on identical normalized (cleaned_title, cleaned_description) pairs.
    df_out["_dedup_key"] = df_out["cleaned_title"] + "\x1f" + df_out["cleaned_description"]
    label_nunique = df_out.groupby("_dedup_key")["label"].transform("nunique")
    conflict_mask = label_nunique > 1
    if conflict_mask.any():
        audit["removed_conflicting_label_duplicates"] = int(conflict_mask.sum())
        df_out = df_out.loc[~conflict_mask].copy()

    # Drop duplicate (cleaned_title, cleaned_description) rows while keeping the first occurrence.
    before_dedup = len(df_out)
    df_out = df_out.drop_duplicates(subset=["_dedup_key"], keep="first").drop(columns=["_dedup_key"]).reset_index(drop=True)
    audit["removed_duplicate_records"] = int(before_dedup - len(df_out))
    audit["final_record_count"] = int(len(df_out))
    audit["unique_description_fingerprints"] = int(df_out["description_fingerprint"].nunique())
    audit["shared_description_across_distinct_titles"] = int(len(df_out) - df_out["description_fingerprint"].nunique())
    return df_out, audit


def run_preprocessing(
    raw_path: Path = DEFAULT_RAW_PATH,
    output_path: Path = DEFAULT_PROCESSED_PATH,
    report_path: Path = DEFAULT_CLEANING_REPORT_PATH,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run full cleaning & preprocessing from raw CSV to unified CSV + cleaning report."""
    raw_df = load_raw_emscad(raw_path)
    cleaned_df, audit = clean_and_transform_emscad(raw_df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(output_path, index=False)
    report_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return cleaned_df, audit


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and preprocess raw ScamShield AI dataset.")
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW_PATH, help="Path to raw EMSCAD CSV.")
    parser.add_argument("--out", type=Path, default=DEFAULT_PROCESSED_PATH, help="Output path for cleaned CSV.")
    parser.add_argument("--report", type=Path, default=DEFAULT_CLEANING_REPORT_PATH, help="Output JSON cleaning report.")
    args = parser.parse_args()
    _, audit = run_preprocessing(args.raw, args.out, args.report)
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
