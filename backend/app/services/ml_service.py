"""Startup-loaded ML inference service + Adaption provider status.

Loads `ml/saved_models/best_model.joblib` once during FastAPI lifespan startup
(never per request) and combines the Linear SVM prediction with explainable
fraud verification signals from `fraud_engine.py`.
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.config import get_settings
from app.services.fraud_engine import analyze_signals

logger = logging.getLogger("scamshield.ml")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ML_DIR = PROJECT_ROOT / "ml"
DEFAULT_MODEL_PATH = ML_DIR / "saved_models" / "best_model.joblib"
DEFAULT_META_PATH = ML_DIR / "saved_models" / "model_metadata.json"

if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from predict import _risk_level, _sigmoid  # noqa: E402
from prepare_training_data import extract_deterministic_features  # noqa: E402
from preprocessing import normalize_text  # noqa: E402


class MLModelManager:
    """Holds the singleton baseline pipeline loaded at application startup."""

    def __init__(self, model_path: Path = DEFAULT_MODEL_PATH, meta_path: Path = DEFAULT_META_PATH) -> None:
        self.model_path = model_path
        self.meta_path = meta_path
        self.pipeline: Any = None
        self.metadata: dict[str, Any] = {}
        self.load_error: str | None = None

    def load(self) -> None:
        if self.pipeline is not None:
            return
        if not self.model_path.exists():
            self.load_error = f"Baseline ML model not found at {self.model_path}"
            logger.error(self.load_error)
            return
        try:
            self.pipeline = joblib.load(self.model_path)
            if self.meta_path.exists():
                self.metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
            self.load_error = None
            logger.info(
                "Loaded baseline ML model (%s) from %s",
                self.metadata.get("model_version", "unknown"),
                self.model_path.name,
            )
        except Exception as exc:
            self.load_error = f"Failed to load ML model: {exc}"
            logger.exception("Failed to load baseline ML model")

    @property
    def is_loaded(self) -> bool:
        return self.pipeline is not None

    @property
    def model_version(self) -> str:
        return str(self.metadata.get("model_version") or "phase7-linear_svm-v1")

    def adaption_status(self) -> dict[str, Any]:
        """Report honest availability of the configured Adaption AutoScientist model."""
        s = get_settings()
        if not s.adaption_configured:
            return {
                "configured": False,
                "inference_available": False,
                "model_name": None,
                "detail": "Adaption API key is not configured.",
            }
        return {
            "configured": True,
            "inference_available": False,
            "model_name": s.adaption_model_name or None,
            "detail": (
                "Adaption AutoScientist produces a downloadable LoRA checkpoint archive "
                "(not hosted on Adaption's /models inference API), so production inference uses the verified Linear SVM baseline."
            ),
        }

    def _extract_top_features(self, frame: pd.DataFrame, top_k: int = 6) -> list[dict[str, Any]]:
        """Extract top contributing TF-IDF/metadata features from the Linear SVM pipeline."""
        try:
            features_step = self.pipeline.named_steps.get("features")
            clf = self.pipeline.named_steps.get("classifier")
            if features_step is None or clf is None or not hasattr(clf, "coef_"):
                return []
            x_mat = features_step.transform(frame)
            names = features_step.get_feature_names_out()
            coefs = clf.coef_[0]
            row = x_mat[0]
            if hasattr(row, "tocoo"):
                coo = row.tocoo()
                pairs = [(int(col), float(val * coefs[col])) for col, val in zip(coo.col, coo.data)]
            else:
                pairs = [(i, float(val * coefs[i])) for i, val in enumerate(row) if val != 0]
            pairs.sort(key=lambda item: abs(item[1]), reverse=True)
            out: list[dict[str, Any]] = []
            for idx, contrib in pairs[:top_k]:
                raw_name = str(names[idx])
                clean_name = raw_name.split("__", 1)[-1]
                out.append({
                    "feature": clean_name,
                    "contribution": round(contrib, 4),
                    "direction": "fraud" if contrib > 0 else "legitimate",
                })
            return out
        except Exception:
            return []

    def predict(
        self,
        *,
        title: str,
        description: str,
        opportunity_type: str = "job",
        company_name: str = "",
        recruiter_name: str = "",
        recruiter_email: str = "",
        application_url: str = "",
        extra_urls: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run startup-loaded ML model + deterministic verification engine."""
        if self.pipeline is None:
            self.load()
        if self.pipeline is None:
            raise RuntimeError(self.load_error or "ML model is not loaded.")

        normalized_type = "Internship" if opportunity_type.lower() == "internship" else "Job"
        combined_text = normalize_text(
            " ".join(part.strip() for part in [title, company_name, description] if part and part.strip())
        )
        meta = extract_deterministic_features({
            "opportunity_type": normalized_type,
            "description": description,
            "combined_text": combined_text,
        })
        frame = pd.DataFrame([{
            "combined_text": combined_text,
            "has_fee_phrase": meta["has_fee_phrase"],
            "has_urgency_phrase": meta["has_urgency_phrase"],
            "has_anonymized_contact": meta["has_anonymized_contact"],
            "word_count": meta["word_count"],
            "is_internship": meta["is_internship"],
        }])

        ml_pred = int(self.pipeline.predict(frame)[0])
        if hasattr(self.pipeline, "decision_function"):
            decision_score = float(self.pipeline.decision_function(frame)[0])
            fraud_prob = _sigmoid(decision_score)
        elif hasattr(self.pipeline, "predict_proba"):
            fraud_prob = float(self.pipeline.predict_proba(frame)[0][1])
            decision_score = fraud_prob
        else:
            fraud_prob = float(ml_pred)
            decision_score = float(ml_pred)

        ml_risk_score = round(fraud_prob * 100)
        top_ml_features = self._extract_top_features(frame)
        signals = analyze_signals(
            title=title,
            description=description,
            company_name=company_name,
            recruiter_name=recruiter_name,
            recruiter_email=recruiter_email,
            application_url=application_url,
            extra_urls=extra_urls,
        )
        rule_score = signals["rule_score"]

        has_critical_rule = any(ind.get("severity") == "critical" for ind in signals["indicators"])

        if rule_score >= 60 or ml_risk_score >= 60:
            combined_score = min(100, round(max(ml_risk_score, rule_score) + 0.15 * min(ml_risk_score, rule_score)))
        elif ml_pred == 0 and rule_score == 0:
            combined_score = min(28, ml_risk_score)
        else:
            combined_score = min(100, max(ml_risk_score, rule_score))

        if has_critical_rule:
            combined_score = max(combined_score, 65)

        if combined_score >= 80:
            risk_level = "critical"
        elif combined_score >= 60:
            risk_level = "high"
        elif combined_score >= 30:
            risk_level = "medium"
        else:
            risk_level = "low"

        prediction = "Potentially Fraudulent" if (combined_score >= 50 or ml_pred == 1 or has_critical_rule) else "Legitimate"
        confidence = round(
            max(fraud_prob, 1.0 - fraud_prob) if (ml_pred == 1 or combined_score < 50) else min(0.95, combined_score / 100.0),
            4,
        )

        indicator_count = len(signals["indicators"])
        if prediction == "Potentially Fraudulent":
            explanation = (
                f"Classified as Potentially Fraudulent (risk score {combined_score}/100, {risk_level} risk). "
                f"The Linear SVM classifier scored fraud probability at {fraud_prob:.0%}, and verification checks "
                f"detected {indicator_count} warning indicator(s). Do not pay any fee or share sensitive personal/banking details."
            )
        elif risk_level == "medium":
            explanation = (
                f"Classified as Legitimate with Medium caution (risk score {combined_score}/100). "
                f"The ML classifier did not flag strong fraud patterns ({fraud_prob:.0%}), but {indicator_count} verification "
                f"notice(s) were found. Verify the recruiter's official domain before sharing personal details."
            )
        else:
            explanation = (
                f"Classified as Legitimate with Low risk (risk score {combined_score}/100). "
                f"No upfront fee requests or high-risk scam indicators were detected, though students should still verify "
                f"company details independently before applying."
            )

        next_steps = (
            [
                "Do not pay any registration, training, or security deposit fee.",
                "Never share Aadhaar, PAN, bank account details, or OTPs over chat.",
                "Verify the role directly on the company's official careers page.",
                "Report suspicious campus forwards to your placement cell.",
            ]
            if prediction == "Potentially Fraudulent"
            else [
                "Cross-check the company domain and recruiter LinkedIn profile.",
                "Confirm the interview process happens on official company channels.",
                "Save this report for future reference before submitting documents.",
            ]
        )

        return {
            "prediction": prediction,
            "risk_score": int(combined_score),
            "risk_level": risk_level,
            "confidence": float(confidence),
            "ml_prediction": "fraudulent" if ml_pred == 1 else "legitimate",
            "ml_fraud_probability": round(fraud_prob, 4),
            "ml_decision_score": round(decision_score, 4),
            "ml_risk_score": int(ml_risk_score),
            "rule_risk_score": int(rule_score),
            "model_version": self.model_version,
            "model_provider": "linear_svm",
            "adaption_status": self.adaption_status(),
            "suspicious_indicators": signals["indicators"],
            "highlighted_segments": signals["highlighted_segments"],
            "verification_checks": signals["verification_checks"],
            "verification_summary": signals["verification_summary"],
            "positive_indicators": signals["positive_indicators"],
            "top_ml_features": top_ml_features,
            "evidence": signals["evidence"],
            "explanation": explanation,
            "next_steps": next_steps,
            "ml_signals": {
                "ml_risk_level_raw": _risk_level(ml_risk_score),
                **meta,
            },
        }


ml_manager = MLModelManager()
