# ScamShield AI – Student Opportunity Safety Platform

> **Stay Alert. Verify Before You Apply.**

ScamShield AI helps students spot fraudulent or suspicious **job** and **internship** opportunities before they share personal details or pay any money. (*Note: Hackathon opportunities are excluded from the Phase 5 dataset and ML classification scope.*)

## Problem statement

Students are frequent targets of fake recruiters, paid "internships", and certificate-selling schemes that ask for registration deposits. These offers often arrive on WhatsApp, Telegram, email or social media, look official, and pressure students to act fast. Most students have no quick, reliable way to check whether an offer is genuine.

## Objectives

- Let students submit an opportunity as text, screenshot, PDF or URL and receive an AI-based risk assessment.
- Use a trained machine learning model rather than keyword rules alone.
- Show a clear risk score and risk level, with the exact suspicious sentences highlighted and explained.
- Run verification checks (domain, contact details, payment requests) on the opportunity.
- Support Tamil and English voice interaction.
- Keep each student's analysis history and reports private to their account.

## Final feature list

1. Job and Internship Fraud Detection (Hackathons excluded from dataset & ML scope)
2. Trained Machine Learning Classification Model
3. Risk Score and Risk-Level Classification
4. Evidence-Based AI Explanations with Suspicious Text Highlighting
5. Opportunity Verification Engine
6. Screenshot and PDF Analysis using OCR
7. Tamil and English Voice Assistant
8. Analysis History and Saved Reports

Plus a mandatory account module: student registration and login, JWT authentication, bcrypt password hashing, protected routes and user-specific data storage.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite 5, Tailwind CSS 4, React Router 6, Axios, Recharts |
| Backend | Python 3.10+, FastAPI, Uvicorn, Pydantic 2, PyJWT, bcrypt |
| Database | MongoDB Atlas, PyMongo |
| Machine learning | scikit-learn, TF-IDF, Logistic Regression, Linear SVM (comparison) |
| Document processing | Tesseract OCR, Pillow, PyMuPDF |
| Voice | Web Speech API, SpeechSynthesis API |
| Deployment | Vercel (frontend), Render (backend), MongoDB Atlas (database) |

There is no Node.js backend; FastAPI handles all server operations.

## Folder structure

```
ScamShield-AI/
├── frontend/                       React + Vite client
│   ├── public/favicon.svg
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/                 Button, FormInput, Icon, RiskBadge, StatCard, OpportunityCard,
│   │   │   │                       UploadBox, EmptyState, LoadingState, ConfirmationDialog, SampleDataNotice
│   │   │   ├── Navbar.jsx Footer.jsx Sidebar.jsx Logo.jsx BackendStatus.jsx RouteGuards.jsx
│   │   ├── layouts/                MainLayout (public), AuthLayout, DashboardLayout
│   │   ├── pages/                  Landing, Register, Login, Dashboard, Analyze, Results,
│   │   │                           History, Saved, Profile, NotFound
│   │   ├── context/                AuthContext (session), ToastContext (notices), PreferencesContext (language)
│   │   ├── hooks/useBackendHealth.js
│   │   ├── services/               api.js (Axios + JWT header), authService.js, tokenStorage.js
│   │   ├── test/                   Vitest + Testing Library tests
│   │   ├── utils/                  constants, validation, sampleData (demo only), cn
│   │   ├── App.jsx                 Routes (lazy-loaded app pages)
│   │   ├── main.jsx                Entry point + providers
│   │   └── index.css               Tailwind import + design tokens
│   ├── index.html  package.json  vite.config.js  vercel.json  .env.example
├── backend/                        FastAPI server
│   ├── app/
│   │   ├── config.py               Environment settings (JWT, MongoDB, validation of DB settings)
│   │   ├── database/
│   │   │   ├── mongodb.py          Shared PyMongo client, ping, init_database(), get_db(), health check
│   │   │   ├── collections.py      Collection names + index definitions (single source of truth)
│   │   │   └── indexes.py          Idempotent collection/index creation
│   │   ├── routes/health.py        GET /, /health, /health/db
│   │   ├── routes/auth.py          /auth/register, /auth/login, /auth/me, /auth/logout
│   │   ├── routes/opportunities.py /opportunities CRUD (Phase 4)
│   │   ├── routes/records.py       /analyses, /reports, /documents read access (Phase 4)
│   │   ├── routes/deps.py          get_current_user (JWT), users_collection and database dependencies
│   │   ├── schemas/                health.py, auth.py, common.py, opportunity.py, records.py
│   │   ├── services/               user_service, repository (user-owned CRUD), opportunity_service,
│   │   │                           analysis_service, report_service, document_service, exceptions
│   │   ├── utils/security.py       bcrypt hashing + JWT create/decode
│   │   ├── utils/db_helpers.py     ObjectId parsing, UTC timestamps, document serialisation
│   │   └── models/ middleware/     (future phases)
│   ├── tests/                      pytest suite (mocked in-memory DB; optional live Atlas tests)
│   ├── main.py  pytest.ini  requirements.txt  requirements-dev.txt  .env.example
├── ml/                             Dataset pipeline & future model training code
│   ├── datasets/
│   │   ├── raw/                    Untouched source CSV (EMSCAD: 17,880 rows)
│   │   ├── processed/              opportunities_cleaned.csv (15,528 rows), train.csv, test.csv
│   │   ├── external/               Future supplemental datasets + exclusion audit README
│   │   ├── DATASET_SCHEMA.md       Unified Job & Internship schema (Phase 5)
│   │   └── dataset_sources.md      Sources, licensing, counts & limitations (Phase 5)
│   ├── reports/                    Cleaning/validation/statistics/split reports & PNG charts
│   ├── tests/test_pipeline.py      Phase 5 dataset pipeline pytest suite (19 tests)
│   ├── notebooks/ saved_models/
│   ├── preprocessing.py            Cleaning, HTML/URL/email extraction, tokenization
│   ├── validate_dataset.py         Schema, scope, label & duplicate validation
│   ├── dataset_statistics.py       Real statistics & Matplotlib charts
│   ├── split_dataset.py            Leakage-free group-stratified 80:20 split
│   ├── run_pipeline.py             End-to-end Phase 5 runner
│   ├── train.py evaluate.py predict.py   (Phase 6+ placeholders)
│   └── requirements.txt
├── docs/  architecture.md  development-progress.md
├── README.md  .gitignore  .env.example
```

## Frontend pages

| Route | Page | Status |
|---|---|---|
| `/` | Landing page | UI complete |
| `/register` | Registration with validation | Connected to `POST /auth/register`; signed-in students are redirected away |
| `/login` | Login with validation | Connected to `POST /auth/login`; signed-in students are redirected away |
| `/dashboard` | Student dashboard with chart | **Protected.** Greets the real student; stats are demonstration data |
| `/analyze` | Opportunity analysis input | **Protected.** Analysis engine not connected |
| `/results` | Analysis report | **Protected.** Illustrative sample only |
| `/history` | Analysis history with search and filters | **Protected.** Demonstration data |
| `/saved` | Saved reports | **Protected.** Demonstration data |
| `/profile` | Profile, language and settings | **Protected.** Shows the real name, email, join date and preferred language |

## Prerequisites

- Node.js 18 or later (tested with Node 22) and npm
- Python 3.10 or later (tested with Python 3.12)
- A MongoDB Atlas account and cluster (free tier is enough)
- Tesseract OCR (needed only from the OCR phase onward)

## Environment variables

**Backend** – copy the template and fill in real values:

```bash
cp .env.example backend/.env
```

| Variable | Purpose |
|---|---|
| `MONGODB_URI` | MongoDB Atlas connection string |
| `DATABASE_NAME` | Database name (default `scamshield_ai`). Letters, digits, `_` and `-`; max 63 bytes |
| `MONGODB_TIMEOUT_MS` | How long to wait for MongoDB before failing, in ms (default `5000`) |
| `JWT_SECRET` | Secret that signs tokens. **Required for login.** At least 32 random characters |
| `JWT_ALGORITHM` | Signing algorithm (default `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime in minutes (default `60`) |
| `FRONTEND_URL` | Allowed CORS origin(s), comma-separated |
| `ENVIRONMENT` | `development` or `production` |

**Frontend** – optional; defaults to `http://localhost:8000`:

```bash
cp frontend/.env.example frontend/.env
```

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | URL of the FastAPI backend |

Generate a secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Never commit `.env` files. They are excluded by `.gitignore`.

## Authentication (Phase 3)

### MongoDB configuration

1. In MongoDB Atlas create a free cluster and a database user, and allow your IP under *Network Access*.
2. Copy the connection string (*Connect → Drivers*) into `backend/.env` as `MONGODB_URI`, replacing `<username>` and `<password>`.
3. Set `DATABASE_NAME` (default `scamshield_ai`) and a `JWT_SECRET`.
4. Start the backend and open http://localhost:8000/health/db. It should report `connected`.

The backend reuses the single connection in `app/database/mongodb.py`. The `users` collection and its **unique index on `email`** are created automatically on first use.

`users` document:

| Field | Notes |
|---|---|
| `_id` | ObjectId; becomes the JWT `sub` |
| `full_name` | Whitespace-normalised |
| `email` | Lower-cased, unique |
| `hashed_password` | bcrypt hash; the plain password is never stored |
| `preferred_language` | `en` (default) or `ta` |
| `created_at`, `updated_at` | UTC |

### API endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | – | Body: `full_name`, `email`, `password`, `confirm_password`. 201 on success, 409 if the email exists, 422 on invalid input |
| POST | `/auth/login` | – | Body: `email`, `password`. Returns `access_token`, `token_type`, `expires_in`, `user`. Wrong email and wrong password give the **same** 401 |
| GET | `/auth/me` | Bearer | Returns the signed-in student's profile |
| POST | `/auth/logout` | Bearer | Confirms logout (see below) |

Password rules: at least 8 characters, at least one letter and one number, at most 72 bytes (a bcrypt limit).

### How JWT authentication works

1. Login verifies the password with bcrypt and returns a signed JWT (`sub` = user id, `iat`, `exp`).
2. The frontend sends it on every request as `Authorization: Bearer <token>` (Axios request interceptor).
3. Protected endpoints depend on `get_current_user` (`app/routes/deps.py`), which verifies the signature, algorithm and expiry, then loads the user. Missing, malformed, tampered, expired or orphaned tokens all return `401`. Use it on any future private route: `current: dict = Depends(get_current_user)`.
4. Tokens are stateless, so **logout** discards the token in the browser (and `POST /auth/logout` verifies and acknowledges it). The token itself stays technically valid until it expires, because there is no server-side denylist yet. Keep `ACCESS_TOKEN_EXPIRE_MINUTES` short.

### Frontend session handling

- `AuthContext` exposes `user`, `isAuthenticated`, `loading`, `login`, `register`, `logout`.
- On page load it checks any stored token with `GET /auth/me`. Until that finishes, `ProtectedRoute` shows a spinner, so private content never flashes.
- `ProtectedRoute` guards Dashboard, Analyse, Results, History, Saved and Profile and returns students to the page they wanted after login. `PublicOnlyRoute` keeps signed-in students off `/login` and `/register`.
- A `401` from any protected request clears the session. A network failure does **not** log the student out.

### Security notes (token storage trade-offs)

The token is kept in browser storage, which is **not** fully secure: any JavaScript running on the page (for example through an XSS flaw) can read it.

- **Remember me ticked:** `localStorage`. The session survives closing the browser, but exposure lasts longer.
- **Remember me unticked:** `sessionStorage`. The session ends when the tab or browser closes.
- React escapes rendered text and the app does not use `dangerouslySetInnerHTML`, which reduces XSS risk, but that is a mitigation, not a guarantee.
- A more robust option is an `httpOnly`, `Secure`, `SameSite` cookie issued by the backend. It needs CSRF protection and cookie-aware CORS, so it is left as a future hardening step.
- Other limits: no login rate limiting or account lockout, no email verification, no password reset, no refresh tokens. In production use HTTPS only.

### Registering and logging in

1. Start the backend and frontend (below) and open http://localhost:5173.
2. Click **Get started**, fill in name, email and password, and submit. You are sent to the login page.
3. Log in. You land on the dashboard (or the page you originally asked for). Refreshing keeps you signed in.
4. Use **Logout** in the sidebar or on the Profile page to end the session.

### Running the tests

```bash
# Backend (in-memory mongomock database; real data is never touched; see "Database tests" for live tests)
cd backend
pip install -r requirements-dev.txt
python -m pytest

# Frontend (Vitest + Testing Library; the API layer is mocked)
cd frontend
npm install
npm test
```

## Database (Phase 4)

### MongoDB Atlas setup

1. Sign in at https://cloud.mongodb.com and create a project and a free **M0** cluster.
2. **Database Access → Add New Database User**: choose password authentication and give the user *Read and write to any database* (or `readWrite` on your database only). Avoid `@ : / ? #` in the password, or URL-encode them.
3. **Network Access → Add IP Address**: add your current IP. For Render, add Render's outbound IPs (or `0.0.0.0/0` while testing, then tighten it).
4. **Database → Connect → Drivers → Python**: copy the `mongodb+srv://...` string.
5. In `backend/.env` set `MONGODB_URI` to that string with your user and password filled in, and `DATABASE_NAME` (default `scamshield_ai`). You don't need to create the database or collections by hand.
6. Start the backend. The log shows `MongoDB connected (database 'scamshield_ai'); indexes created: ...`. Open http://localhost:8000/health/db: it should show `"status": "connected"` and `"collections_ready": true`.

### Connection architecture

- One `MongoClient` per process (`app/database/mongodb.py`), created lazily and shared by every request; PyMongo pools connections internally.
- On start-up `init_database()` validates the settings, pings MongoDB and creates any missing collections and indexes. It never crashes the app: if Atlas is unreachable, `/health` still works, database routes return **503**, and the setup is retried on the first database request. The client is closed on shutdown.
- Settings are checked before connecting: a missing or placeholder URI, a URI without `mongodb://`/`mongodb+srv://`, or an invalid `DATABASE_NAME` is reported as `not_configured` with a clear reason. Error messages and logs never include the URI, host, username or password.
- Routes never query MongoDB directly. They call services (`app/services/`), which use `UserOwnedRepository` so every read, update and delete is filtered by **both** the record `_id` and the authenticated student's `user_id`. Another student's record behaves exactly like a missing one (404).

### Collections

All timestamps are UTC. All `user_id`, `opportunity_id` and `analysis_id` values are stored as ObjectIds and returned as 24-character strings (`_id` is returned as `id`).

**`users`** (unchanged from Phase 3): `_id`, `full_name`, `email` (lower-case, unique), `hashed_password` (bcrypt), `preferred_language` (`en`/`ta`), `created_at`, `updated_at`.

**`opportunities`** – what a student submits for checking.

| Field | Notes |
|---|---|
| `user_id` | Owner (from the JWT, never from the request body) |
| `opportunity_type` | `Job`, `Internship` or `Hackathon` (lower-case input such as `job` is accepted) |
| `opportunity_title` | 2–200 characters |
| `company_name` | Optional, up to 150 characters |
| `description` | 10–20,000 characters |
| `application_url` | Optional, must be `http`/`https` |
| `recruiter_email` | Optional, valid email, stored lower-case |
| `source_type` | `text`, `url`, `email`, `screenshot`, `pdf` or `other` (default `text`) |
| `fingerprint` | Internal hash of type, title, company, URL and description, used to block duplicates (not returned by the API) |
| `submitted_at`, `created_at`, `updated_at` | Set by the server |

**`analysis_results`** – storage for future ML output. Phase 4 generates **no** predictions; the ML phase will write here through `AnalysisService.create_analysis_result()`.
Fields: `user_id`, `opportunity_id` (must be one of the student's own opportunities), `risk_score` (0–100), `risk_level` (`Low`/`Medium`/`High`), `prediction` (`legitimate`/`suspicious`/`scam`/`uncertain`), `suspicious_indicators` (list of strings), `explanation`, `model_version`, `analyzed_at`.

**`saved_reports`**: `user_id`, `analysis_id` (must be the student's own analysis), `report_title` (2–150 characters), `report_data` (object), `created_at`, `updated_at`. One report per analysis per student.

**`uploaded_documents`** – metadata only; file bytes are **not** stored in MongoDB.
Fields: `user_id`, `opportunity_id` (optional, must be the student's own), `file_name` (no folders), `file_type` (`image/png`, `image/jpeg`, `image/webp`, `application/pdf`), `file_size` (1 byte – 10 MB, matching the frontend limit), `storage_path` (relative path in external storage; `..` and absolute paths rejected), `uploaded_at`.

Deleting an opportunity also deletes that student's analysis results, saved reports and document metadata that depend on it.

### Indexes

Created automatically and idempotently (an index whose key already exists under any name is reused, never duplicated; conflicts are logged and shown in the start-up log, not raised).

| Collection | Index name | Keys | Unique | Purpose |
|---|---|---|---|---|
| users | `uniq_email` | `email` | ✓ | One account per email (Phase 3 index, kept) |
| opportunities | `user_id_created_at` | `user_id, created_at desc` | | A student's list, newest first; also serves `user_id` lookups |
| opportunities | `uniq_user_opportunity_fingerprint` | `user_id, fingerprint` | ✓ | No duplicate submissions per student |
| analysis_results | `user_id_analyzed_at` | `user_id, analyzed_at desc` | | A student's analyses; also serves `user_id` lookups |
| analysis_results | `opportunity_id` | `opportunity_id` | | Analyses of one opportunity |
| saved_reports | `user_id_created_at` | `user_id, created_at desc` | | A student's reports; also serves `user_id` lookups |
| saved_reports | `uniq_user_analysis_report` | `user_id, analysis_id` | ✓ | One saved report per analysis |
| uploaded_documents | `user_id_uploaded_at` | `user_id, uploaded_at desc` | | A student's documents; also serves `user_id` lookups |
| uploaded_documents | `opportunity_id` | `opportunity_id` | | Documents of one opportunity |

A compound index that starts with `user_id` answers plain `user_id` queries too, so separate single-field `user_id` indexes would only add write cost.

### Phase 4 API endpoints

All require `Authorization: Bearer <token>` and only ever touch the signed-in student's records.

| Method | Path | Description |
|---|---|---|
| POST | `/opportunities` | Save an opportunity. 201; 409 if the same student already saved it; 422 on invalid input |
| GET | `/opportunities?skip=0&limit=20&opportunity_type=Job` | List (newest first, `limit` max 100) → `{items, total, skip, limit}` |
| GET | `/opportunities/{id}` | One opportunity |
| PATCH | `/opportunities/{id}` | Partial update (required fields can't be cleared) |
| DELETE | `/opportunities/{id}` | Delete it and its dependent records; returns counts |
| GET | `/analyses`, `/analyses/{id}` | Stored analysis results (`?opportunity_id=` filter). No POST: results are written by the ML phase |
| GET / DELETE | `/reports`, `/reports/{id}` | Saved reports |
| GET / DELETE | `/documents`, `/documents/{id}` | Uploaded-document metadata (`?opportunity_id=` filter) |

Errors are always `{"detail": "..."}`: **401** not signed in, **404** missing or someone else's record, **409** duplicate, **422** invalid input or malformed ID, **503** database not configured or unreachable.

### Database health endpoint

`GET /health/db` (no authentication) always answers 200 with one of:

```json
{"status": "connected", "database": "scamshield_ai", "latency_ms": 23.4,
 "collections_ready": true, "missing_collections": [], "checked_at": "2026-12-11T09:30:00Z"}
{"status": "not_configured", "detail": "MONGODB_URI is not set. ...", "checked_at": "..."}
{"status": "error", "detail": "Could not reach MongoDB. Check network access (IP allowlist) in Atlas.", "checked_at": "..."}
```

`GET /health` is unchanged and does not contact the database.

### Database tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest -v                 # mocked tests (in-memory mongomock); live tests are skipped
```

**Live tests** (optional) run against a real cluster in a throw-away database named `scamshield_test_<random>`, which is dropped afterwards. They never use `DATABASE_NAME`, so real student data is not touched:

```bash
# macOS/Linux
MONGODB_TEST_URI="mongodb+srv://user:pass@cluster0.xxxxx.mongodb.net/" python -m pytest -m live -v
# Windows PowerShell
$env:MONGODB_TEST_URI="mongodb+srv://..."; python -m pytest -m live -v
```

## Running the backend

```bash
cd backend
python -m venv venv
# Windows:       venv\Scripts\activate
# macOS/Linux:   source venv/bin/activate
pip install -r requirements.txt        # or requirements-dev.txt to also get the test tools
uvicorn main:app --reload --port 8000
```

- API root: http://localhost:8000/
- Health check: http://localhost:8000/health
- Database check: http://localhost:8000/health/db
- Interactive docs: http://localhost:8000/docs

`/health` confirms the server process is running and does not contact the database. `/health/db` pings MongoDB and returns `connected`, `not_configured` or `error` with a reason (see *Database health endpoint*).

## Running the frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # production build into frontend/dist
npm run preview    # serve the production build
```

The header shows **Server online** when the backend's `/health` endpoint responds.

## Current status

- **Phase 1 – Project Foundation:** complete.
- **Phase 2 – Complete Frontend UI:** complete. All nine pages are built and responsive. Dashboard, history and saved reports use clearly labelled demonstration data, and the results page uses an illustrative sample.
- **Phase 3 – Student Authentication:** implemented (register, login, JWT, protected routes, real profile). Automated tests pass against an in-memory database. **Live MongoDB Atlas testing is pending** because no credentials were available. No ML prediction is implemented yet.
- **Phase 4 – MongoDB Database Integration:** implemented (five collections, indexes, service layer with ownership checks, opportunities API, `/health/db` details). Tests are written for mocked and live databases; see `docs/development-progress.md` for which were executed. **Live MongoDB Atlas testing is still pending.**
- **Phase 5 – Dataset Collection and Preprocessing:** complete. Collected canonical EMSCAD dataset (`17,880` raw records, CC0), excluded duplicate mirrors/synthetic datasets, standardized into Unified Job & Internship Schema (`15,528` cleaned records: `14,864` legitimate, `664` fraudulent; `15,001` Job, `527` Internship; Hackathons excluded), generated validation/statistics reports + 4 Matplotlib charts in `ml/reports/`, and produced a leakage-free 80:20 group-stratified split (`12,422` train / `3,106` test). 19/19 ML pipeline tests pass.

See `docs/development-progress.md` for test results and known issues.

## Development phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Project foundation and initial setup | Complete |
| 2 | Complete frontend UI | Complete |
| 3 | Student registration and login, JWT, bcrypt, protected routes | Complete (live Atlas test pending) |
| 4 | Complete MongoDB database integration (collections, indexes, service layer, `/health/db`) | Complete (live Atlas test pending) |
| 5 | Dataset collection and preprocessing (Job & Internship scope; EMSCAD, cleaning, validation, statistics, 80:20 split) | Complete |
| 6 | ML model training and evaluation (TF-IDF + Logistic Regression vs Linear SVM) | Pending |
| 7 | Core AI analysis and risk scoring API | Pending |
| 8 | Evidence-based explanations and opportunity verification engine | Pending |
| 9 | Screenshot and PDF analysis using OCR | Pending |
| 10 | Tamil and English voice assistant | Pending |
| 11 | Analysis history and saved reports | Pending |
| 12 | Frontend-backend integration and complete testing | Pending |
| 13 | Deployment (Vercel, Render, Atlas) and hackathon presentation | Pending |
