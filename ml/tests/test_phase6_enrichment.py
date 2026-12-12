"""Tests for Phase 6 – Option A: deterministic train-only enrichment & validation."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from prepare_training_data import (  # noqa: E402
    DEFAULT_ENRICHED_OUTPUT,
    DEFAULT_TRAIN_INPUT,
    compute_text_length_bucket,
    enrich_training_dataframe,
    extract_deterministic_features,
    run_enrichment,
)
from validate_dataset import validate_dataframe, validate_train_test_separation  # noqa: E402

DEFAULT_TEST_INPUT = ML_DIR / "datasets" / "processed" / "test.csv"


def test_deterministic_feature_extraction():
    row = {
        "opportunity_type": "Internship",
        "description": "Selected! Pay registration fee of Rs 1999. Apply today. #EMAIL_abc123#",
        "combined_text": "data intern pay registration fee apply today emailtoken " * 10,
    }
    feats = extract_deterministic_features(row)
    assert feats["has_fee_phrase"] == 1
    assert feats["has_urgency_phrase"] == 1
    assert feats["has_anonymized_contact"] == 1
    assert feats["is_internship"] == 1
    assert feats["text_length_bucket"] == "medium"
    assert feats["word_count"] == 80


def test_text_length_buckets():
    assert compute_text_length_bucket(10) == "short"
    assert compute_text_length_bucket(49) == "short"
    assert compute_text_length_bucket(50) == "medium"
    assert compute_text_length_bucket(199) == "medium"
    assert compute_text_length_bucket(200) == "long"


def test_enrichment_preserves_rows_labels_provenance_and_is_repeatable():
    sample = pd.DataFrame([
        {
            "record_id": "emscad_1",
            "opportunity_type": "Job",
            "title": "Software Engineer",
            "company_name": "",
            "description": "Build backend APIs in Python.",
            "combined_text": "software engineer build backend apis in python with fastapi and mongodb " * 4,
            "label": 0,
            "source_dataset": "EMSCAD",
            "source_url": "https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction",
            "label_source": "EMSCAD human-annotated fraudulent flag",
            "label_confidence": "high",
            "description_fingerprint": "fp1",
        },
        {
            "record_id": "emscad_2",
            "opportunity_type": "Internship",
            "title": "Data Intern",
            "company_name": "",
            "description": "Urgent! Pay security deposit immediately.",
            "combined_text": "data intern urgent pay security deposit immediately",
            "label": 1,
            "source_dataset": "EMSCAD",
            "source_url": "https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction",
            "label_source": "EMSCAD human-annotated fraudulent flag",
            "label_confidence": "high",
            "description_fingerprint": "fp2",
        },
    ])
    first = enrich_training_dataframe(sample)
    second = enrich_training_dataframe(sample)
    assert first.equals(second)
    assert len(first) == len(sample)
    assert first["record_id"].equals(sample["record_id"])
    assert first["label"].equals(sample["label"])
    assert first["source_dataset"].equals(sample["source_dataset"])
    assert first["label_source"].equals(sample["label_source"])


def test_refuses_to_enrich_test_csv():
    with pytest.raises(ValueError, match="test.csv"):
        run_enrichment(train_path=Path("test.csv"))


def test_text_quality_warnings_do_not_drop_rows():
    base = {
        "record_id": "r1",
        "opportunity_type": "Job",
        "title": "Short post",
        "company_name": "",
        "description": "Short description.",
        "requirements": "",
        "location": "",
        "salary_or_stipend": "",
        "application_url": "",
        "recruiter_email": "",
        "contact_information": "",
        "is_remote": False,
        "source_dataset": "EMSCAD",
        "source_url": "https://example.com/dataset",
        "label": 0,
        "label_source": "test",
        "label_confidence": "high",
        "cleaned_description": "short description",
        "combined_text": "12345 67890 !!!",
        "description_fingerprint": "fp_short",
    }
    df = pd.DataFrame([
        base,
        {**base, "record_id": "r2", "label": 1, "description_fingerprint": "fp_short_2", "combined_text": "pay registration fee " * 10},
    ])
    report = validate_dataframe(df)
    assert report["passed"] is True
    assert report["total_records"] == 2
    codes = {w["code"] for w in report["warnings"]}
    assert "SHORT_COMBINED_TEXT" in codes
    assert "HIGH_NON_ALPHA_TEXT" in codes


def test_train_test_separation_detects_overlap_and_passes_on_processed():
    train_df = pd.read_csv(DEFAULT_ENRICHED_OUTPUT if DEFAULT_ENRICHED_OUTPUT.exists() else DEFAULT_TRAIN_INPUT, keep_default_na=False)
    test_df = pd.read_csv(DEFAULT_TEST_INPUT, keep_default_na=False)

    sep_report = validate_train_test_separation(train_df, test_df)
    assert sep_report["passed"] is True
    assert sep_report["overlapping_record_ids"] == 0
    assert sep_report["overlapping_description_fingerprints"] == 0

    # Inject synthetic overlap in-memory to verify detector catches leakage
    leaked_train = pd.concat([train_df.head(5), test_df.head(1)], ignore_index=True)
    leaked_report = validate_train_test_separation(leaked_train, test_df)
    assert leaked_report["passed"] is False
    assert leaked_report["overlapping_record_ids"] >= 1
    assert leaked_report["overlapping_description_fingerprints"] >= 1
