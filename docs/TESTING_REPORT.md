# ScamShield AI – Testing & Verification Report

**Verified on:** 2026-12-12

## 1. Backend Test Suite (`ScamShield/backend`)
Command:
```powershell
$env:DISABLE_RATE_LIMIT="1"
..\.venv\Scripts\python.exe -m pytest -q
```
- **Result:** `133 passed, 3 skipped, 0 failed`
- **Skipped:** 3 optional live-cluster tests in `tests/test_database.py` that require `MONGODB_TEST_URI`.
- **Coverage Includes:**
  - `tests/test_auth.py`: registration, duplicate email `409`, bcrypt hashing, login timing/401, JWT validation, `/auth/me`, `/auth/logout`
  - `tests/test_database.py`: user-scoped CRUD, indexes, schema validation, ownership isolation
  - `tests/test_adaption.py`: mocked Adaption AutoScientist train/status/download, timeouts, auth errors
  - `tests/test_analysis_integration.py`: auth guards (`401`), legitimate vs. fraudulent job & internship detection, URL SSRF protection + mocked fetch, PDF extraction (`PyMuPDF`) & PNG validation, history (`GET`/`DELETE /history`), saved reports (`POST`/`GET`/`DELETE /reports`), dashboard aggregation (`GET /dashboard`), cross-user `404` isolation, and profile update/change-password/delete

## 2. ML Test Suite (`ScamShield/ml`)
Command:
```powershell
.\.venv\Scripts\python.exe -m pytest ml/tests/ -q
```
- **Result:** `30 passed, 0 failed`
- **Holdout Protection:** `ml/datasets/processed/test.csv` SHA-256 confirmed unchanged:
  `C203F20D42E7086CC806B0405652F591B0EFCAE1801A50BFEC5F96CC83911358`

## 3. Frontend Build & Test Suite (`ScamShield/frontend`)
Commands:
```powershell
npm run build
npm test
```
- **Production Build:** Passed (`✓ built in 4.97s+`)
- **Vitest (`vitest run`):** `3 passed (3 files), 37 passed (37 tests)` (`src/test/validation.test.js`, `src/test/auth.test.jsx`, and `src/test/workflow.test.jsx`)

## 4. Live MongoDB Atlas & 12-Step E2E Verification
- `check_connection()` returned:
  `status: 'connected'`, `database: 'scamshield_ai'`, `collections_ready: True`, `missing_collections: []`
- **12-Step Live Atlas E2E Smoke Test:** Passed all 12 workflows against live MongoDB Atlas (register/login, legitimate job, fraudulent job, fraudulent internship, SSRF URL block + suspicious URL check, screenshot PNG OCR via `tesseract_image`, digital PDF extraction via `pymupdf`, explanation/top ML features, save & download report, dashboard & history counts, profile update & password change, and `401`/`404` cross-user isolation).
- **Scanned PDF OCR (`tesseract_pdf`):** Verified locally with `Tesseract 5.4.0.20240606` on an image-only PDF.
- **Train-Only CV Threshold Study (`ml/threshold_study.py`):** On 5-fold `StratifiedGroupKFold` (`train_enriched.csv`), threshold `-0.15` improved fraud recall from `71.56%` (at `0.0`) to `76.65%` (F1 `79.73%`, Macro F1 `89.43%`); baseline `best_model.joblib` was preserved untouched.
