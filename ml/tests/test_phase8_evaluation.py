"""Tests for Phase 8 holdout evaluation & inference modules."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from evaluate import evaluate_holdout  # noqa: E402
from predict import predict_opportunity  # noqa: E402
from train import run_training_and_cv  # noqa: E402


def test_predict_opportunity_returns_expected_structure():
    legit = predict_opportunity(
        title="Backend Python Developer",
        description="Full-time role building FastAPI microservices. Technical interview required. No fees.",
        opportunity_type="Job",
        company_profile="Established software company.",
    )
    scam = predict_opportunity(
        title="Data Analyst Intern",
        description="No interview required. Pay registration fee of Rs 1999 immediately via bank transfer. Urgent payment.",
        opportunity_type="Internship",
    )
    for res in (legit, scam):
        assert res["prediction"] in (0, 1)
        assert res["prediction_label"] in ("Legitimate", "Fraudulent")
        assert 0.0 <= res["risk_score"] <= 100.0
        assert res["risk_level"] in ("Low", "Medium", "High")
        assert "has_fee_phrase" in res["signals"]
    assert scam["signals"]["has_fee_phrase"] == 1
    assert scam["signals"]["is_internship"] == 1
    assert scam["risk_score"] > legit["risk_score"]


def test_evaluate_holdout_on_synthetic_data_without_refitting(tmp_path: Path):
    rows = []
    for i in range(24):
        is_fraud = i % 3 == 0
        opp = "Internship" if i % 4 == 0 else "Job"
        rows.append({
            "record_id": f"rec_{i}",
            "opportunity_type": opp,
            "combined_text": (
                f"urgent pay registration fee deposit {i} guaranteed selection"
                if is_fraud
                else f"software engineer backend api development {i} python"
            ),
            "description": "urgent pay registration fee" if is_fraud else "software engineer",
            "description_fingerprint": f"fp_{i // 2}",
            "has_fee_phrase": int(is_fraud),
            "has_urgency_phrase": int(is_fraud),
            "has_anonymized_contact": 0,
            "word_count": 8,
            "is_internship": int(opp == "Internship"),
            "label": int(is_fraud),
        })
    df = pd.DataFrame(rows)
    train_csv = tmp_path / "train.csv"
    test_csv = tmp_path / "test.csv"
    df.iloc[:16].to_csv(train_csv, index=False)
    df.iloc[16:].to_csv(test_csv, index=False)

    models_dir = tmp_path / "models"
    run_training_and_cv(
        train_path=train_csv,
        models_dir=models_dir,
        json_out=tmp_path / "cv.json",
        md_out=tmp_path / "cv.md",
        n_splits=2,
        min_df=1,
    )

    eval_report = evaluate_holdout(
        test_path=test_csv,
        model_path=models_dir / "best_model.joblib",
        meta_path=models_dir / "model_metadata.json",
        json_out=tmp_path / "eval.json",
        md_out=tmp_path / "eval.md",
    )
    assert eval_report["retrained_or_tuned_on_test"] is False
    assert eval_report["test_rows"] == 8
    assert "overall_test_metrics" in eval_report
    assert (tmp_path / "eval.json").exists()
    assert (tmp_path / "eval.md").exists()
