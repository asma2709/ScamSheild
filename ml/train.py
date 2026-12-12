"""ScamShield AI – Phase 7 ML Training & Cross-Validation Pipeline.

Trains and compares Logistic Regression and Linear SVM using TF-IDF + Phase 6
deterministic metadata features exclusively on `train_enriched.csv` with
leakage-free `StratifiedGroupKFold` cross-validation (grouped by
`description_fingerprint`).

Does NOT touch or evaluate on `test.csv`.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MaxAbsScaler
from sklearn.svm import LinearSVC

ML_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = ML_DIR / "datasets" / "processed"
SAVED_MODELS_DIR = ML_DIR / "saved_models"
REPORTS_DIR = ML_DIR / "reports"

DEFAULT_TRAIN_ENRICHED_PATH = PROCESSED_DIR / "train_enriched.csv"
DEFAULT_CV_JSON = REPORTS_DIR / "cv_evaluation_report.json"
DEFAULT_CV_MD = REPORTS_DIR / "cv_evaluation_report.md"

RANDOM_SEED = 42
TEXT_COLUMN = "combined_text"
META_COLUMNS = [
    "has_fee_phrase",
    "has_urgency_phrase",
    "has_anonymized_contact",
    "word_count",
    "is_internship",
]


def build_model_pipeline(
    model_name: str,
    max_features: int = 30000,
    min_df: int = 2,
    random_state: int = RANDOM_SEED,
) -> Pipeline:
    """Build an unfitted leakage-free sklearn Pipeline (TF-IDF + metadata + classifier)."""
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=min_df,
                    max_features=max_features,
                    sublinear_tf=True,
                ),
                TEXT_COLUMN,
            ),
            ("meta", MaxAbsScaler(), META_COLUMNS),
        ],
        remainder="drop",
    )

    if model_name == "logistic_regression":
        clf = LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=random_state,
            solver="lbfgs",
        )
    elif model_name == "linear_svm":
        clf = LinearSVC(
            class_weight="balanced",
            max_iter=3000,
            random_state=random_state,
            dual="auto",
        )
    else:
        raise ValueError(f"Unsupported model_name: {model_name}")

    return Pipeline([("features", preprocessor), ("classifier", clf)])


def _continuous_scores(pipeline: Pipeline, X: pd.DataFrame) -> np.ndarray:
    """Return continuous positive-class scores for PR-AUC and ROC-AUC."""
    clf = pipeline.named_steps["classifier"]
    if hasattr(clf, "predict_proba"):
        return pipeline.predict_proba(X)[:, 1]
    return pipeline.decision_function(X)


def compute_classification_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_score: np.ndarray,
) -> dict[str, Any]:
    """Compute all required binary classification metrics and confusion matrix."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    unique_classes = np.unique(y_true)
    has_both = len(unique_classes) == 2

    return {
        "support_total": int(len(y_true)),
        "support_legitimate": int((y_true == 0).sum()),
        "support_fraudulent": int((y_true == 1).sum()),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_score)), 4) if has_both else None,
        "roc_auc": round(float(roc_auc_score(y_true, y_score)), 4) if has_both else None,
        "confusion_matrix": {
            "labels": ["legitimate (0)", "fraudulent (1)"],
            "matrix": cm.tolist(),
            "tn": int(cm[0, 0]),
            "fp": int(cm[0, 1]),
            "fn": int(cm[1, 0]),
            "tp": int(cm[1, 1]),
        },
    }


def _prepare_cv_features(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.Series]:
    """Extract feature DataFrame, labels, groups, and stratification target."""
    required = {TEXT_COLUMN, *META_COLUMNS, "label", "description_fingerprint", "opportunity_type"}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"train_enriched DataFrame is missing required columns: {missing}")

    X = df[[TEXT_COLUMN, *META_COLUMNS]].copy()
    X[TEXT_COLUMN] = X[TEXT_COLUMN].fillna("").astype(str)
    for col in META_COLUMNS:
        X[col] = pd.to_numeric(X[col], errors="coerce").fillna(0.0)

    y = df["label"].astype(int).to_numpy()
    groups = df["description_fingerprint"].astype(str).to_numpy()
    strat_target = df["opportunity_type"].astype(str) + "_" + df["label"].astype(str)
    return X, y, groups, strat_target


def cross_validate_model(
    df: pd.DataFrame,
    model_name: str,
    n_splits: int = 5,
    max_features: int = 30000,
    min_df: int = 2,
    random_state: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Run leakage-free StratifiedGroupKFold CV for a single model."""
    X, y, groups, strat_target = _prepare_cv_features(df)

    # Fall back to label-only stratification if any combined stratum has fewer groups than n_splits.
    min_groups = df.assign(_s=strat_target).groupby("_s")["description_fingerprint"].nunique().min()
    cv_target = strat_target.to_numpy() if min_groups >= n_splits else y
    strat_basis = "opportunity_type + label" if min_groups >= n_splits else "label"

    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    oof_pred = np.zeros(len(df), dtype=int)
    oof_score = np.zeros(len(df), dtype=float)
    fold_summaries: list[dict[str, Any]] = []

    for fold_idx, (tr_idx, val_idx) in enumerate(splitter.split(X, cv_target, groups), start=1):
        tr_groups = set(groups[tr_idx])
        val_groups = set(groups[val_idx])
        assert len(tr_groups & val_groups) == 0, f"Group leakage detected in fold {fold_idx}!"

        pipe = build_model_pipeline(
            model_name=model_name,
            max_features=max_features,
            min_df=min_df,
            random_state=random_state,
        )
        pipe.fit(X.iloc[tr_idx], y[tr_idx])
        fold_pred = pipe.predict(X.iloc[val_idx])
        fold_score = _continuous_scores(pipe, X.iloc[val_idx])

        oof_pred[val_idx] = fold_pred
        oof_score[val_idx] = fold_score
        fold_metrics = compute_classification_metrics(y[val_idx], fold_pred, fold_score)
        fold_summaries.append({
            "fold": fold_idx,
            "train_rows": int(len(tr_idx)),
            "val_rows": int(len(val_idx)),
            "f1_score": fold_metrics["f1_score"],
            "macro_f1": fold_metrics["macro_f1"],
            "pr_auc": fold_metrics["pr_auc"],
            "roc_auc": fold_metrics["roc_auc"],
        })

    overall = compute_classification_metrics(y, oof_pred, oof_score)
    job_mask = (df["opportunity_type"] == "Job").to_numpy()
    intern_mask = (df["opportunity_type"] == "Internship").to_numpy()

    by_opportunity_type = {
        "Job": compute_classification_metrics(y[job_mask], oof_pred[job_mask], oof_score[job_mask]) if job_mask.any() else None,
        "Internship": compute_classification_metrics(y[intern_mask], oof_pred[intern_mask], oof_score[intern_mask]) if intern_mask.any() else None,
    }

    return {
        "model_name": model_name,
        "stratification_basis": strat_basis,
        "n_splits": n_splits,
        "overall_oof": overall,
        "by_opportunity_type": by_opportunity_type,
        "folds": fold_summaries,
    }


def format_cv_markdown(report: dict[str, Any]) -> str:
    """Format Phase 7 CV comparison report as readable Markdown."""
    lines = [
        "# ScamShield AI – Phase 7 Cross-Validation Report (Train Set Only)",
        "",
        f"- **Training File:** `{report['training_file']}` (`{report['training_rows']:,}` rows; `test.csv` untouched)",
        f"- **Cross-Validation:** `{report['n_splits']}-fold StratifiedGroupKFold` grouped by `description_fingerprint`",
        f"- **Selected Best Model (by Macro F1 / PR-AUC):** `{report['best_model']}`",
        "",
        "## Overall Out-of-Fold Model Comparison",
        "",
        "| Model | Accuracy | Precision | Recall | F1 | Macro F1 | PR-AUC | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("logistic_regression", "linear_svm"):
        m = report["models"][name]["overall_oof"]
        lines.append(
            f"| `{name}` | {m['accuracy']:.4f} | {m['precision']:.4f} | {m['recall']:.4f} | "
            f"{m['f1_score']:.4f} | {m['macro_f1']:.4f} | {m['pr_auc']:.4f} | {m['roc_auc']:.4f} |"
        )

    lines.extend(["", "## Separate Job vs. Internship Performance", ""])
    for name in ("logistic_regression", "linear_svm"):
        lines.append(f"### `{name}`")
        for opp_type in ("Job", "Internship"):
            s = report["models"][name]["by_opportunity_type"].get(opp_type)
            if s:
                cm = s["confusion_matrix"]
                lines.append(
                    f"- **{opp_type}** (`n={s['support_total']}`, fraud=`{s['support_fraudulent']}`): "
                    f"Precision `{s['precision']:.4f}`, Recall `{s['recall']:.4f}`, F1 `{s['f1_score']:.4f}`, "
                    f"Macro F1 `{s['macro_f1']:.4f}`, PR-AUC `{s['pr_auc']}`, ROC-AUC `{s['roc_auc']}`, "
                    f"CM `TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}`"
                )
        lines.append("")

    lines.extend([
        "## Limitations",
        "",
        f"- {report['limitations'][0]}",
    ])
    return "\n".join(lines) + "\n"


def run_training_and_cv(
    train_path: Path = DEFAULT_TRAIN_ENRICHED_PATH,
    models_dir: Path = SAVED_MODELS_DIR,
    json_out: Path = DEFAULT_CV_JSON,
    md_out: Path = DEFAULT_CV_MD,
    n_splits: int = 5,
    max_features: int = 30000,
    min_df: int = 2,
) -> dict[str, Any]:
    """Run leakage-free CV for Logistic Regression & Linear SVM, fit on full train_enriched, and save artifacts."""
    if train_path.name == "test.csv":
        raise ValueError("Refusing to train on test.csv; test data must remain untouched.")

    df = pd.read_csv(train_path, keep_default_na=False)
    models_dir.mkdir(parents=True, exist_ok=True)
    json_out.parent.mkdir(parents=True, exist_ok=True)

    results: dict[str, Any] = {}
    for model_name in ("logistic_regression", "linear_svm"):
        results[model_name] = cross_validate_model(
            df,
            model_name=model_name,
            n_splits=n_splits,
            max_features=max_features,
            min_df=min_df,
        )

    # Select best model by Macro F1, breaking ties by PR-AUC.
    best_model = max(
        ("logistic_regression", "linear_svm"),
        key=lambda m: (
            results[m]["overall_oof"]["macro_f1"],
            results[m]["overall_oof"]["pr_auc"] or 0.0,
        ),
    )

    # Fit final candidate pipelines on full train_enriched.csv (no test data used).
    X_full, y_full, _, _ = _prepare_cv_features(df)
    saved_paths: dict[str, str] = {}
    for model_name in ("logistic_regression", "linear_svm"):
        fitted = build_model_pipeline(model_name=model_name, max_features=max_features, min_df=min_df)
        fitted.fit(X_full, y_full)
        out_path = models_dir / f"{model_name}.joblib"
        joblib.dump(fitted, out_path)
        saved_paths[model_name] = str(out_path.name)
        if model_name == best_model:
            best_path = models_dir / "best_model.joblib"
            joblib.dump(fitted, best_path)
            saved_paths["best_model"] = str(best_path.name)

    intern_fraud_count = int(((df["opportunity_type"] == "Internship") & (df["label"].astype(int) == 1)).sum())
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "training_file": train_path.name,
        "training_rows": int(len(df)),
        "test_data_used": False,
        "n_splits": n_splits,
        "best_model": best_model,
        "saved_artifacts": saved_paths,
        "models": results,
        "limitations": [
            f"Only {intern_fraud_count} fraudulent Internship records exist in {train_path.name}, so Internship slice metrics have high variance and may under-represent modern student-targeted internship scams."
        ],
    }

    (models_dir / "model_metadata.json").write_text(
        json.dumps(
            {
                "best_model": best_model,
                "model_version": f"phase7-{best_model}-v1",
                "trained_on": train_path.name,
                "training_rows": int(len(df)),
                "text_column": TEXT_COLUMN,
                "meta_columns": META_COLUMNS,
                "saved_artifacts": saved_paths,
                "cv_summary": {
                    m: results[m]["overall_oof"] for m in ("logistic_regression", "linear_svm")
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_out.write_text(format_cv_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and cross-validate ScamShield AI models on train_enriched.csv.")
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN_ENRICHED_PATH, help="Path to train_enriched.csv")
    parser.add_argument("--models-dir", type=Path, default=SAVED_MODELS_DIR, help="Output directory for .joblib models")
    parser.add_argument("--json", type=Path, default=DEFAULT_CV_JSON, help="Output CV JSON report path")
    parser.add_argument("--md", type=Path, default=DEFAULT_CV_MD, help="Output CV Markdown report path")
    parser.add_argument("--splits", type=int, default=5, help="Number of StratifiedGroupKFold splits")
    args = parser.parse_args()
    report = run_training_and_cv(args.train, args.models_dir, args.json, args.md, n_splits=args.splits)
    print(json.dumps({
        "best_model": report["best_model"],
        "logistic_regression": report["models"]["logistic_regression"]["overall_oof"],
        "linear_svm": report["models"]["linear_svm"]["overall_oof"],
    }, indent=2))


if __name__ == "__main__":
    main()
