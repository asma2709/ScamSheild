# Claude Handoff – ScamShield AI, Phase 4

**Latest ZIP:** `ScamShield-AI-Phase-04.zip` (complete Phase 3 project + Phase 4 changes)

## Project objective
ScamShield AI – Student Opportunity Safety Platform. Students submit job, internship and hackathon offers; the platform will flag fake/scam opportunities with an ML risk score, explanations, verification checks, OCR for screenshots/PDFs and a Tamil/English voice assistant.

## Technology stack
React 18 + Vite 5 + Tailwind 4 + React Router + Axios + Recharts (frontend) · FastAPI + Pydantic v2 + PyMongo 4.10 + PyJWT + bcrypt (backend) · MongoDB Atlas · scikit-learn (ML, later) · Vercel / Render. No Node backend.

## Completed phases
1. Foundation · 2. Full frontend UI (demo data) · 3. Student auth (register/login/JWT/protected routes) · 4. MongoDB integration (this phase, implemented; tests not yet executed – see below).

## Phase 4 status
| Area | Status |
|---|---|
| Connection management (shared client, config validation, start-up init, shutdown close) | Done |
| Collections: users, opportunities, analysis_results, saved_reports, uploaded_documents | Done |
| 9 idempotent indexes | Done |
| Pydantic validation, ObjectId checks, UTC ms timestamps | Done |
| Service layer with user ownership (`UserOwnedRepository`) | Done |
| Opportunity CRUD API + read APIs for analyses/reports/documents | Done |
| `GET /health/db` extended; `GET /health` unchanged | Done |
| Mocked + live test suites written | Done |
| **Mocked test suite executed** | **Pending** – sandbox had no network to install packages |
| **Live Atlas tests / `/health/db` against Atlas** | **Pending** – no credentials |
| README, architecture, development-progress | Done |

## Files added
`backend/app/database/collections.py`, `backend/app/database/indexes.py`, `backend/app/services/exceptions.py`, `backend/app/services/repository.py`, `backend/app/services/opportunity_service.py`, `backend/app/services/analysis_service.py`, `backend/app/services/report_service.py`, `backend/app/services/document_service.py`, `backend/app/schemas/common.py`, `backend/app/schemas/opportunity.py`, `backend/app/schemas/records.py`, `backend/app/routes/opportunities.py`, `backend/app/routes/records.py`, `backend/app/utils/db_helpers.py`, `backend/tests/test_database.py`, `backend/tests/test_live_mongodb.py`, `backend/pytest.ini`, `CLAUDE-HANDOFF-PHASE-04.md`.

## Files modified
`backend/main.py` (lifespan init, routers, exception handlers), `backend/app/config.py` (v0.4.0, `MONGODB_TIMEOUT_MS`, `mongodb_config_error`, `database_name_error`), `backend/app/database/mongodb.py` (Phase 3 functions kept; added lock, `get_db`, `get_collection`, `init_database`, richer `check_connection`), `backend/app/routes/deps.py` (added `database` dependency only), `backend/app/schemas/health.py` (optional fields), `backend/tests/conftest.py` (shared `db` fixture with real index setup, `database` override, `other_token`), `.env.example`, `backend/.env.example`, `backend/requirements.txt` (comment only), `README.md`, `docs/architecture.md`, `docs/development-progress.md`.
Unchanged auth code: `routes/auth.py`, `services/user_service.py`, `utils/security.py`, `schemas/auth.py`, `tests/test_auth.py`, all frontend files.

## MongoDB connection architecture
`app/database/mongodb.py`: one lazily created `MongoClient` (double-checked lock), `serverSelectionTimeoutMS = MONGODB_TIMEOUT_MS`. `init_database()` runs in the FastAPI lifespan: validate settings → ping → `ensure_indexes()`; never raises. `get_db()` returns the database and lazily runs `ensure_indexes` once if start-up couldn't. `close_connection()` on shutdown. `check_connection()` powers `/health/db` and never returns the URI/host/user. Flow: route → `Depends(database)` → service → `UserOwnedRepository` → PyMongo.

## Database and collections
Database: `DATABASE_NAME` (default `scamshield_ai`). Field lists: README → "Database (Phase 4)". `user_id`/`opportunity_id`/`analysis_id` stored as ObjectId, returned as strings; `_id` returned as `id`. `opportunities.fingerprint` (sha256 of type/title/company/url/description, normalised) enforces no-duplicates per student and is not returned.

## Indexes
users `uniq_email` (unique) · opportunities `user_id_created_at`, `uniq_user_opportunity_fingerprint` (unique) · analysis_results `user_id_analyzed_at`, `opportunity_id` · saved_reports `user_id_created_at`, `uniq_user_analysis_report` (unique) · uploaded_documents `user_id_uploaded_at`, `opportunity_id`.

## API endpoints
`GET /`, `GET /health`, `GET /health/db` · `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` · `POST|GET /opportunities`, `GET|PATCH|DELETE /opportunities/{id}` · `GET /analyses`, `GET /analyses/{id}` · `GET /reports`, `GET|DELETE /reports/{id}` · `GET /documents`, `GET|DELETE /documents/{id}`.

## Environment variables
`MONGODB_URI`, `DATABASE_NAME`, `MONGODB_TIMEOUT_MS`, `JWT_SECRET` (≥32 chars), `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `FRONTEND_URL`, `ENVIRONMENT`; tests only: `MONGODB_TEST_URI`. Frontend: `VITE_API_BASE_URL`.

## Commands
```bash
cd backend && python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload --port 8000
python -m pytest -v                        # mocked
MONGODB_TEST_URI="mongodb+srv://..." python -m pytest -m live -v   # live, throw-away DB
cd ../frontend && npm install && npm run dev && npm test
```

## Tests completed
Executed: `py_compile` on all backend files and a static undefined-name check (both passed). **Not executed:** the pytest suites (mocked and live) – no package installation possible in the sandbox; no Atlas credentials.

## Known issues
- Phase 4 pytest results are unknown until run locally; mongomock edge cases (datetime tz handling, unique checks on update) are the most likely places for a test to need adjusting.
- Cascade delete is not transactional. `/health/db` always returns HTTP 200. No `$jsonSchema` validators on Atlas. Phase 3 limitations unchanged.

## Exact next steps
1. Run `python -m pytest -v` in `backend/` and fix any failures (Phase 4 close-out).
2. Add a real `MONGODB_URI`, confirm `/health/db` = connected and `collections_ready: true`, run the live tests.
3. Phase 5 (awaiting the user's instruction; per the README plan): dataset preparation and ML model training (TF-IDF + Logistic Regression vs Linear SVM). When the model exists, write results with `AnalysisService.create_analysis_result()` – do not add a public endpoint that lets clients write their own scores.
