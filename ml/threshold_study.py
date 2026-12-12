"""Train-only CV threshold study for Linear SVM fraud recall vs. precision.

Reads ONLY `ml/datasets/processed/train_enriched.csv` and runs 5-fold
StratifiedGroupKFold (grouped by description_fingerprint) to evaluate
decision thresholds without touching `test.csv` or overwriting `best_model.joblib`.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from train import (
    DEFAULT_TRAIN_ENRICHED_PATH,
    META_COLUMNS,
    TEXT_COLUMN,
    build_model_pipeline,
    compute_classification_metrics,
)

ML_DIR = Path(__file__).resolve().parent
DEFAULT_OUT = ML_DIR / "reports" / "threshold_study_report.json"


def run_threshold_study(train_path: Path = DEFAULT_TRAIN_ENRICHED_PATH, out_path: Path = DEFAULT_OUT) -> dict:
    df = pd.read_csv(train_path, keep_default_na=False)
    X = df[[TEXT_COLUMN, *META_COLUMNS]]
    y = df["label"].astype(int).to_numpy()
    groups = df["description_fingerprint"].astype(str).to_numpy()

    cv = StratifiedGroupKFold(n_splits=5)
    oof_scores = np.zeros(len(df), dtype=float)

    for tr_idx, va_idx in cv.split(X, y, groups):
        pipe = build_model_pipeline("linear_svm")
        pipe.fit(X.iloc[tr_idx], y[tr_idx])
        oof_scores[va_idx] = pipe.decision_function(X.iloc[va_idx])

    thresholds = [-0.4, -0.25, -0.15, -0.1, 0.0, 0.1]
    results = []
    for thr in thresholds:
        y_pred = (oof_scores >= thr).astype(int)
        metrics = compute_classification_metrics(y, y_pred, oof_scores)
        results.append({
            "decision_threshold": thr,
            "accuracy": metrics["accuracy"],
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "f1_score": metrics["f1_score"],
            "macro_f1": metrics["macro_f1"],
            "pr_auc": metrics["pr_auc"],
            "roc_auc": metrics["roc_auc"],
            "fp": metrics["confusion_matrix"]["fp"],
            "fn": metrics["confusion_matrix"]["fn"],
            "tp": metrics["confusion_matrix"]["tp"],
        })

    report = {
        "dataset": "train_enriched.csv",
        "rows": int(len(df)),
        "cv": "5-fold StratifiedGroupKFold",
        "thresholds": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_threshold_study()
    print(json.dumps(rep, indent=2))
