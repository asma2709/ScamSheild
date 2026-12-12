# ScamShield AI – API Documentation

**Base URL (local):** `http://127.0.0.1:8000`  
**Interactive OpenAPI Docs:** `http://127.0.0.1:8000/docs`

All endpoints except `/`, `/health`, `/health/db`, `/auth/register`, and `/auth/login` require `Authorization: Bearer <access_token>`.

## 1. Health
- `GET /` – Service metadata
- `GET /health` – Liveness check (no DB call)
- `GET /health/db` – MongoDB Atlas ping and database status

## 2. Authentication (`/auth`)
- `POST /auth/register` – Register a student account (`full_name`, `email`, `password`, `confirm_password`)
- `POST /auth/login` – Authenticate and receive HS256 JWT `access_token`
- `GET /auth/me` – Return authenticated student profile
- `POST /auth/logout` – Stateless logout confirmation

## 3. Analysis (`/analyze`)
- `POST /analyze` – Analyze job/internship text (`opportunity_type`, `title`, `company_name`, `recruiter_name`, `recruiter_email`, `description`, `application_url`)
- `POST /analyze/url` – SSRF-checked URL inspection (`opportunity_type`, `url`, optional `title`, `company_name`, `recruiter_name`, `recruiter_email`, `description`)
- `POST /analyze/upload` – Multipart upload (`file`: PNG/JPG/WebP/PDF <= 5 MB, `opportunity_type`, `extract_only`, `extracted_text`)

## 4. History & Dashboard
- `GET /history` – Paginated analysis history (`q`, `opportunity_type`, `risk_level`, `sort`, `skip`, `limit`)
- `GET /history/{id}` – Detailed analysis report with highlighted segments, verification summary, and top ML features
- `DELETE /history/{id}` – Delete analysis result and linked saved reports
- `GET /dashboard` – Aggregated user statistics (`total_analyses`, `safe_opportunities`, `suspicious_opportunities`, `saved_reports`, `risk_distribution`, `category_breakdown`, `recent_analyses`)

## 5. Saved Reports (`/reports`)
- `POST /reports` – Bookmark an analysis (`analysis_id`, optional `title`, `notes`)
- `GET /reports` – List saved reports enriched with risk scores
- `GET /reports/{id}` – Get single saved report
- `DELETE /reports/{id}` – Remove saved report

## 6. Profile (`/profile`)
- `GET /profile` – Get profile & preferences
- `PUT /profile` – Update academic details, language (`en`/`ta`), and preferences
- `POST /profile/change-password` – Verify current password and update bcrypt hash
- `DELETE /profile` – Permanently delete user account and all owned records (`confirm_text: "DELETE"`)

## 7. Adaption AutoScientist (`/ml/adaption`)
- `POST /ml/adaption/train` – Start AutoScientist run
- `GET /ml/adaption/status/{run_id}` – Poll run status
- `GET /ml/adaption/model/{run_id}` – Download trained artifact archive
