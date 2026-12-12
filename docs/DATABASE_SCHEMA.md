# ScamShield AI – MongoDB Database Schema

Database Name: `scamshield_ai` (configured via `DATABASE_NAME` in `backend/.env`).  
All collection names and indexes are defined in `backend/app/database/collections.py` and created idempotently by `ensure_indexes()` on startup.

## Collections & Indexes

1. **`users`**
   - Fields: `_id`, `full_name`, `email`, `hashed_password` (bcrypt), `preferred_language` (`en`/`ta`), `institution`, `course`, `year_of_study`, `preferences`, `created_at`, `updated_at`
   - Unique Index: `uniq_email` on `(email: 1)`

2. **`opportunities`**
   - Fields: `_id`, `user_id`, `opportunity_type`, `opportunity_title`, `company_name`, `application_url`, `description`, `source_channel`, `fingerprint` (SHA-256), `submitted_at`, `created_at`, `updated_at`
   - Indexes: `user_id_created_at` on `(user_id: 1, created_at: -1)`; `uniq_user_opportunity_fingerprint` (unique) on `(user_id: 1, fingerprint: 1)`

3. **`analysis_results`**
   - Fields: `_id`, `user_id`, `opportunity_id`, `opportunity_type`, `title`, `source_channel`, `analyzed_text`, `prediction`, `risk_score`, `risk_level`, `confidence`, `ml_prediction`, `ml_fraud_probability`, `ml_decision_score`, `ml_risk_score`, `rule_risk_score`, `model_version`, `model_provider`, `suspicious_indicators`, `highlighted_segments`, `verification_checks`, `verification_summary`, `top_ml_features`, `evidence`, `explanation`, `next_steps`, `analyzed_at`, `created_at`, `updated_at`
   - Indexes: `user_id_analyzed_at` on `(user_id: 1, analyzed_at: -1)`; `opportunity_id` on `(opportunity_id: 1)`

4. **`saved_reports`**
   - Fields: `_id`, `user_id`, `analysis_id`, `title`, `notes`, `created_at`, `updated_at`
   - Indexes: `user_id_created_at` on `(user_id: 1, created_at: -1)`; `uniq_user_analysis_report` (unique) on `(user_id: 1, analysis_id: 1)`

5. **`uploaded_documents`**
   - Fields: `_id`, `user_id`, `opportunity_id`, `filename`, `content_type`, `size_bytes`, `extracted_text`, `ocr_status`, `uploaded_at`, `created_at`, `updated_at`
   - Indexes: `user_id_uploaded_at` on `(user_id: 1, uploaded_at: -1)`; `opportunity_id` on `(opportunity_id: 1)`
