# ScamShield AI – Project Audit

**Audit Date:** 2026-12-12  
**Repository:** `d:\downloads\ScamShield\ScamShield`

---

## 1. Existing Architecture & Inventory

| Layer | Technology | Status |
|---|---|---|
| Frontend | React 18, Vite 5, Tailwind CSS 4, React Router 6, Axios, Recharts | Implemented & wired to live APIs |
| Backend | Python 3.13, FastAPI, Pydantic 2, PyJWT, bcrypt, httpx | Implemented with JWT, rate limiting, SSRF protection, and ML startup loading |
| Database | MongoDB Atlas, PyMongo | 5 collections (`users`, `opportunities`, `analysis_results`, `saved_reports`, `uploaded_documents`) with 9 idempotent indexes |
| ML Pipeline | scikit-learn 1.6.1, TF-IDF, Logistic Regression, Linear SVM | Trained on `train_enriched.csv` (`12,422` rows); `best_model.joblib` evaluated once on `test.csv` (`3,106` rows) |
| Adaption | Adaption Labs AutoScientist (`/api/v1/autoscientist`) | Training/status/download endpoints implemented; inference API not hosted for LoRA checkpoint |
| OCR | PyMuPDF (`2.2`), Pillow (`13.0.0`), pytesseract (`0.3.13`) | Digital PDF text extraction active; image OCR requires system `tesseract` binary (not installed on host) |
| Voice | Browser Web Speech API + SpeechSynthesis API | English (`en-IN`) & Tamil (`ta-IN`) input and read-aloud with unsupported-browser fallback |

---

## 2. Audit Findings

### Completed Features
1. JWT authentication (`/auth/register`, `/auth/login`, `/auth/me`, `/auth/logout`) with `bcrypt` password hashing and timing-equalized unknown-email checks.
2. MongoDB Atlas integration with user-scoped `UserOwnedRepository` preventing cross-user data access.
3. Baseline ML model (`ml/saved_models/best_model.joblib`, TF-IDF + Linear SVM) loaded once at FastAPI startup (`lifespan`).
4. Hybrid fraud detection combining ML predictions with deterministic checks (fees, UPI, urgency, WhatsApp/Telegram, free webmail, unrealistic pay, sensitive IDs, suspicious URLs).
5. SSRF-protected URL fetching (`/analyze/url`) and validated PDF/image upload (`/analyze/upload`).
6. Dashboard, History, Saved Reports, Results, and Profile pages connected to MongoDB-backed FastAPI endpoints.

### Gaps & Improvements Identified During Audit
1. **Missing `DELETE /history/{id}` endpoint** and delete UI control on `History.jsx`.
2. **ML Explainability:** `ml_service.py` returned `ml_fraud_probability` and `ml_risk_score`, but did not surface top contributing TF-IDF/metadata features from `LinearSVC.coef_`.
3. **Company & Recruiter Verification:** Needed explicit `verified` / `unverified` / `suspicious` / `unavailable` distinction with optional recruiter name/email inputs and domain-consistency checking.
4. **Scope Alignment:** Frontend `CATEGORIES` included `hackathon`, whereas ScamShield AI's ML scope is Jobs & Internships.
5. **Settings Route & Documentation:** `/settings` route/nav link and the complete `docs/` + `deployment/` suite needed to be finalized.

### ML Performance & Limitations
- **Holdout (`test.csv`, `3,106` rows):** Accuracy `98.81%`, Fraud Precision `90.68%`, Fraud Recall `80.45%`, Fraud F1 `85.26%`, Macro F1 `92.32%`, PR-AUC `88.82%`, ROC-AUC `98.36%`.
- **Internship Fraud Scarcity:** `train_enriched.csv` contains only `9` fraudulent Internship records (`test.csv` has `2`), causing high variance in ML-only internship scoring. The hybrid rule engine compensates for modern UPI/WhatsApp/fee-based internship scams without fabricating training data.
- **Adaption AutoScientist:** Run `0d4c31d5-8e20-43fd-937f-62be30ffcdc8` (`mistralai/Mixtral-8x7B-Instruct-v0.1`) succeeded, but `/api/v1/models` and `/api/v1/chat/completions` return `404 model_not_found` for `ADAPTION_MODEL_NAME`. It is a downloadable LoRA checkpoint archive, not a hosted inference API.
