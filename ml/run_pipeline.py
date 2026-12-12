"""End-to-end Phase 5 dataset preparation runner for ScamShield AI.

Runs:
1. Cleaning & preprocessing (`ml/preprocessing.py`)
2. Dataset validation (`ml/validate_dataset.py`)
3. Dataset statistics & Matplotlib charts (`ml/dataset_statistics.py`)
4. Reproducible, leakage-free 80:20 train/test split (`ml/split_dataset.py`)
"""
from __future__ import annotations

import json
import sys

from dataset_statistics import run_statistics
from preprocessing import run_preprocessing
from split_dataset import run_split
from validate_dataset import run_validation


def main() -> None:
    print("1/4 Running cleaning and preprocessing...")
    _, cleaning_audit = run_preprocessing()
    print(json.dumps(cleaning_audit, indent=2))

    print("2/4 Validating cleaned dataset...")
    val_report = run_validation()
    print(json.dumps({"passed": val_report["passed"], "errors": val_report["error_count"], "warnings": val_report["warning_count"]}, indent=2))
    if not val_report["passed"]:
        print("Validation failed; aborting split.", file=sys.stderr)
        sys.exit(1)

    print("3/4 Computing dataset statistics and generating charts...")
    stats = run_statistics()
    print(json.dumps({
        "total_records": stats["total_records"],
        "legitimate_count": stats["legitimate_count"],
        "fraudulent_count": stats["fraudulent_count"],
        "generated_charts": stats["generated_charts"],
    }, indent=2))

    print("4/4 Preparing leakage-free 80:20 train/test split...")
    split_report = run_split()
    print(json.dumps(split_report, indent=2))


if __name__ == "__main__":
    main()
