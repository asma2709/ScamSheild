"""Tests for Phase 7 ML training & cross-validation pipeline (train_enriched.csv only)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from train import build_model_pipeline, cross_validate_model, run_training_and_cv  # noqa: E402


def _synthetic_grouped_df() -> pd.DataFrame:
    rows = []
    for i in range(30):
        is_fraud = i % 3 == 0
        opp = "Internship" if i % 4 == 0 else "Job"
        rows.append({
            "record_id": f"rec_{i}",
            "opportunity_type": opp,
            "combined_text": (
                f"urgent pay registration fee deposit {i} guaranteed selection"
                if is_fraud
                else f"software developer backend engineering role {i} python sql"
            ),
            "description_fingerprint": f"fp_{i // 2}",  # 15 distinct groups
            "has_fee_phrase": int(is_fraud),
            "has_urgency_phrase": int(is_fraud),
            "has_anonymized_contact": 0,
            "word_count": 8,
            "is_internship": int(opp == "Internship"),
            "label": int(is_fraud),
        })
    return pd.DataFrame(rows)


def test_build_model_pipeline_uses_balanced_weights():
    lr = build_model_pipeline("logistic_regression")
    svm = build_model_pipeline("linear_svm")
    assert lr.named_steps["classifier"].class_weight == "balanced"
    assert svm.named_steps["classifier"].class_weight == "balanced"
    with pytest.raises(ValueError, match="Unsupported model_name"):
        build_model_pipeline("random_forest")


def test_cross_validate_model_computes_all_metrics_and_slices():
    df = _synthetic_grouped_df()
    res = cross_validate_model(df, model_name="logistic_regression", n_splits=3, min_df=1)
    overall = res["overall_oof"]
    for key in ("accuracy", "precision", "recall", "f1_score", "macro_f1", "pr_auc", "roc_auc", "confusion_matrix"):
        assert key in overall
    assert "Job" in res["by_opportunity_type"]
    assert "Internship" in res["by_opportunity_type"]
    assert len(res["folds"]) == 3


def test_run_training_refuses_test_csv_and_saves_artifacts(tmp_path: Path):
    with pytest.raises(ValueError, match="test.csv"):
        run_training_and_cv(train_path=Path("test.csv"))

    df = _synthetic_grouped_df()
    train_csv = tmp_path / "train_enriched.csv"
    df.to_csv(train_csv, index=False)

    models_dir = tmp_path / "saved_models"
    json_out = tmp_path / "cv.json"
    md_out = tmp_path / "cv.md"

    report = run_training_and_cv(
        train_path=train_csv,
        models_dir=models_dir,
        json_out=json_out,
        md_out=md_out,
        n_splits=3,
        min_df=1,
    )
    assert report["test_data_used"] is False
    assert report["best_model"] in ("logistic_regression", "linear_svm")
    assert (models_dir / "logistic_regression.joblib").exists()
    assert (models_dir / "linear_svm.joblib").exists()
    assert (models_dir / "best_model.joblib").exists()
    assert (models_dir / "model_metadata.json").exists()
    assert json_out.exists()
    assert md_out.exists()
