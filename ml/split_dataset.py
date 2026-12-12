"""Reproducible, leakage-free 80:20 train/test split for ScamShield AI (Phase 5).

Prepares training and testing datasets for Phase 6 without training any model.
Uses StratifiedGroupKFold grouped by `description_fingerprint` so identical
descriptions never appear in both train and test splits, while preserving the
class and opportunity-type distributions as closely as possible.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from preprocessing import DEFAULT_PROCESSED_PATH

PROCESSED_DIR = Path(__file__).resolve().parent / "datasets" / "processed"
REPORTS_DIR = Path(__file__).resolve().parent / "reports"
DEFAULT_TRAIN_PATH = PROCESSED_DIR / "train.csv"
DEFAULT_TEST_PATH = PROCESSED_DIR / "test.csv"
DEFAULT_SPLIT_JSON = REPORTS_DIR / "split_report.json"
DEFAULT_SPLIT_MD = REPORTS_DIR / "split_report.md"

RANDOM_SEED = 42
FEATURE_COLUMNS = (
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
    "has_company_logo",
    "has_questions",
    "employment_type",
    "required_experience",
    "required_education",
    "industry",
    "function",
    "cleaned_title",
    "cleaned_description",
    "cleaned_requirements",
    "combined_text",
    "description_fingerprint",
    "source_dataset",
)


def separate_features_and_labels(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Separate input feature columns (X) from binary target label (y)."""
    if "label" not in df.columns:
        raise ValueError("Dataset must contain a 'label' column.")
    feature_cols = [c for c in FEATURE_COLUMNS if c in df.columns]
    X = df[feature_cols].copy()
    y = df["label"].astype(int).copy()
    return X, y


def split_dataset(
    df: pd.DataFrame,
    test_ratio: float = 0.20,
    random_state: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Create a reproducible, leakage-free stratified group 80:20 train/test split."""
    if len(df) < 10:
        raise ValueError(f"Dataset has only {len(df)} rows; too small for a reliable 80:20 split.")

    n_splits = max(2, round(1.0 / test_ratio))
    groups = df["description_fingerprint"].astype(str)

    # Stratify jointly on opportunity_type + label when every stratum has enough distinct groups.
    strat_target = df["opportunity_type"].astype(str) + "_" + df["label"].astype(str)
    min_group_per_stratum = df.assign(_s=strat_target).groupby("_s")["description_fingerprint"].nunique().min()
    if min_group_per_stratum < n_splits:
        strat_target = df["label"].astype(int)
        stratification_basis = "label"
    else:
        stratification_basis = "opportunity_type + label"

    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    overall_fraud_rate = float(df["label"].mean())

    best_fold = None
    best_score = float("inf")
    for train_idx, test_idx in splitter.split(df, strat_target, groups):
        size_err = abs((len(test_idx) / len(df)) - test_ratio)
        rate_err = abs(float(df.iloc[test_idx]["label"].mean()) - overall_fraud_rate)
        score = size_err + 2.0 * rate_err
        if score < best_score:
            best_score = score
            best_fold = (train_idx, test_idx)

    assert best_fold is not None
    train_idx, test_idx = best_fold
    train_df = df.iloc[train_idx].reset_index(drop=True)
    test_df = df.iloc[test_idx].reset_index(drop=True)

    # Leakage verification
    train_fp = set(train_df["description_fingerprint"])
    test_fp = set(test_df["description_fingerprint"])
    overlap_fp = len(train_fp & test_fp)
    overlap_ids = len(set(train_df["record_id"]) & set(test_df["record_id"]))
    if overlap_fp > 0 or overlap_ids > 0:
        raise RuntimeError(f"Data leakage detected after group split: {overlap_fp} overlapping descriptions, {overlap_ids} overlapping IDs.")

    def _summary(sub: pd.DataFrame) -> dict[str, Any]:
        n = int(len(sub))
        fraud = int((sub["label"] == 1).sum())
        legit = int((sub["label"] == 0).sum())
        return {
            "total": n,
            "pct_of_dataset": round((n / len(df)) * 100.0, 2),
            "legitimate_count": legit,
            "fraudulent_count": fraud,
            "fraudulent_pct": round((fraud / n) * 100.0, 2) if n else 0.0,
            "job_count": int((sub["opportunity_type"] == "Job").sum()),
            "internship_count": int((sub["opportunity_type"] == "Internship").sum()),
            "internship_fraudulent_count": int(((sub["opportunity_type"] == "Internship") & (sub["label"] == 1)).sum()),
        }

    report = {
        "random_seed": random_state,
        "target_split": "80:20",
        "method": f"StratifiedGroupKFold(n_splits={n_splits}, shuffle=True, random_state={random_state}) grouped by description_fingerprint",
        "stratification_basis": stratification_basis,
        "total_records": int(len(df)),
        "train": _summary(train_df),
        "test": _summary(test_df),
        "leakage_checks": {
            "overlapping_record_ids": overlap_ids,
            "overlapping_description_fingerprints": overlap_fp,
            "leakage_free": overlap_ids == 0 and overlap_fp == 0,
        },
        "limitations": [],
    }
    if report["test"]["internship_fraudulent_count"] < 5:
        report["limitations"].append(
            f"Fraudulent Internship samples are scarce in EMSCAD ({int(((df['opportunity_type'] == 'Internship') & (df['label'] == 1)).sum())} total; {report['test']['internship_fraudulent_count']} in test set). Evaluate internship slice carefully in Phase 6."
        )
    return train_df, test_df, report


def format_split_markdown(report: dict[str, Any]) -> str:
    """Format split summary as Markdown."""
    tr = report["train"]
    te = report["test"]
    lines = [
        "# ScamShield AI – Train / Test Split Report (Phase 5)",
        "",
        f"- **Method:** `{report['method']}`",
        f"- **Stratification basis:** `{report['stratification_basis']}`",
        f"- **Random seed:** `{report['random_seed']}`",
        f"- **Total records:** {report['total_records']:,}",
        f"- **Overlapping `record_id`:** {report['leakage_checks']['overlapping_record_ids']}",
        f"- **Overlapping `description_fingerprint`:** {report['leakage_checks']['overlapping_description_fingerprints']}",
        "",
        "| Split | Total | % Dataset | Legitimate (0) | Fraudulent (1) | Fraud % | Jobs | Internships (Fraud) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        f"| Train | {tr['total']:,} | {tr['pct_of_dataset']}% | {tr['legitimate_count']:,} | {tr['fraudulent_count']:,} | {tr['fraudulent_pct']}% | {tr['job_count']:,} | {tr['internship_count']:,} ({tr['internship_fraudulent_count']}) |",
        f"| Test | {te['total']:,} | {te['pct_of_dataset']}% | {te['legitimate_count']:,} | {te['fraudulent_count']:,} | {te['fraudulent_pct']}% | {te['job_count']:,} | {te['internship_count']:,} ({te['internship_fraudulent_count']}) |",
    ]
    if report["limitations"]:
        lines.extend(["", "## Limitations", ""])
        for lim in report["limitations"]:
            lines.append(f"- {lim}")
    return "\n".join(lines) + "\n"


def run_split(
    dataset_path: Path = DEFAULT_PROCESSED_PATH,
    train_out: Path = DEFAULT_TRAIN_PATH,
    test_out: Path = DEFAULT_TEST_PATH,
    json_out: Path = DEFAULT_SPLIT_JSON,
    md_out: Path = DEFAULT_SPLIT_MD,
    random_state: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Load cleaned CSV, verify X/y separation, perform leakage-free 80:20 split, and save files."""
    df = pd.read_csv(dataset_path, keep_default_na=False)
    _X, _y = separate_features_and_labels(df)
    train_df, test_df, report = split_dataset(df, test_ratio=0.20, random_state=random_state)

    train_out.parent.mkdir(parents=True, exist_ok=True)
    test_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.parent.mkdir(parents=True, exist_ok=True)

    train_df.to_csv(train_out, index=False)
    test_df.to_csv(test_out, index=False)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_out.write_text(format_split_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Create leakage-free 80:20 train/test split for Phase 6.")
    parser.add_argument("--data", type=Path, default=DEFAULT_PROCESSED_PATH, help="Path to cleaned CSV.")
    parser.add_argument("--train-out", type=Path, default=DEFAULT_TRAIN_PATH, help="Output train CSV.")
    parser.add_argument("--test-out", type=Path, default=DEFAULT_TEST_PATH, help="Output test CSV.")
    parser.add_argument("--seed", type=int, default=RANDOM_SEED, help="Random seed for reproducibility.")
    args = parser.parse_args()
    report = run_split(args.data, args.train_out, args.test_out, random_state=args.seed)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
