# Adaption AI AutoScientist Integration Guide

ScamShield AI includes an authenticated FastAPI integration for **Adaption Labs AutoScientist** (`/api/v1/autoscientist`), allowing you to trigger training runs on your Adaptive Data dataset, poll status, and download artifacts without exposing API keys or altering the baseline `scikit-learn` production model.

---

## 1. Required Environment Variables (`backend/.env`)

Add these variables to `backend/.env` (never commit `.env` or paste real keys into source files):

```ini
ADAPTION_API_KEY=<your-adaption-api-key>
ADAPTION_MODEL_NAME=
ADAPTION_API_BASE_URL=https://api.prod.adaptionlabs.ai/api/v1
ADAPTION_DATASET_ID=23b62c2a-7f3c-4976-8aa9-0a43d7f33a98
```

*(Note: `ADAPTION_BASE_URL` is also accepted as a fallback for `ADAPTION_API_BASE_URL`, and `/api/v1` is appended automatically if omitted.)*

---

## 2. Backend Endpoints (JWT-Protected)

All endpoints require `Authorization: Bearer <scamshield_jwt>`:

1. **Start AutoScientist Run:** `POST /ml/adaption/train`
   - Optional JSON body: `{"dataset_id": "...", "model": "...", "training_method": "instruction", "max_iterations": 5, "target_win_rate": 0.85}`
   - Uses `ADAPTION_DATASET_ID` from `.env` if `dataset_id` is omitted.
   - **ML Safety:** Never upload or send `ml/datasets/processed/test.csv` to AutoScientist.
2. **Check Training Status:** `GET /ml/adaption/status/{run_id}`
   - Returns `run_id`, `status` (e.g. `pending`, `running`, `completed`, `failed`), `best_win_rate`, and raw metadata.
3. **Download Artifact:** `GET /ml/adaption/model/{run_id}`
   - Downloads the trained artifact archive to `ml/saved_models/adaption/{run_id}.tar.gz` (git-ignored).

---

## 3. Evaluating Against the Linear SVM Baseline

AutoScientist produces **LLM/LoRA checkpoint archives (`.tar.gz`)**, which are **not** directly drop-in compatible with ScamShield's `scikit-learn` TF-IDF + LinearSVC `.joblib` inference pipeline ([ml/predict.py](file:///d:/downloads/ScamShield/ScamShield/ml/predict.py)).

To compare an AutoScientist model against the Phase 8 Linear SVM baseline (`0.9232` Macro F1 on `test.csv`), export its predictions on `test.csv` (`record_id`, `predicted_label`, optional `predicted_score`) to a CSV/JSONL file and run:

```powershell
.\.venv\Scripts\python.exe ml/evaluate_adaption.py --predictions path\to\adaption_predictions.csv
```

This writes `ml/reports/adaption_comparison_report.json` with Accuracy, Precision, Recall, F1, Macro F1, PR-AUC, ROC-AUC, Confusion Matrix, and Job/Internship slices without replacing `best_model.joblib`.
