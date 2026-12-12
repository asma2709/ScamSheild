# Claude Handoff – ScamShield AI, Phase 5

**Latest ZIP:** `ScamShield-AI-Phase-05.zip` (complete Phase 4 project + Phase 5 dataset collection and preprocessing pipeline)

## Project objective
ScamShield AI – Student Opportunity Safety Platform. Helps students evaluate **Job** and **Internship** opportunities (Hackathons are excluded from the dataset and ML classification scope) and receive evidence-based safety analysis, risk scores, verification checks, OCR for screenshots/PDFs, and a Tamil/English voice assistant.

## Technology stack
- **Frontend:** React 18 + Vite 5 + Tailwind CSS 4 + React Router 6 + Axios + Recharts
- **Backend:** Python + FastAPI + Pydantic v2 + PyMongo 4.10 + PyJWT + bcrypt (no Node.js backend)
- **Database:** MongoDB Atlas
- **Machine Learning (Phase 5):** pandas + numpy + scikit-learn + matplotlib + joblib (`ml/`)
- **Future Phases:** Tesseract OCR, Pillow, PyMuPDF, Web Speech API / SpeechSynthesis API, Vercel / Render

## Project folder structure
```
ScamShield-AI/
├── frontend/                       React + Vite client (Phase 1–3 preserved)
├── backend/                        FastAPI server + auth + MongoDB layer (Phase 1, 3, 4 preserved)
├── ml/
│   ├── datasets/
│   │   ├── raw/emscad_fake_job_postings.csv
│   │   ├── processed/{opportunities_cleaned.csv, train.csv, test.csv}
│   │   ├── external/README.md
│   │   ├── DATASET_SCHEMA.md
│   │   └── dataset_sources.md
│   ├── reports/
│   │   ├── cleaning_report.json
│   │   ├── validation_report.{json, md}
│   │   ├── dataset_statistics.{json, md}
│   │   ├── split_report.{json, md}
│   │   └── {class_distribution, opportunity_type_distribution, missing_values_summary, description_length_distribution}.png
│   ├── tests/test_pipeline.py
│   ├── notebooks/ saved_models/
│   ├── preprocessing.py
│   ├── validate_dataset.py
│   ├── dataset_statistics.py
│   ├── split_dataset.py
│   ├── run_pipeline.py
│   ├── train.py evaluate.py predict.py   (Phase 6+ placeholders, untouched)
│   └── requirements.txt
├── docs/{architecture.md, development-progress.md}
├── README.md
├── CLAUDE-HANDOFF-PHASE-04.md
├── CLAUDE-HANDOFF-PHASE-05.md
├── .env.example
└── .gitignore
```

## Completed phases
1. **Phase 1:** Project Foundation
2. **Phase 2:** Complete Frontend UI (9 pages + 404, demo data preserved)
3. **Phase 3:** Student Registration and Authentication (JWT, bcrypt, protected routes)
4. **Phase 4:** MongoDB Database Integration (5 collections, 9 indexes, `UserOwnedRepository`, CRUD/read APIs)
5. **Phase 5:** Dataset Collection and Preprocessing (this phase — complete)

## Phase 5 work completed
- Scoped dataset and ML pipeline strictly to `Job` and `Internship` opportunities (`0` = Legitimate, `1` = Fraudulent); excluded `Hackathon`.
- Collected and verified raw EMSCAD dataset (`ml/datasets/raw/emscad_fake_job_postings.csv`).
- Audited and excluded EMSCAD mirrors/subsets and synthetic scam-only templates (`ml/datasets/external/README.md`, `ml/datasets/dataset_sources.md`).
- Defined Unified Dataset Schema (`ml/datasets/DATASET_SCHEMA.md`).
- Extended `ml/preprocessing.py` (preserving Phase 1 `clean_text()`) with HTML stripping, whitespace normalization, URL/email extraction, URL validation, fraud-phrase-preserving tokenization, category/label normalization, and full EMSCAD transformation.
- Implemented `ml/validate_dataset.py`, `ml/dataset_statistics.py` (with 4 Matplotlib charts), `ml/split_dataset.py` (leakage-free group-stratified 80:20 split), `ml/run_pipeline.py`, and `ml/tests/test_pipeline.py`.
- No ML model (Logistic Regression, Linear SVM, or prediction API) was trained in Phase 5.

## Dataset sources and licensing
- **Primary dataset:** Employment Scam Aegean Dataset (EMSCAD) — *Real / Fake Job Posting Prediction*
  - Original authors: University of the Aegean, Laboratory of Information & Communication Systems Security (Vidros et al., *Future Internet* 2017, 9(1), 6)
  - Verified download source: Kaggle (`https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction`)
  - License: **CC0: Public Domain**
  - Collection date: `2026-12-11` (postings originally collected 2012–2014)
  - SHA-256: `59253295129D8B6A27607F9904F7D4DDF4DBB0EE35E079C7EB51B58B5E62BF60`
- **Audited and excluded from merging:** `birundhaveeramani/internship-fraud-dataset` (Kaggle EMSCAD re-upload), `akshujey/Internship-Job-Scam-Dataset` & `agnialf/Internship-Job-Scam-Dataset` (EMSCAD subset + rule-augmented synthetic variants), `gplsi/fake_job_postings_balanced_en` (EMSCAD subset), `redasers/difraud` (`job_scams`) & Zenodo `8371762` (EMSCAD-derived), and `sohaibdevv/Tech-Job-Scams-and-Predatory-Recruitment` (scam-only templated synthetic text, 217 unique strings).

## Actual record counts
- **Raw downloaded (`emscad_fake_job_postings.csv`):** `17,880` rows (`17,014` legitimate, `866` fraudulent; `539` internship-matching rows)
- **Removed during cleaning:**
  - Excluded Hackathon rows: `0`
  - Invalid labels: `0`
  - Empty descriptions: `2`
  - Conflicting-label duplicates: `0`
  - Duplicate `(cleaned_title, cleaned_description)` rows: `2,350`
- **Cleaned unified dataset (`opportunities_cleaned.csv`):** **`15,528`** rows (`14,864` legitimate, `664` fraudulent; `15,001` Job, `527` Internship)

## Dataset schema
Core fields in `ml/datasets/DATASET_SCHEMA.md`:
`record_id`, `opportunity_type` (`Job` | `Internship`), `title`, `company_name`, `description`, `requirements`, `location`, `salary_or_stipend`, `application_url`, `recruiter_email`, `contact_information`, `is_remote`, `source_dataset`, `source_url`, `label` (`0` | `1`), `label_source`, `label_confidence`, plus preserved metadata and `cleaned_title`, `cleaned_description`, `cleaned_requirements`, `combined_text`, `description_fingerprint`.

## Cleaning and preprocessing steps
- Unescaped HTML entities (`7,643` rows cleaned) and stripped HTML tags; normalized unicode (`NFKC`) and whitespace.
- Preserved raw CSV unchanged; kept unavailable fields (`company_name`, missing `salary_or_stipend`, etc.) empty without inventing values.
- Extracted valid `http`/`https` URLs and emails while ignoring EMSCAD anonymized tokens (`#URL_<hash>#`, `#EMAIL_<hash>#`, `#PHONE_<hash>#`); cleared `1` invalid URL.
- Preserved critical fraud phrases (`registration fee`, `processing fee`, `security deposit`, `guaranteed selection`, `pay first`, `urgent payment`, `no experience required`, `refundable fee`, `training fee`, `upfront fee`) across normalization and optional stopword removal.

## Validation results (`ml/reports/validation_report.json`)
- **Status:** `PASSED` (**0 errors**, **7 warnings**)
- **Warnings:** Severe class imbalance (`4.28%` minority class), `998` shared descriptions across distinct titles, high empty rate in optional columns (`company_name` 100%, `recruiter_email` 99.99%, `application_url` 99.95%, `salary_or_stipend` 82.93% — expected due to EMSCAD anonymization/schema), and scarce fraudulent Internship samples (`11` total).

## Dataset statistics (`ml/reports/dataset_statistics.json`)
- **Total:** `15,528` · **Legitimate (`0`):** `14,864` (`95.72%`) · **Fraudulent (`1`):** `664` (`4.28%`) · **Imbalance ratio:** `22.39 : 1`
- **Job:** `15,001` (`14,348` legit, `653` fraud) · **Internship:** `527` (`516` legit, `11` fraud)
- **Unique `description_fingerprint`:** `14,530` (`998` shared descriptions across distinct titles)
- **Charts generated in `ml/reports/`:** `class_distribution.png`, `opportunity_type_distribution.png`, `missing_values_summary.png`, `description_length_distribution.png`.

## Training/testing split details (`ml/reports/split_report.json`)
- **Method:** `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` grouped by `description_fingerprint`, stratified by `opportunity_type + label`
- **Train (`ml/datasets/processed/train.csv`):** `12,422` (`80.0%`) — `11,891` legit, `531` fraud (`4.27%`), `12,000` Jobs, `422` Internships (`9` fraud)
- **Test (`ml/datasets/processed/test.csv`):** `3,106` (`20.0%`) — `2,973` legit, `133` fraud (`4.28%`), `3,001` Jobs, `105` Internships (`2` fraud)
- **Leakage checks:** `0` overlapping `record_id`, `0` overlapping `description_fingerprint` (`leakage_free: true`).

## Files created and modified
- **Created:** `ml/datasets/raw/emscad_fake_job_postings.csv`, `ml/datasets/processed/opportunities_cleaned.csv`, `ml/datasets/processed/train.csv`, `ml/datasets/processed/test.csv`, `ml/datasets/external/README.md`, `ml/datasets/DATASET_SCHEMA.md`, `ml/datasets/dataset_sources.md`, `ml/validate_dataset.py`, `ml/dataset_statistics.py`, `ml/split_dataset.py`, `ml/run_pipeline.py`, `ml/tests/test_pipeline.py`, `ml/reports/cleaning_report.json`, `ml/reports/validation_report.{json,md}`, `ml/reports/dataset_statistics.{json,md}`, `ml/reports/split_report.{json,md}`, 4 PNG charts in `ml/reports/`, `CLAUDE-HANDOFF-PHASE-05.md`.
- **Modified:** `ml/preprocessing.py`, `ml/requirements.txt`, `README.md`, `docs/architecture.md`, `docs/development-progress.md`.
- **Preserved unchanged:** All `frontend/` files, all `backend/` files, `ml/train.py`, `ml/evaluate.py`, `ml/predict.py`.

## Tests performed and results
- `pytest ml/tests/test_pipeline.py -v`: **19/19 passed**
- `python ml/run_pipeline.py`: **Passed** end-to-end on real EMSCAD (`17,880` → `15,528` → `12,422` train / `3,106` test)
- `python -m py_compile` on all `.py` files in `backend/` and `ml/`: **Passed**
- `frontend`: `npm run build` **Passed** (`dist/` built cleanly); `vitest run` with `--localstorage-file` on Node 26.13.0 passed **33/34** (1 cold-start lazy-load timeout on `auth.test.jsx:37`).
- `backend`: `pytest` (`test_auth.py`, `test_database.py`) not executed in this Python 3.15.2 environment (pinned deps target Python 3.10–3.12).

## Remaining issues
1. Internship-specific fraudulent samples remain scarce (`11` total in EMSCAD); future consent-verified student internship reports should supplement `ml/datasets/external/`.
2. Severe class imbalance (`22.39 : 1`) requires imbalance-aware training/metrics in Phase 6.
3. Phase 4 backend pytest suite & live MongoDB Atlas check still await a Python 3.10–3.12 env + Atlas credentials.
4. Backend `app/schemas/opportunity.py` and frontend `constants.js`/`sampleData.js` still retain Phase 2/4 `"Hackathon"` UI/schema entries (kept intact to preserve Phase 1–4; align during frontend/backend integration if desired).

## Required environment variables
- **ML Phase 5 pipeline:** None required.
- **Backend:** `MONGODB_URI`, `DATABASE_NAME`, `MONGODB_TIMEOUT_MS`, `JWT_SECRET` (≥32 chars), `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `FRONTEND_URL`, `ENVIRONMENT`; tests: `MONGODB_TEST_URI`.
- **Frontend:** `VITE_API_BASE_URL`.

## Commands to run the project
```bash
# ML Phase 5 dataset pipeline & tests
python -m venv .venv && .venv\Scripts\activate   # macOS/Linux: source .venv/bin/activate
pip install -r ml/requirements.txt pytest
python ml/run_pipeline.py
pytest ml/tests/test_pipeline.py -v

# Backend (Python 3.10-3.12 recommended)
cd backend && pip install -r requirements-dev.txt
uvicorn main:app --reload --port 8000
python -m pytest -v

# Frontend
cd frontend && npm install && npm run dev && npm run build
```

## Exact next steps for Phase 6
1. Implement `ml/train.py`, `ml/evaluate.py`, and `ml/predict.py` using `ml/datasets/processed/train.csv` and `test.csv`.
2. Build TF-IDF + Logistic Regression and TF-IDF + Linear SVM pipelines (handling `22.39:1` imbalance via `class_weight="balanced"` / threshold tuning / calibration).
3. Evaluate both models on `test.csv` (precision, recall, F1, PR-AUC, ROC-AUC, confusion matrix, plus Internship subgroup inspection), select the best model, and save artifacts via `joblib` to `ml/saved_models/`.
