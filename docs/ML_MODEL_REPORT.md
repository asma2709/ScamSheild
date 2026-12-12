# ScamShield AI – ML Model Report

## 1. Dataset & Leakage Controls
- **Source:** EMSCAD job & internship dataset (hackathons excluded).
- **Train Split:** `ml/datasets/processed/train_enriched.csv` (`12,422` rows: `11,891` legitimate, `531` fraudulent; `0` synthetic rows).
- **Holdout Test Split:** `ml/datasets/processed/test.csv` (`3,106` rows: `2,973` legitimate, `133` fraudulent).
- **Leakage Prevention:** `StratifiedGroupKFold` grouped by `description_fingerprint`; TF-IDF fitted strictly inside each training fold. `test.csv` SHA-256 (`C203F20D42E7086CC806B0405652F591B0EFCAE1801A50BFEC5F96CC83911358`) remains untouched.

## 2. Cross-Validation Model Comparison (Train Set Only)
| Model | Accuracy | Precision | Recall | F1 | Macro F1 | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| `logistic_regression` | 97.15% | 63.64% | 77.78% | 70.00% | 84.25% | 81.05% | 97.45% |
| `linear_svm` (Selected) | 98.41% | 89.57% | 71.19% | 79.33% | 89.25% | 84.99% | 97.65% |

## 3. Final Holdout Evaluation (`test.csv`, `n=3,106`)
- **Selected Model:** `ml/saved_models/best_model.joblib` (`phase7-linear_svm-v1`)
- **Accuracy:** `98.81%`
- **Fraud Precision:** `90.68%`
- **Fraud Recall:** `80.45%`
- **Fraud F1-score:** `85.26%`
- **Macro F1:** `92.32%`
- **PR-AUC:** `88.82%`
- **ROC-AUC:** `98.36%`
- **Confusion Matrix:** `TN=2962, FP=11, FN=26, TP=107`

## 4. Limitations & Hybrid Mitigation
- **Internship Scarcity:** Only `9` fraudulent Internship records exist in `train_enriched.csv` (`2` in `test.csv`), so ML-only scoring can under-score modern WhatsApp/UPI internship scams.
- **Hybrid Engine:** `backend/app/services/ml_service.py` pairs `best_model.joblib` (with per-prediction `top_ml_features` explainability) with `fraud_engine.py` deterministic rules and entity verification.
- **Adaption AutoScientist:** Run `0d4c31d5-8e20-43fd-937f-62be30ffcdc8` produced a LoRA checkpoint archive not hosted on Adaption's `/models` inference API (`404 model_not_found`), so production inference retains the verified Linear SVM baseline.
