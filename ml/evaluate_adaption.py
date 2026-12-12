"""Evaluate exported Adaption AutoScientist predictions against test.csv and compare with baseline.

Does NOT modify `test.csv`, does NOT train on `test.csv`, and does NOT replace
`ml/saved_models/best_model.joblib`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from evaluate import DEFAULT_EVAL_JSON, DEFAULT_TEST_PATH
from train import compute_classification_metrics

ML_DIR = Path(__file__).resolve().parent
DEFAULT_ADAPTION_REPORT = ML_DIR / "reports" / "adaption_comparison_report.json"


def evaluate_adaption_predictions(
    predictions_path: Path,
    test_path: Path = DEFAULT_TEST_PATH,
    baseline_report_path: Path = DEFAULT_EVAL_JSON,
    json_out: Path = DEFAULT_ADAPTION_REPORT,
) -> dict[str, Any]:
    """Compare Adaption predictions (CSV/JSONL with record_id, predicted_label, optional predicted_score) against baseline."""
    test_df = pd.read_csv(test_path, keep_default_na=False)
    if predictions_path.suffix.lower() == ".jsonl":
        pred_df = pd.read_json(predictions_path, lines=True)
    else:
        pred_df = pd.read_csv(predictions_path, keep_default_na=False)

    if "record_id" not in pred_df.columns or "predicted_label" not in pred_df.columns:
        raise ValueError("Predictions file must contain 'record_id' and 'predicted_label' columns.")

    merged = test_df.merge(pred_df, on="record_id", how="inner")
    if len(merged) != len(test_df):
        raise ValueError(f"Expected {len(test_df)} matched test records, got {len(merged)}.")

    y_true = merged["label"].astype(int).to_numpy()
    y_pred = merged["predicted_label"].astype(int).to_numpy()
    y_score = (
        pd.to_numeric(merged["predicted_score"], errors="coerce").fillna(0.0).to_numpy()
        if "predicted_score" in merged.columns
        else y_pred.astype(float)
    )

    overall = compute_classification_metrics(y_true, y_pred, y_score)
    job_mask = (merged["opportunity_type"] == "Job").to_numpy()
    intern_mask = (merged["opportunity_type"] == "Internship").to_numpy()

    baseline = json.loads(baseline_report_path.read_text(encoding="utf-8")) if baseline_report_path.exists() else {}

    report = {
        "adaption_predictions_file": predictions_path.name,
        "test_rows": int(len(merged)),
        "overall_metrics": overall,
        "by_opportunity_type": {
            "Job": compute_classification_metrics(y_true[job_mask], y_pred[job_mask], y_score[job_mask]) if job_mask.any() else None,
            "Internship": compute_classification_metrics(y_true[intern_mask], y_pred[intern_mask], y_score[intern_mask]) if intern_mask.any() else None,
        },
        "baseline_linear_svm": baseline.get("overall_test_metrics"),
        "production_model_replaced": False,
    }
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Adaption predictions against test.csv and Linear SVM baseline.")
    parser.add_argument("--predictions", type=Path, required=True, help="CSV or JSONL with record_id, predicted_label, [predicted_score]")
    parser.add_argument("--test", type=Path, default=DEFAULT_TEST_PATH)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_EVAL_JSON)
    parser.add_argument("--out", type=Path, default=DEFAULT_ADAPTION_REPORT)
    args = parser.parse_args()
    report = evaluate_adaption_predictions(args.predictions, args.test, args.baseline, args.out)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
