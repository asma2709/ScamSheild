# ScamShield AI – Architecture

## Overview

```
 Browser (React + Vite, Vercel)
        │  HTTPS / JSON via Axios
        ▼
 FastAPI backend (Render)
   ├── routes/      HTTP endpoints
   ├── schemas/     Pydantic request/response models
   ├── services/    business logic + user-owned repositories (all DB queries live here)
   ├── database/    shared PyMongo client, collection names, index setup
   └── ML model     loaded from ml/saved_models (joblib)
        │
        ▼
 MongoDB Atlas  (users, opportunities, analysis_results, saved_reports, uploaded_documents)
```

## Responsibilities

- **frontend/** renders the UI, handles routing (React Router), calls the API through one Axios instance (`src/services/api.js`), and will use the Web Speech and SpeechSynthesis APIs for voice.
- **backend/** is the only server. It validates input with Pydantic, handles authentication (JWT + bcrypt, auth phase), runs ML inference, OCR and verification checks, and stores data in MongoDB.
- **ml/** holds the Phase 5 dataset preparation pipeline (`preprocessing.py`, `validate_dataset.py`, `dataset_statistics.py`, `split_dataset.py`, `run_pipeline.py`) and offline training code for Phase 6 (`train.py` will produce a TF-IDF + classifier pipeline saved with joblib). Dataset and ML classification scope covers **Job** and **Internship** opportunities only (Hackathons excluded; see `ml/datasets/DATASET_SCHEMA.md` and `ml/datasets/dataset_sources.md`).

## Backend conventions

- Settings are read once from environment variables in `app/config.py` (`get_settings()`).
- The MongoDB client is created lazily in `app/database/mongodb.py` and shared by the whole process. A connection is reported as `connected` only after a successful `ping`.
- Start-up (`init_database()` in the FastAPI lifespan) validates settings, pings, and creates missing collections and indexes idempotently; it never raises. Shutdown closes the client.
- Layering (Phase 4): route → service (`app/services/*_service.py`) → `UserOwnedRepository` → PyMongo. Routes contain no queries. The repository filters every read/update/delete on `_id` **and** `user_id`, so cross-student access returns 404.
- Service errors (`app/services/exceptions.py`) are turned into JSON by handlers in `main.py`: invalid ID 422, not found 404, duplicate 409. Any `PyMongoError` becomes 503 with a generic message.
- Collection names and index definitions live only in `app/database/collections.py`.
- Each feature gets its own router in `app/routes/` and is registered in `main.py`.
- CORS allows `FRONTEND_URL` (comma-separated) plus the local Vite origins.

## Current endpoints (Phases 1, 3 and 4)

| Method | Path | Description |
|---|---|---|
| GET | `/` | API name, version and message |
| GET | `/health` | Confirms the backend is running (no DB call) |
| GET | `/health/db` | Pings MongoDB; returns `connected`, `not_configured` or `error` |
| POST | `/auth/register` | Create a student account (bcrypt-hashed password) |
| POST | `/auth/login` | Verify credentials, return a JWT and basic student info |
| GET | `/auth/me` | Current student (requires Bearer JWT) |
| POST | `/auth/logout` | Verifies the token and confirms; the client discards it |
| POST / GET | `/opportunities` | Save / list the student's opportunities (Bearer) |
| GET / PATCH / DELETE | `/opportunities/{id}` | Read / update / delete one (Bearer; delete cascades) |
| GET | `/analyses`, `/analyses/{id}` | Stored analysis results (Bearer; read-only until the ML phase) |
| GET / DELETE | `/reports`, `/reports/{id}` | Saved reports (Bearer) |
| GET / DELETE | `/documents`, `/documents/{id}` | Uploaded-document metadata (Bearer) |

## Collections (Phase 4)

| Collection | Key fields | Indexes |
|---|---|---|
| `users` | full_name, email, hashed_password, preferred_language, created_at, updated_at | `uniq_email` (unique) |
| `opportunities` | user_id, opportunity_type (Job/Internship/Hackathon), opportunity_title, company_name, description, application_url, recruiter_email, source_type, fingerprint, submitted_at, created_at, updated_at | `user_id_created_at`, `uniq_user_opportunity_fingerprint` (unique) |
| `analysis_results` | user_id, opportunity_id, risk_score, risk_level, prediction, suspicious_indicators, explanation, model_version, analyzed_at | `user_id_analyzed_at`, `opportunity_id` |
| `saved_reports` | user_id, analysis_id, report_title, report_data, created_at, updated_at | `user_id_created_at`, `uniq_user_analysis_report` (unique) |
| `uploaded_documents` | user_id, opportunity_id, file_name, file_type, file_size, storage_path, uploaded_at (metadata only) | `user_id_uploaded_at`, `opportunity_id` |

References are ObjectIds and are checked for ownership before a dependent record is written (an analysis must point at the student's own opportunity, a report at their own analysis). Full field rules are in the README.

## Frontend structure (Phase 2)

- **Layouts:** `MainLayout` (navbar + footer, handles `/#section` scrolling), `AuthLayout` (split brand panel + form), `DashboardLayout` (sidebar + top bar; sidebar becomes a drawer below 1024 px).
- **Routing:** `App.jsx`. App pages are lazy-loaded with `React.lazy` so Recharts is only downloaded on the dashboard. Private routes sit behind `ProtectedRoute`; `/login` and `/register` behind `PublicOnlyRoute` (`components/RouteGuards.jsx`).
- **Auth:** `context/AuthContext.jsx` holds the student and session state; `services/tokenStorage.js` stores the JWT; `services/api.js` attaches it to requests and ends the session on a 401.
- **Context:** `ToastContext` shows notices, including the standard "isn’t connected yet" message (`notConnected()`). `PreferencesContext` stores the preferred language in `localStorage` (key `scamshield.language`).
- **Data:** `utils/sampleData.js` holds all demonstration data. Pages that use it show a `SampleDataNotice`. When the API is connected, replace imports from `sampleData.js` with calls in `services/`.
- **Validation:** `utils/validation.js` (register, login, URL, password strength).
- **Icons:** `components/ui/Icon.jsx`, an inline SVG set, so no icon library is needed.
- **Deployment:** `frontend/vercel.json` rewrites all paths to `index.html` so deep links work on Vercel.

## Frontend design tokens

Dark navy theme defined with `@theme` in `src/index.css`: base `#0A1430`, surface `#0F1C3D`, raised `#15264F`, borders `#22365F`/`#2F4A7D`, text `#E7EDF8`/`#9AA9C7`. Cyan `#22D3EE` marks actions; violet `#8B7CF6` marks AI/model and sample-data elements. Risk colours: high `#F2596B`, medium `#F5B54A`, low `#34C98A`. Display type is Bricolage Grotesque; body type is Atkinson Hyperlegible for readability.
