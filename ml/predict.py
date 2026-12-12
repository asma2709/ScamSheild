"""ScamShield AI – Phase 8 Inference Module & Validation Runner.

Loads the frozen `ml/saved_models/best_model.joblib` pipeline and runs
deterministic preprocessing + metadata extraction for single-opportunity
inference without touching `test.csv`.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from prepare_training_data import extract_deterministic_features
from preprocessing import normalize_text
from train import META_COLUMNS, TEXT_COLUMN

ML_DIR = Path(__file__).resolve().parent
DEFAULT_MODEL_PATH = ML_DIR / "saved_models" / "best_model.joblib"
DEFAULT_META_PATH = ML_DIR / "saved_models" / "model_metadata.json"
DEFAULT_INFERENCE_JSON = ML_DIR / "reports" / "inference_validation_report.json"
DEFAULT_INFERENCE_MD = ML_DIR / "reports" / "inference_validation_report.md"


@lru_cache(maxsize=2)
def load_saved_model(model_path: str = str(DEFAULT_MODEL_PATH)) -> Any:
    """Load and cache the frozen sklearn pipeline."""
    return joblib.load(model_path)


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _risk_level(score: float) -> str:
    if score >= 70:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"


def predict_opportunity(
    title: str,
    description: str,
    opportunity_type: str = "Job",
    requirements: str = "",
    company_profile: str = "",
    benefits: str = "",
    model_path: Path = DEFAULT_MODEL_PATH,
) -> dict[str, Any]:
    """Run inference on a single Job or Internship opportunity."""
    opp_norm = "Internship" if str(opportunity_type).strip().lower() == "internship" else "Job"
    combined = " ".join(
        part
        for part in (
            normalize_text(title),
            normalize_text(company_profile),
            normalize_text(description),
            normalize_text(requirements),
            normalize_text(benefits),
        )
        if part
    )

    feats = extract_deterministic_features({
        "opportunity_type": opp_norm,
        "description": description,
        "combined_text": combined,
    })

    row_df = pd.DataFrame([{TEXT_COLUMN: combined, **{k: feats[k] for k in META_COLUMNS}}])
    model = load_saved_model(str(model_path))
    pred = int(model.predict(row_df)[0])

    clf = model.named_steps["classifier"]
    if hasattr(clf, "predict_proba"):
        prob = float(model.predict_proba(row_df)[0, 1])
        margin = prob
    else:
        margin = float(model.decision_function(row_df)[0])
        prob = _sigmoid(margin)

    risk_score = round(prob * 100.0, 2)
    return {
        "opportunity_type": opp_norm,
        "prediction": pred,
        "prediction_label": "Fraudulent" if pred == 1 else "Legitimate",
        "decision_score": round(margin, 4),
        "fraud_probability": round(prob, 4),
        "risk_score": risk_score,
        "risk_level": _risk_level(risk_score),
        "signals": feats,
    }


def run_inference_validation(
    model_path: Path = DEFAULT_MODEL_PATH,
    json_out: Path = DEFAULT_INFERENCE_JSON,
    md_out: Path = DEFAULT_INFERENCE_MD,
) -> dict[str, Any]:
    """Run inference on representative Job and Internship samples and save validation reports."""
    samples = [
        {
            "case_id": "sample_legit_job",
            "title": "Software Engineer - Backend",
            "opportunity_type": "Job",
            "company_profile": "Established enterprise cloud software company with 500+ employees.",
            "description": "We are hiring a full-time Backend Software Engineer to build REST APIs using Python, FastAPI, and PostgreSQL. Standard technical interview and HR round apply. No fees are ever charged.",
            "requirements": "Bachelor's degree in Computer Science, 2+ years Python experience.",
        },
        {
            "case_id": "sample_scam_internship",
            "title": "Data Analyst Intern - Immediate Joining",
            "opportunity_type": "Internship",
            "company_profile": "",
            "description": "Congratulations! You are selected with no interview required. Pay a refundable registration fee of Rs 1,999 immediately via bank transfer to confirm your internship seat. Urgent payment within 24 hours.",
            "requirements": "No experience required.",
        },
        {
            "case_id": "sample_scam_job",
            "title": "Work From Home Data Entry Executive",
            "opportunity_type": "Job",
            "company_profile": "",
            "description": "Earn Rs 45,000 per month working 2 hours daily from home. Guaranteed selection, no interview. Pay processing fee of Rs 999 upfront to receive your login kit. Act fast, limited slots.",
            "requirements": "Basic typing only.",
        },
    ]

    results = []
    for s in samples:
        out = predict_opportunity(
            title=s["title"],
            description=s["description"],
            opportunity_type=s["opportunity_type"],
            requirements=s["requirements"],
            company_profile=s["company_profile"],
            model_path=model_path,
        )
        results.append({"case_id": s["case_id"], "title": s["title"], **out})

    report = {
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "model_path": model_path.name,
        "sample_count": len(results),
        "results": results,
    }

    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# ScamShield AI – Phase 8 Inference Validation Report",
        "",
        f"- **Model:** `{model_path.name}`",
        f"- **Representative Samples Tested:** `{len(results)}`",
        "",
        "| Case | Type | Prediction | Risk Score | Risk Level | Fee Signal | Urgency Signal |",
        "|---|---|---|---:|---|---|---|",
    ]
    for r in results:
        md_lines.append(
            f"| `{r['case_id']}` | {r['opportunity_type']} | **{r['prediction_label']}** | "
            f"{r['risk_score']:.2f} | {r['risk_level']} | {r['signals']['has_fee_phrase']} | {r['signals']['has_urgency_phrase']} |"
        )
    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate inference with frozen best_model.joblib.")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--json", type=Path, default=DEFAULT_INFERENCE_JSON)
    parser.add_argument("--md", type=Path, default=DEFAULT_INFERENCE_MD)
    args = parser.parse_args()
    report = run_inference_validation(args.model, args.json, args.md)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
