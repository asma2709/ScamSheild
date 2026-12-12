"""Deterministic train-only dataset enrichment for ScamShield AI (Phase 6 – Option A).

Reads EXCLUSIVELY from `ml/datasets/processed/train.csv` (never `test.csv`),
extracts deterministic, explainable metadata features without fabricating,
rewriting, or duplicating any opportunity text or labels, and writes
`ml/datasets/processed/train_enriched.csv` plus audit reports.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

ML_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = ML_DIR / "datasets" / "processed"
REPORTS_DIR = ML_DIR / "reports"

DEFAULT_TRAIN_INPUT = PROCESSED_DIR / "train.csv"
DEFAULT_ENRICHED_OUTPUT = PROCESSED_DIR / "train_enriched.csv"
DEFAULT_REPORT_JSON = REPORTS_DIR / "training_data_enrichment_report.json"
DEFAULT_REPORT_MD = REPORTS_DIR / "training_data_enrichment_report.md"

FEE_PHRASE_RE = re.compile(
    r"\b(?:"
    r"registration\s+fee|processing\s+fee|security\s+deposit|training\s+fee|"
    r"upfront\s+fee|refundable\s+fee|application\s+fee|pay\s+first|"
    r"urgent\s+payment|payment\s+required|bank\s+details|wire\s+transfer|"
    r"western\s+union|moneygram"
    r")\b",
    re.IGNORECASE,
)

URGENCY_PHRASE_RE = re.compile(
    r"\b(?:"
    r"urgent(?:ly)?|immediately|apply\s+today|act\s+fast|limited\s+(?:slots|seats)|"
    r"valid\s+for\s+\d+\s*(?:hours?|hrs?|days?)|within\s+24\s*hours?|no\s+interview"
    r")\b",
    re.IGNORECASE,
)

ANONYMIZED_CONTACT_RE = re.compile(
    r"(?:#(?:URL|EMAIL|PHONE)_[a-f0-9]+#|\b(?:urltoken|emailtoken|phonetoken)\b)",
    re.IGNORECASE,
)


def compute_text_length_bucket(word_count: int) -> str:
    """Categorize combined_text length into deterministic buckets."""
    if word_count < 50:
        return "short"
    if word_count < 200:
        return "medium"
    return "long"


def extract_deterministic_features(row: dict[str, Any] | pd.Series) -> dict[str, Any]:
    """Compute deterministic, explainable metadata features for one record."""
    combined = str(row.get("combined_text") or "")
    raw_desc = str(row.get("description") or "")
    opp_type = str(row.get("opportunity_type") or "").strip()

    search_text = f"{raw_desc} {combined}"
    words = combined.split()
    word_count = len(words)

    return {
        "has_fee_phrase": int(bool(FEE_PHRASE_RE.search(search_text))),
        "has_urgency_phrase": int(bool(URGENCY_PHRASE_RE.search(search_text))),
        "has_anonymized_contact": int(bool(ANONYMIZED_CONTACT_RE.search(search_text))),
        "word_count": word_count,
        "text_length_bucket": compute_text_length_bucket(word_count),
        "is_internship": int(opp_type == "Internship"),
    }


def enrich_training_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Enrich a training DataFrame in-place-safe copy while preserving all rows, labels, and provenance."""
    if df.empty:
        raise ValueError("Training DataFrame is empty.")

    enriched = df.copy()
    records = enriched.to_dict(orient="records")
    features = pd.DataFrame([extract_deterministic_features(r) for r in records], index=enriched.index)

    for col in features.columns:
        enriched[col] = features[col]

    return enriched


def build_enrichment_report(before_df: pd.DataFrame, after_df: pd.DataFrame) -> dict[str, Any]:
    """Summarize before/after counts, class balance, and deterministic feature distributions."""
    def _counts(frame: pd.DataFrame) -> dict[str, Any]:
        return {
            "total_rows": int(len(frame)),
            "legitimate_count": int((frame["label"].astype(int) == 0).sum()),
            "fraudulent_count": int((frame["label"].astype(int) == 1).sum()),
            "job_count": int((frame["opportunity_type"] == "Job").sum()),
            "internship_count": int((frame["opportunity_type"] == "Internship").sum()),
            "internship_fraudulent_count": int(
                ((frame["opportunity_type"] == "Internship") & (frame["label"].astype(int) == 1)).sum()
            ),
        }

    before_stats = _counts(before_df)
    after_stats = _counts(after_df)

    return {
        "source_file": str(DEFAULT_TRAIN_INPUT.name),
        "output_file": str(DEFAULT_ENRICHED_OUTPUT.name),
        "synthetic_records_added": 0,
        "test_data_used": False,
        "before": before_stats,
        "after": after_stats,
        "row_count_preserved": before_stats["total_rows"] == after_stats["total_rows"],
        "labels_preserved": bool(before_df["label"].astype(int).equals(after_df["label"].astype(int))),
        "provenance_preserved": bool(
            before_df["record_id"].equals(after_df["record_id"])
            and before_df["source_dataset"].equals(after_df["source_dataset"])
            and before_df["label_source"].equals(after_df["label_source"])
        ),
        "added_features": [
            "has_fee_phrase",
            "has_urgency_phrase",
            "has_anonymized_contact",
            "word_count",
            "text_length_bucket",
            "is_internship",
        ],
        "feature_summary": {
            "has_fee_phrase_count": int(after_df["has_fee_phrase"].sum()),
            "has_urgency_phrase_count": int(after_df["has_urgency_phrase"].sum()),
            "has_anonymized_contact_count": int(after_df["has_anonymized_contact"].sum()),
            "is_internship_count": int(after_df["is_internship"].sum()),
            "text_length_bucket_counts": {
                str(k): int(v) for k, v in after_df["text_length_bucket"].value_counts().items()
            },
        },
    }


def format_enrichment_markdown(report: dict[str, Any]) -> str:
    """Format enrichment report as readable Markdown."""
    b = report["before"]
    a = report["after"]
    fs = report["feature_summary"]
    lines = [
        "# ScamShield AI – Phase 6 Train-Only Enrichment Report",
        "",
        f"- **Source:** `{report['source_file']}` (test.csv untouched: `{not report['test_data_used']}`)",
        f"- **Output:** `{report['output_file']}`",
        f"- **Synthetic Records Added:** `{report['synthetic_records_added']}`",
        f"- **Rows / Labels / Provenance Preserved:** `{report['row_count_preserved']}` / `{report['labels_preserved']}` / `{report['provenance_preserved']}`",
        "",
        "## Before vs. After Counts",
        "",
        "| Metric | Before (`train.csv`) | After (`train_enriched.csv`) |",
        "|---|---:|---:|",
        f"| Total rows | {b['total_rows']:,} | {a['total_rows']:,} |",
        f"| Legitimate (`0`) | {b['legitimate_count']:,} | {a['legitimate_count']:,} |",
        f"| Fraudulent (`1`) | {b['fraudulent_count']:,} | {a['fraudulent_count']:,} |",
        f"| Job | {b['job_count']:,} | {a['job_count']:,} |",
        f"| Internship (Total / Fraud) | {b['internship_count']:,} / {b['internship_fraudulent_count']} | {a['internship_count']:,} / {a['internship_fraudulent_count']} |",
        "",
        "## Deterministic Features Added",
        "",
        f"- `has_fee_phrase`: `{fs['has_fee_phrase_count']:,}` rows",
        f"- `has_urgency_phrase`: `{fs['has_urgency_phrase_count']:,}` rows",
        f"- `has_anonymized_contact`: `{fs['has_anonymized_contact_count']:,}` rows",
        f"- `is_internship`: `{fs['is_internship_count']:,}` rows",
        f"- `text_length_bucket`: `{fs['text_length_bucket_counts']}`",
    ]
    return "\n".join(lines) + "\n"


def run_enrichment(
    train_path: Path = DEFAULT_TRAIN_INPUT,
    output_path: Path = DEFAULT_ENRICHED_OUTPUT,
    json_out: Path = DEFAULT_REPORT_JSON,
    md_out: Path = DEFAULT_REPORT_MD,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load train.csv, enrich deterministically, write CSV and reports."""
    if train_path.name == "test.csv":
        raise ValueError("Refusing to enrich test.csv; test data must remain read-only.")

    before_df = pd.read_csv(train_path, keep_default_na=False)
    after_df = enrich_training_dataframe(before_df)
    report = build_enrichment_report(before_df, after_df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    after_df.to_csv(output_path, index=False)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_out.write_text(format_enrichment_markdown(report), encoding="utf-8")
    return after_df, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic train-only enrichment for ScamShield AI.")
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN_INPUT, help="Path to train.csv")
    parser.add_argument("--out", type=Path, default=DEFAULT_ENRICHED_OUTPUT, help="Output enriched CSV path")
    parser.add_argument("--json", type=Path, default=DEFAULT_REPORT_JSON, help="Output JSON report path")
    parser.add_argument("--md", type=Path, default=DEFAULT_REPORT_MD, help="Output Markdown report path")
    args = parser.parse_args()
    _, report = run_enrichment(args.train, args.out, args.json, args.md)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
