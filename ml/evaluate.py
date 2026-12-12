"""ScamShield AI – Phase 8 Final Holdout Evaluation (test.csv, read-only).

Evaluates the already-selected `ml/saved_models/best_model.joblib` (Linear SVM)
on `ml/datasets/processed/test.csv` exactly once without retraining, tuning,
refitting, or modifying `test.csv`.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from prepare_training_data import enrich_training_dataframe
from train import META_COLUMNS, TEXT_COLUMN, _continuous_scores, compute_classification_metrics

ML_DIR = Path(__file__).resolve().parent
DEFAULT_TEST_PATH = ML_DIR / "datasets" / "processed" / "test.csv"
DEFAULT_MODEL_PATH = ML_DIR / "saved_models" / "best_model.joblib"
DEFAULT_META_PATH = ML_DIR / "saved_models" / "model_metadata.json"
DEFAULT_EVAL_JSON = ML_DIR / "reports" / "final_test_evaluation_report.json"
DEFAULT_EVAL_MD = ML_DIR / "reports" / "final_test_evaluation_report.md"


def evaluate_holdout(
    test_path: Path = DEFAULT_TEST_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    meta_path: Path = DEFAULT_META_PATH,
    json_out: Path = DEFAULT_EVAL_JSON,
    md_out: Path = DEFAULT_EVAL_MD,
) -> dict[str, Any]:
    """Evaluate the frozen best model on test.csv in memory and write evaluation reports."""
    test_df = pd.read_csv(test_path, keep_default_na=False)
    enriched_test = enrich_training_dataframe(test_df)

    model = joblib.load(model_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    X_test = enriched_test[[TEXT_COLUMN, *META_COLUMNS]].copy()
    X_test[TEXT_COLUMN] = X_test[TEXT_COLUMN].fillna("").astype(str)
    for col in META_COLUMNS:
        X_test[col] = pd.to_numeric(X_test[col], errors="coerce").fillna(0.0)

    y_true = enriched_test["label"].astype(int).to_numpy()
    y_pred = model.predict(X_test)
    y_score = _continuous_scores(model, X_test)

    overall = compute_classification_metrics(y_true, y_pred, y_score)

    job_mask = (enriched_test["opportunity_type"] == "Job").to_numpy()
    intern_mask = (enriched_test["opportunity_type"] == "Internship").to_numpy()

    by_opportunity_type = {
        "Job": compute_classification_metrics(y_true[job_mask], y_pred[job_mask], y_score[job_mask]) if job_mask.any() else None,
        "Internship": compute_classification_metrics(y_true[intern_mask], y_pred[intern_mask], y_score[intern_mask]) if intern_mask.any() else None,
    }

    intern_fraud = int(((enriched_test["opportunity_type"] == "Internship") & (enriched_test["label"].astype(int) == 1)).sum())
    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "test_file": test_path.name,
        "test_rows": int(len(enriched_test)),
        "model_path": model_path.name,
        "selected_model": meta.get("best_model", "linear_svm"),
        "model_version": meta.get("model_version", "phase7-linear_svm-v1"),
        "retrained_or_tuned_on_test": False,
        "overall_test_metrics": overall,
        "by_opportunity_type": by_opportunity_type,
        "limitations": [
            f"test.csv contains only {intern_fraud} fraudulent Internship records out of {int(intern_mask.sum())} total Internships, so Internship recall/F1 has very high variance and cannot robustly measure real-world student internship scams."
        ],
    }

    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_out.write_text(format_eval_markdown(report), encoding="utf-8")
    return report


def format_eval_markdown(report: dict[str, Any]) -> str:
    """Format final holdout evaluation report as Markdown."""
    m = report["overall_test_metrics"]
    cm = m["confusion_matrix"]
    lines = [
        "# ScamShield AI – Phase 8 Final Holdout Evaluation Report",
        "",
        f"- **Holdout File:** `{report['test_file']}` (`{report['test_rows']:,}` rows, read-only)",
        f"- **Frozen Model:** `{report['selected_model']}` (`{report['model_path']}`)",
        f"- **Retrained or Tuned on Test:** `{report['retrained_or_tuned_on_test']}`",
        "",
        "## Overall Holdout Metrics",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Accuracy | {m['accuracy']:.4f} |",
        f"| Precision | {m['precision']:.4f} |",
        f"| Recall (Fraud) | {m['recall']:.4f} |",
        f"| F1-score | {m['f1_score']:.4f} |",
        f"| Macro F1 | {m['macro_f1']:.4f} |",
        f"| PR-AUC | {m['pr_auc']:.4f} |",
        f"| ROC-AUC | {m['roc_auc']:.4f} |",
        "",
        f"- **Confusion Matrix:** `TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}`",
        "",
        "## Separate Job vs. Internship Results",
        "",
    ]
    for opp_type in ("Job", "Internship"):
        s = report["by_opportunity_type"].get(opp_type)
        if s:
            scm = s["confusion_matrix"]
            lines.append(
                f"- **{opp_type}** (`n={s['support_total']}`, fraud=`{s['support_fraudulent']}`): "
                f"Accuracy `{s['accuracy']:.4f}`, Precision `{s['precision']:.4f}`, Recall `{s['recall']:.4f}`, "
                f"F1 `{s['f1_score']:.4f}`, Macro F1 `{s['macro_f1']:.4f}`, PR-AUC `{s['pr_auc']}`, ROC-AUC `{s['roc_auc']}`, "
                f"CM `TN={scm['tn']}, FP={scm['fp']}, FN={scm['fn']}, TP={scm['tp']}`"
            )
    lines.extend(["", "## Limitations", "", f"- {report['limitations'][0]}"])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate frozen best_model.joblib on test.csv.")
    parser.add_argument("--test", type=Path, default=DEFAULT_TEST_PATH)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--meta", type=Path, default=DEFAULT_META_PATH)
    parser.add_argument("--json", type=Path, default=DEFAULT_EVAL_JSON)
    parser.add_argument("--md", type=Path, default=DEFAULT_EVAL_MD)
    args = parser.parse_args()
    report = evaluate_holdout(args.test, args.model, args.meta, args.json, args.md)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
