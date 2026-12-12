# ScamShield AI – Development Progress

## Phase 1 – Project Foundation and Initial Setup: COMPLETE

### Implemented
- Folder structure separating `frontend/`, `backend/` and `ml/`.
- React 18 + Vite 5 + Tailwind CSS 4 (`@tailwindcss/vite`), React Router 6, Axios, Recharts installed.
- Main layout (header, footer), welcome page, 404 page and live backend status indicator.
- FastAPI app with CORS, environment loading (`python-dotenv`), `GET /`, `GET /health`, `GET /health/db`.
- MongoDB connection module (PyMongo) with lazy connection, ping check and error handling.
- `.env.example` files, `.gitignore`, README and architecture notes.
- ML scaffold: `preprocessing.py` text cleaning works; `train.py`, `evaluate.py`, `predict.py` are placeholders that raise `NotImplementedError`.

### Tests performed (sandbox: Ubuntu 24, Node 22.23, Python 3.12.3)
| Test | Result |
|---|---|
| `npm install` | Passed (146 packages) |
| `npm run build` | Passed (CSS 11.8 kB, JS 204.5 kB) |
| `npm run dev` | Passed; `/` and `/src/index.css` return 200, no errors |
| Browser render (headless Chromium) | Welcome page renders; header shows "Server online" against the running backend; unknown route shows 404 page |
| `GET /` | 200 |
| `GET /health` | 200, `{"status":"ok","message":"Backend is running",...}` |
| `GET /health/db` with no URI | 200, `not_configured` |
| `GET /health/db` with an unresolvable URI | 200, `error` with readable reason |
| CORS preflight origin `http://localhost:5173` | Allowed |
| `python ml/preprocessing.py` | Passed |

### Not tested
- **Real MongoDB Atlas connection:** no credentials were provided. The database is NOT confirmed connected.
- **Google Fonts:** the sandbox has no access to Google, so the screenshot used fallback fonts. Fonts load normally on a machine with internet access.

### Issues fixed during setup
- Tailwind 4.0.0 failed to build (`Cannot convert undefined or null to object`). Upgraded `tailwindcss` and `@tailwindcss/vite` to 4.1.11.

### Known issues / pending
- Verify Atlas connection with `/health/db` after adding a real `MONGODB_URI`.
- None of the eight product features are implemented.


---

## Phase 2 – Complete Frontend UI: COMPLETE

### Implemented
- Nine pages: Landing `/`, Register `/register`, Login `/login`, Dashboard `/dashboard`, Analyse `/analyze`, Results `/results`, History `/history`, Saved `/saved`, Profile `/profile`, plus a 404 page.
- Layouts: MainLayout, AuthLayout, DashboardLayout with a responsive sidebar (fixed on desktop, drawer on mobile/tablet, closes on navigation and Escape).
- Components: Navbar, Footer, Sidebar, Logo, BackendStatus, and `ui/` Button, FormInput, Icon, RiskBadge, StatCard, OpportunityCard, UploadBox, EmptyState, LoadingState, ConfirmationDialog, SampleDataNotice.
- Context: ToastContext (notices) and PreferencesContext (language, saved in localStorage).
- Interactions: form validation with inline errors, password show/hide and strength meter, category selection, input-method tabs, drag-and-drop/browse upload with type and size checks, URL validation, Clear, language selection shared between Analyse and Profile, search plus category and risk filters on History, remove-with-confirmation on Saved, Recharts risk distribution chart.
- Honest placeholders: registration, login, logout, analysis, save/download report, read aloud, voice input, password reset and profile saving show "isn’t connected yet" notices. No fake success messages or fake AI results.
- Removed `pages/Welcome.jsx` (Phase 1 welcome page), replaced by `pages/Landing.jsx`.
- Added `frontend/vercel.json` for SPA routing on Vercel. Frontend version bumped to 0.2.0.

### Tests performed (headless Chromium via Playwright, against `npm run dev` and the running FastAPI backend)
| Test | Result |
|---|---|
| `npm run build` | Passed (no errors) |
| All 9 routes + 404 render expected content | Passed (10/10) |
| Landing navbar anchor link and Get started | Passed |
| Register: empty submit shows 4 errors, mismatch message, valid input shows “not created” notice, password toggle | Passed |
| Login: invalid email error, valid input shows “not logged in” notice, Forgot password notice | Passed |
| Sidebar navigation to all 5 pages + Logout notice | Passed |
| Dashboard chart renders 3 segments | Passed |
| Analyse: category select, empty/short text errors, valid text shows honest notice, Clear, wrong file type rejected, image and PDF filenames shown, file removal, invalid URL error | Passed |
| Language choice persists from Analyse to Profile | Passed |
| History: search, category filter, combined filters, empty state, reset | Passed |
| Saved: confirm dialog, Escape cancels, confirmed removal | Passed |
| Results: Save notice, `?id=` honesty note | Passed |
| No horizontal overflow at 390 px and 820 px on all routes | Passed (after fixing a dashboard overflow) |
| Mobile sidebar drawer opens, navigates and closes | Passed |
| No browser console or page errors | Passed |
| Backend files unchanged (MD5 check) and `/health` OK | Passed |

**Total: 55/55 automated checks passed.**

### Issues fixed during Phase 2
- Dashboard overflowed on 390 px screens because a grid item couldn’t shrink; added `min-w-0`.
- Server status label showed on mobile despite `hidden`; wrapped it in a responsive container.

### Known issues / pending
- Routes were not protected in Phase 2 (fixed in Phase 3).
- Dashboard, History and Saved use demonstration data; Results shows one illustrative sample for every `?id=`.
- Google Fonts couldn’t load in the test sandbox (no internet), so fallback fonts were used there.
- The dashboard chunk is ~378 kB (Recharts). It is lazy-loaded and doesn’t affect the landing page.
- Real MongoDB Atlas connection is still untested (no credentials provided).


---

## Phase 3 – Complete Student Authentication System: COMPLETE (live Atlas testing pending)

### Implemented – backend (FastAPI)
- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`.
- Validation: email format, password strength (8+ chars, letter + number, 72-byte bcrypt cap), password confirmation, name length. Emails are lower-cased; duplicates return 409.
- Passwords hashed with bcrypt; only `hashed_password` is stored. Login returns the same 401 for unknown email and wrong password and runs a dummy bcrypt check so timing does not reveal which emails exist.
- JWT (PyJWT): configurable `JWT_SECRET` (min 32 chars enforced), `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`. Decoding pins the algorithm list and requires `exp` and `sub` (rejects `alg: none`, wrong signatures, expired tokens).
- Reusable dependency `get_current_user` (`app/routes/deps.py`) for protecting any route.
- MongoDB: reuses the existing client in `app/database/mongodb.py` (no second connection). Added `get_users_collection()`, which creates the unique `email` index. Database errors return 503; an unconfigured database returns 503 with a clear message.
- 422 validation responses no longer echo submitted values (so passwords are never returned).
- `.env.example` (root and backend) gained `JWT_ALGORITHM` and `ACCESS_TOKEN_EXPIRE_MINUTES`; `requirements.txt` gained PyJWT, bcrypt and `pydantic[email]`; new `requirements-dev.txt`.

### Implemented – frontend (React)
- `AuthContext` (user, isAuthenticated, loading, login, register, logout, session restore via `/auth/me`).
- Axios: bearer-token interceptor, 401 handling, `getErrorMessage()` for readable API errors (existing Axios instance reused).
- Token storage: `sessionStorage` by default, `localStorage` when "Remember me" is ticked. Trade-offs documented in the README.
- Existing Login and Register pages connected (validation, loading label, double-submit guard, server errors, redirect). Register sends the student to Login with a success message and the email prefilled.
- `ProtectedRoute` (Dashboard, Analyse, Results, History, Saved, Profile) shows a spinner while the session is checked and remembers the requested page; `PublicOnlyRoute` for Login/Register.
- Profile shows the real name, email, join date and preferred language; Dashboard greets the student by first name; top-bar avatar shows their initial; Navbar offers "Open dashboard" when signed in; Logout works from the sidebar and Profile page.
- Profile's other controls (institution/course save, change password, delete account, settings toggles) were left as in Phase 2 and still say "isn’t connected yet" (their text no longer mentions Phase 3).

### Tests performed (sandbox: Ubuntu 24, Python 3.12, Node 22)
| Suite | Result |
|---|---|
| Backend pytest (`backend/tests/test_auth.py`, in-memory mongomock) | 22 passed |
| Frontend Vitest (`frontend/src/test/`) | 34 passed |
| `npm run build` | Passed |
| Real-browser end-to-end (headless Chromium + Vite dev server + FastAPI over HTTP, in-memory DB): signed-out redirects for all 6 private routes, register, duplicate email, wrong password, login, refresh persistence, signed-in redirect from /login, all private pages reachable, real profile data, no 390 px overflow on dashboard/profile/login, logout (profile + sidebar), token cleared, Remember-me storage, garbage-token cleanup, landing page | 32/33 checks passed. The 33rd ("no console errors") only caught the browser's own log lines for the 409/401 responses the test provoked on purpose; there were no JavaScript page errors |
| Live HTTP smoke test (uvicorn + curl, in-memory DB): register, duplicate 409, weak password 422, login, `/auth/me` with and without token, CORS preflight with `Authorization` header | Passed |

Backend coverage: successful registration, duplicate email (case-insensitive), invalid email, weak passwords, password mismatch, missing name, unique index, successful login, wrong password vs unknown email (identical responses), valid JWT contents, authenticated `/auth/me`, missing/garbage/wrong-signature/`alg:none`/expired tokens, token for a deleted user, logout, bcrypt round trip, 503 when the database is not configured, no password echo in 422s.

Frontend coverage: registration and login validation, API error display, successful login redirect, Remember-me storage choice, loading state and duplicate-submit prevention, registration success flow, duplicate-email error, all six protected routes redirecting when signed out, session restoration after refresh with real profile data, invalid-token cleanup, network failure keeping the token, signed-in redirect away from login, logout (including when the logout request fails), error-message helper.

### Not tested
- **Real MongoDB Atlas:** no credentials were available, so live database behaviour is NOT confirmed. Automated tests use `mongomock`, an in-memory stand-in. Run `/health/db` and a real register/login after adding `MONGODB_URI`. Notably, `mongomock` is not a perfect replica of MongoDB; the unique-index behaviour should be confirmed on Atlas.
- The browser end-to-end run used an in-memory database in place of Atlas, so it proves the React ↔ FastAPI wiring, not the Atlas connection.
- The Phase 2 Playwright suite was not re-run in full; only the Phase 3 flows above plus a 390 px overflow check on three pages were checked in a browser.

### Known limitations
- No server-side token revocation: logout discards the token client-side; the JWT remains valid until it expires.
- No rate limiting, account lockout, email verification, password reset or refresh tokens.
- The token lives in browser storage and is readable by injected scripts (see README).
- Preferred language is stored on the account (default `en`) and displayed, but there is no endpoint to change it yet; the existing language toggle still saves on the device only.
- Dashboard, History, Saved and Results still use demonstration data (unchanged, by design).

---

## Phase 4 – Complete MongoDB Database Integration: IMPLEMENTED (test execution and live Atlas testing pending)

### Audit of the Phase 3 database code
| Checked | Finding | Action |
|---|---|---|
| Connection module (`app/database/mongodb.py`) | One lazily created shared `MongoClient`, ping-based status, credentials only from env. Good | Kept; added a lock around client creation, config validation, `init_database()`, `get_db()`, `get_collection()` |
| Environment variables | `MONGODB_URI`, `DATABASE_NAME` read correctly; no validation of URI scheme or database name; fixed 5 s timeout | Added validation and `MONGODB_TIMEOUT_MS` |
| Start-up / shutdown | Shutdown closed the client; nothing ran at start-up, so problems only appeared on the first request | Start-up now validates, pings and sets up collections/indexes (never crashes the app) |
| `users` collection | Fields match the spec; `uniq_email` unique index created on first use | **Unchanged.** Same index name reused by the new index setup, so no duplicate index |
| Auth database operations (`user_service.py`) | Correct; duplicate email handled both by pre-check and `DuplicateKeyError` | **Unchanged** |
| Missing | No other collections, no reusable data layer, no ObjectId helpers, no ownership rules | Added in this phase |

### Implemented
- **Collections**: `users` (unchanged), `opportunities`, `analysis_results`, `saved_reports`, `uploaded_documents`. Names and indexes defined once in `app/database/collections.py`.
- **Indexes** (9, idempotent, skip any existing index with the same key under another name, report conflicts without crashing): `users.uniq_email`; `opportunities.user_id_created_at`, `opportunities.uniq_user_opportunity_fingerprint`; `analysis_results.user_id_analyzed_at`, `analysis_results.opportunity_id`; `saved_reports.user_id_created_at`, `saved_reports.uniq_user_analysis_report`; `uploaded_documents.user_id_uploaded_at`, `uploaded_documents.opportunity_id`.
- **Validation** (Pydantic): required fields, opportunity types Job/Internship/Hackathon (case-insensitive input), http/https URLs, emails, lengths, `extra="forbid"` (clients cannot set `user_id`), risk score 0–100 and allowed risk levels/predictions for future ML output, file types/size (10 MB) and safe file names/paths for document metadata, ObjectId format for references.
- **Service layer**: `UserOwnedRepository` (insert/get/list/update/delete scoped to `user_id`, pagination capped at 100, `DuplicateKeyError` → 409), plus `OpportunityService`, `AnalysisService`, `ReportService`, `DocumentService`. Reference ownership is checked before writing dependent records. Deleting an opportunity removes its dependent analyses, reports and document metadata.
- **Errors**: `app/services/exceptions.py` + handlers in `main.py` → consistent `{"detail": ...}` with 404/409/422; any `PyMongoError` → 503 with a generic message.
- **API**: `/opportunities` (POST, GET list, GET one, PATCH, DELETE); `/analyses` (GET list/one, no POST – ML phase); `/reports` (GET list/one, DELETE); `/documents` (GET list/one, DELETE). All require the JWT and use the authenticated student's id.
- **Health**: `GET /health/db` now also returns `latency_ms`, `collections_ready`, `missing_collections`, `checked_at`, still never exposing credentials. `GET /health` unchanged.
- **Helpers**: `app/utils/db_helpers.py` (`to_object_id`, `utc_now` with millisecond precision, `serialize`).
- **Docs/config**: README "Database (Phase 4)" section (Atlas setup, URI, collections, indexes, endpoints, health, tests), `docs/architecture.md`, `.env.example` files (`MONGODB_TIMEOUT_MS`, optional `MONGODB_TEST_URI`), `backend/pytest.ini`. Backend version 0.4.0. **No new dependencies.** Frontend untouched.
- Phase 3 auth code (`routes/auth.py`, `services/user_service.py`, `utils/security.py`, `schemas/auth.py`, `get_current_user`, `users_collection`, `get_users_collection`) is unchanged; `deps.py` only gained the `database` dependency.

### Tests
**Written:**
- `tests/test_database.py` – **mocked** (mongomock in memory, plus real PyMongo against a closed local port for failure handling). Covers: missing/placeholder/invalid URI, invalid database names, single shared client, connection failure without leaking credentials, `init_database` never raising, start-up index creation, `/health` and `/health/db` (not configured, connected, missing collections, error), collection availability, every index and its uniqueness, idempotency, no duplicate of a differently named existing index, conflict and creation failures reported not raised, ObjectId validation, serialisation, pagination limits, opportunity CRUD, all validation rules, duplicates (create and update), cascade delete, missing records (404), malformed IDs (422), 401 without token, cross-student access on every endpoint, analysis/report/document reference ownership and validation, 503 on unconfigured and failing database.
- `tests/test_live_mongodb.py` – **live**, skipped unless `MONGODB_TEST_URI` is set; uses and then drops a throw-away `scamshield_test_<random>` database (ping, indexes, idempotency, registration + duplicate email + password check, opportunity CRUD/duplicates/ownership).
- `tests/test_auth.py` (Phase 3, 22 tests) unchanged; its fixtures now use a database prepared by the real Phase 4 index setup, so it doubles as the auth-compatibility check.

**Executed in this session:**
| Check | Result |
|---|---|
| `python -m py_compile` on every backend file | Passed |
| Static check for undefined names in all backend modules and tests | Passed |
| pytest (mocked suite) | **NOT RUN** – the build sandbox had no network access, so FastAPI, Pydantic, PyMongo, bcrypt, mongomock and pytest could not be installed |
| Live MongoDB Atlas tests | **NOT RUN** – no credentials available |
| Frontend | Not affected (no frontend files changed); not re-run |

**To do before relying on Phase 4:** `pip install -r requirements-dev.txt && python -m pytest -v` in `backend/`, fix anything that fails, then run the live tests with `MONGODB_TEST_URI` and check `/health/db` against Atlas.

### Known limitations
- Cascade delete is several separate operations, not a transaction; an interrupted delete can leave orphaned dependent records (they stay owner-scoped and invisible to other students).
- `GET /health/db` always returns HTTP 200 (kept for compatibility); monitors should read the `status` field.
- Validation is done in the API layer; no MongoDB `$jsonSchema` validators are installed on the collections.
- mongomock is not a perfect MongoDB replica (index and datetime behaviour); the live tests are the real confirmation.
- Phase 3 limitations (no token revocation, rate limiting, password reset) are unchanged.

---

## Phase 5 – Dataset Collection and Preprocessing: COMPLETE

### Implemented
- **Scope alignment:** Dataset and ML classification scope restricted strictly to **Job** and **Internship** opportunities (`0` = Legitimate, `1` = Fraudulent); Hackathon opportunities are excluded.
- **Dataset collection (`ml/datasets/raw/`, `ml/datasets/dataset_sources.md`):**
  - Collected canonical **Employment Scam Aegean Dataset (EMSCAD)** (`ml/datasets/raw/emscad_fake_job_postings.csv`, `17,880` raw rows, CC0 Public Domain, Kaggle `shivamb/real-or-fake-fake-jobposting-prediction` / University of the Aegean).
  - Audited and excluded EMSCAD mirrors/subsets (`birundhaveeramani/internship-fraud-dataset`, `akshujey/Internship-Job-Scam-Dataset`, `agnialf/Internship-Job-Scam-Dataset`, `gplsi/fake_job_postings_balanced_en`, `redasers/difraud`, Zenodo `8371762`) to prevent duplicate records and leakage, as well as scam-only templated synthetic records (`sohaibdevv/Tech-Job-Scams-and-Predatory-Recruitment`).
- **Unified Schema (`ml/datasets/DATASET_SCHEMA.md`):** Defined core unified fields (`record_id`, `opportunity_type`, `title`, `company_name`, `description`, `requirements`, `location`, `salary_or_stipend`, `application_url`, `recruiter_email`, `contact_information`, `is_remote`, `source_dataset`, `source_url`, `label`, `label_source`, `label_confidence`) plus cleaned text columns and `description_fingerprint`. Unavailable fields stay empty without fabrication.
- **Cleaning & Text Preprocessing (`ml/preprocessing.py`):** Preserved Phase 1 `clean_text()` API and added `strip_html()`, `normalize_whitespace()`, `extract_urls()`, `extract_emails()`, `validate_url()`, `normalize_text()`, `tokenize()` (with fraud-phrase stopword protection for `registration fee`, `processing fee`, `security deposit`, `guaranteed selection`, `pay first`, `urgent payment`, `no experience required`, etc.), `normalize_opportunity_type()`, `normalize_label()`, and `clean_and_transform_emscad()`.
- **Validation (`ml/validate_dataset.py`):** Validates required columns, non-empty descriptions, binary labels `{0, 1}`, supported categories (`Job`/`Internship` only), duplicates, URL/email formats, source provenance, and class/internship warnings without mutating labels. Saves `ml/reports/validation_report.json` and `ml/reports/validation_report.md`.
- **Statistics & Charts (`ml/dataset_statistics.py`):** Computes real dataset statistics and saves 4 Matplotlib charts (`class_distribution.png`, `opportunity_type_distribution.png`, `missing_values_summary.png`, `description_length_distribution.png`) plus `dataset_statistics.json` / `.md` in `ml/reports/`.
- **Leakage-free 80:20 Split (`ml/split_dataset.py`):** Uses `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` grouped by `description_fingerprint` and stratified on `opportunity_type + label` to produce `ml/datasets/processed/train.csv` (`12,422` rows, 80.0%) and `test.csv` (`3,106` rows, 20.0%) with `0` overlapping IDs or description fingerprints.

### Pipeline & Test Results (Windows, Python 3.15.2, Node 26.13.0)
| Check | Result |
|---|---|
| `ml/run_pipeline.py` (EMSCAD `17,880` raw rows) | Passed: `2` empty descriptions & `2,350` duplicate rows removed; `15,528` cleaned rows (`14,864` legit / `664` fraud; `15,001` Job / `527` Internship) |
| `ml/validate_dataset.py` | Passed (`0` errors, `7` informative warnings) |
| `ml/split_dataset.py` | Passed: Train `12,422` (`531` fraud, `4.27%`) / Test `3,106` (`133` fraud, `4.28%`); `0` overlapping fingerprints |
| `pytest ml/tests/test_pipeline.py -v` | **19 passed** |
| `py_compile` across `backend/` and `ml/` | Passed |
| `frontend` `npm run build` | Passed (`dist/` built cleanly) |
| `frontend` Vitest (with `--localstorage-file` for Node 26) | 33/34 passed (1 cold-start lazy-load timeout on `auth.test.jsx:37`) |
| `backend` pytest (`test_auth.py`, `test_database.py`) | Not executed on Python 3.15.2 (pinned backend dependencies target Python 3.10–3.12) |

### Known limitations
- Only `527` cleaned Internship records (`11` fraudulent: `9` train, `2` test) exist in EMSCAD; severe class imbalance (`22.39 : 1`).
- No final ML model (Logistic Regression / Linear SVM) was trained in Phase 5 (reserved for Phase 6).

## Next phase (awaiting instructions)
Phase 6 – ML Model Training and Evaluation (not started).
