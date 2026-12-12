"""Tests for the ScamShield AI Phase 5 dataset preparation pipeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from dataset_statistics import compute_statistics  # noqa: E402
from preprocessing import (  # noqa: E402
    DEFAULT_PROCESSED_PATH,
    FRAUD_EXPRESSION_PATTERNS,
    clean_and_transform_emscad,
    clean_text,
    contains_fraud_expressions,
    extract_emails,
    extract_urls,
    normalize_label,
    normalize_opportunity_type,
    normalize_text,
    strip_html,
    tokenize,
    validate_url,
)
from split_dataset import DEFAULT_TEST_PATH, DEFAULT_TRAIN_PATH, separate_features_and_labels, split_dataset  # noqa: E402
from validate_dataset import REQUIRED_COLUMNS, validate_dataframe  # noqa: E402


def test_phase1_clean_text_preserved():
    cleaned = clean_text("Pay Rs 1999 at www.fake-intern.com or email hr@scam.co or call +91 98765 43210 NOW")
    assert "urltoken" in cleaned
    assert "emailtoken" in cleaned
    assert "phonetoken" in cleaned
    assert cleaned == cleaned.lower()


def test_html_removal_and_whitespace_normalization():
    raw = "<p>Hello&nbsp;&amp;&nbsp;Welcome</p><br/><div>Apply   now!</div>"
    assert strip_html(raw).strip().startswith("Hello")
    assert "<p>" not in normalize_text(raw)
    assert "&nbsp;" not in normalize_text(raw)


def test_url_and_email_extraction_ignores_emscad_hashes():
    sample = (
        "Visit https://careers.example.com/internships/123 or www.example.org. "
        "Email HR@Company.com or #EMAIL_abc123def456# or http://90#URL_abc123def456#."
    )
    urls = extract_urls(sample)
    emails = extract_emails(sample)
    assert urls == ["https://careers.example.com/internships/123", "https://www.example.org"]
    assert emails == ["hr@company.com"]
    assert validate_url("ftp://bad.example.com") == ""
    assert validate_url("not a url") == ""
    assert validate_url("https://valid.example.com/apply") == "https://valid.example.com/apply"


@pytest.mark.parametrize("phrase", FRAUD_EXPRESSION_PATTERNS)
def test_fraud_keywords_preserved_after_preprocessing_and_stopword_removal(phrase: str):
    text = f"Urgent alert: candidates must note {phrase} applies immediately!"
    cleaned = normalize_text(text)
    assert phrase in cleaned
    tokens = tokenize(text, remove_stopwords=True, preserve_fraud_phrases=True)
    reconstructed = " ".join(tokens)
    assert phrase in reconstructed
    assert phrase in contains_fraud_expressions(text)


def test_opportunity_type_scope_excludes_hackathon():
    assert normalize_opportunity_type("Full-time", "Software Engineer", "Entry level") == "Job"
    assert normalize_opportunity_type("", "Summer Data Intern", "") == "Internship"
    assert normalize_opportunity_type("Full-time", "Backend Developer", "Internship") == "Internship"
    assert normalize_opportunity_type("Hackathon", "Campus Hackathon 2026", "") is None
    assert normalize_opportunity_type("Other", "National AI Hackathon", "") is None


def test_label_normalization():
    assert normalize_label(0) == 0
    assert normalize_label("1") == 1
    assert normalize_label("fraudulent") == 1
    assert normalize_label("Legitimate") == 0
    assert normalize_label("unknown") is None
    assert normalize_label(None) is None


def test_cleaning_removes_empty_duplicates_hackathons_and_preserves_missing():
    raw = pd.DataFrame([
        {
            "job_id": 1,
            "title": "Software Engineering Intern",
            "location": "Bengaluru, India",
            "salary_range": None,
            "company_profile": "<p>Real Tech Ltd</p>",
            "description": "Join our engineering team &amp; work on Python APIs. Apply at https://realtech.example.com/jobs",
            "requirements": "Python, SQL",
            "benefits": "Mentorship",
            "telecommuting": 0,
            "has_company_logo": 1,
            "has_questions": 1,
            "employment_type": "Part-time",
            "required_experience": "Internship",
            "required_education": "",
            "industry": "Software",
            "function": "Engineering",
            "fraudulent": 0,
        },
        # Exact duplicate of row 1 -> should be removed
        {
            "job_id": 2,
            "title": "Software Engineering Intern",
            "location": "Bengaluru, India",
            "salary_range": None,
            "company_profile": "<p>Real Tech Ltd</p>",
            "description": "Join our engineering team &amp; work on Python APIs. Apply at https://realtech.example.com/jobs",
            "requirements": "Python, SQL",
            "benefits": "Mentorship",
            "telecommuting": 0,
            "has_company_logo": 1,
            "has_questions": 1,
            "employment_type": "Part-time",
            "required_experience": "Internship",
            "required_education": "",
            "industry": "Software",
            "function": "Engineering",
            "fraudulent": 0,
        },
        # Empty description -> should be removed
        {
            "job_id": 3,
            "title": "Data Analyst",
            "description": "   ",
            "fraudulent": 0,
        },
        # Hackathon -> excluded from dataset scope
        {
            "job_id": 4,
            "title": "Global AI Hackathon",
            "description": "Win prizes in 48 hours of coding.",
            "fraudulent": 0,
        },
        # Valid fraudulent job posting
        {
            "job_id": 5,
            "title": "Remote Data Entry Clerk",
            "description": "No experience required. Pay registration fee of Rs 1500 first for guaranteed selection! Contact scammer@mail.example.com",
            "telecommuting": 1,
            "fraudulent": 1,
        },
    ])
    cleaned, audit = clean_and_transform_emscad(raw)
    assert audit["raw_record_count"] == 5
    assert audit["removed_excluded_hackathon"] == 1
    assert audit["removed_empty_description"] == 1
    assert audit["removed_duplicate_records"] == 1
    assert audit["final_record_count"] == 2
    assert set(cleaned["opportunity_type"]) == {"Internship", "Job"}
    # Unavailable fields stay empty (never fabricated)
    assert (cleaned["company_name"] == "").all()
    assert cleaned.loc[cleaned["record_id"] == "emscad_1", "salary_or_stipend"].iloc[0] == ""
    assert cleaned.loc[cleaned["record_id"] == "emscad_1", "application_url"].iloc[0] == "https://realtech.example.com/jobs"
    assert cleaned.loc[cleaned["record_id"] == "emscad_5", "recruiter_email"].iloc[0] == "scammer@mail.example.com"


def test_validation_rejects_hackathon_and_bad_labels():
    sample = pd.DataFrame([
        {
            "record_id": "r1",
            "opportunity_type": "Hackathon",
            "title": "Code Fest",
            "company_name": "",
            "description": "Hackathon event",
            "requirements": "",
            "location": "",
            "salary_or_stipend": "",
            "application_url": "bad-url",
            "recruiter_email": "not-email",
            "contact_information": "",
            "is_remote": False,
            "source_dataset": "EMSCAD",
            "source_url": "https://example.com/ds",
            "label": 2,
            "label_source": "manual",
            "label_confidence": "high",
            "cleaned_title": "code fest",
            "cleaned_description": "hackathon event",
            "combined_text": "code fest hackathon event",
            "description_fingerprint": "abc",
        }
    ])
    report = validate_dataframe(sample)
    assert report["passed"] is False
    codes = {e["code"] for e in report["errors"]}
    assert {"UNSUPPORTED_CATEGORY", "INVALID_LABEL", "INVALID_URL", "INVALID_EMAIL", "SINGLE_CLASS"}.issubset(codes)


def test_split_reproducibility_and_zero_leakage():
    rows = []
    for i in range(40):
        lbl = 1 if i < 10 else 0
        opp = "Internship" if i % 4 == 0 else "Job"
        # Intentionally include shared description across 2 distinct titles
        desc = f"Shared description block {i // 2} for testing group leakage."
        rows.append({
            "record_id": f"rec_{i}",
            "opportunity_type": opp,
            "title": f"Role Title {i}",
            "company_name": "",
            "description": desc,
            "requirements": "",
            "location": "Remote",
            "salary_or_stipend": "",
            "application_url": "",
            "recruiter_email": "",
            "contact_information": "",
            "is_remote": True,
            "source_dataset": "Test",
            "source_url": "https://example.com/test",
            "label": lbl,
            "label_source": "test",
            "label_confidence": "high",
            "cleaned_title": f"role title {i}",
            "cleaned_description": desc.lower(),
            "cleaned_requirements": "",
            "combined_text": f"role title {i} {desc.lower()}",
            "description_fingerprint": f"fp_{i // 2}",
        })
    df = pd.DataFrame(rows)
    X, y = separate_features_and_labels(df)
    assert len(X) == len(y) == 40
    assert "label" not in X.columns

    tr1, te1, rep1 = split_dataset(df, random_state=42)
    tr2, te2, rep2 = split_dataset(df, random_state=42)
    assert tr1.equals(tr2) and te1.equals(te2)
    assert rep1["leakage_checks"]["leakage_free"] is True
    assert set(tr1["description_fingerprint"]).isdisjoint(set(te1["description_fingerprint"]))


def test_real_generated_artifacts_pass_all_checks():
    assert DEFAULT_PROCESSED_PATH.exists()
    assert DEFAULT_TRAIN_PATH.exists()
    assert DEFAULT_TEST_PATH.exists()

    df = pd.read_csv(DEFAULT_PROCESSED_PATH, keep_default_na=False)
    for col in REQUIRED_COLUMNS:
        assert col in df.columns

    val_report = validate_dataframe(df)
    assert val_report["passed"] is True, val_report["errors"]
    assert set(df["opportunity_type"].unique()) == {"Job", "Internship"}
    assert set(df["label"].unique()) == {0, 1}

    stats = compute_statistics(df)
    assert stats["total_records"] == len(df)
    assert stats["legitimate_count"] + stats["fraudulent_count"] == len(df)

    train_df = pd.read_csv(DEFAULT_TRAIN_PATH, keep_default_na=False)
    test_df = pd.read_csv(DEFAULT_TEST_PATH, keep_default_na=False)
    assert len(train_df) + len(test_df) == len(df)
    assert set(train_df["record_id"]).isdisjoint(set(test_df["record_id"]))
    assert set(train_df["description_fingerprint"]).isdisjoint(set(test_df["description_fingerprint"]))
