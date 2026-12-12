# ScamShield AI – System Architecture

## 1. High-Level Architecture

```
+-------------------------------------------------------------------+
|                        React + Vite Frontend                      |
|  Landing | Register | Login | Dashboard | Analyze | Results       |
|  History | Saved Reports | Profile | Settings                     |
|  Web Speech API (EN/TA) + SpeechSynthesis + Axios JWT Client      |
+---------------------------------+---------------------------------+
                                  | HTTPS / JSON + Multipart
                                  v
+-------------------------------------------------------------------+
|                        FastAPI Backend                            |
|  - Auth (/auth/*)               - Analysis (/analyze, /url, /up)  |
|  - History & Dashboard          - Reports (/reports/*)            |
|  - Profile (/profile/*)         - Adaption (/ml/adaption/*)       |
|  - Rate Limiter Middleware      - SSRF URL Validator              |
+----------------+--------------------------------+-----------------+
                 |                                |
                 v                                v
+--------------------------------+   +------------------------------+
|   Hybrid Fraud & ML Engine     |   |   MongoDB Atlas (PyMongo)    |
|  - Startup-loaded Linear SVM   |   |  - users                     |
|    (ml/saved_models/best_model)|   |  - opportunities             |
|  - Deterministic Rules         |   |  - analysis_results          |
|  - Company/Recruiter/URL Check |   |  - saved_reports             |
|  - PyMuPDF + Tesseract OCR     |   |  - uploaded_documents        |
+--------------------------------+   +------------------------------+
```

## 2. Core Data Flow
1. **Authentication:** Students register (`/auth/register`) and log in (`/auth/login`). FastAPI hashes passwords with `bcrypt` and issues HS256 JWT tokens.
2. **Submission:** From `Analyze.jsx`, students submit job/internship text, URLs, or PDF/image files with optional company/recruiter details.
3. **Extraction & Validation:**
   - URLs pass `validate_public_url()` (blocks private/loopback/link-local IPs) before `httpx` + `BeautifulSoup` text extraction.
   - Uploads pass extension, MIME, 5 MB size, and magic-byte validation; `PyMuPDF` extracts embedded PDF text and `pytesseract` handles OCR when Tesseract is installed.
4. **Hybrid Inference:** `ml_manager.predict()` runs the startup-loaded TF-IDF + Linear SVM pipeline, extracts top contributing model features, and combines them with `fraud_engine.analyze_signals()` and company/recruiter verification.
5. **Persistence & Reporting:** Results are persisted to `opportunities` and `analysis_results` scoped by `user_id`, aggregated in `GET /dashboard`, listed in `GET /history`, and bookmarkable via `POST /reports`.
