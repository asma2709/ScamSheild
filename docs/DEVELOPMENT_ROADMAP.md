# ScamShield AI – Development Roadmap

## Completed Phases
- **Phases 1–4:** Project setup, React UI shell, JWT + bcrypt authentication, MongoDB Atlas schema & user-scoped repositories.
- **Phase 5–6:** EMSCAD dataset cleaning, train/test split (`12,422` train / `3,106` test), and deterministic train-only feature enrichment (`train_enriched.csv`).
- **Phase 7–8:** 5-fold `StratifiedGroupKFold` CV comparing Logistic Regression and Linear SVM, final holdout evaluation on `test.csv`, and Adaption AutoScientist run orchestration.
- **Phase 9–10:** Full-stack integration of startup-loaded ML inference, hybrid verification engine, SSRF-safe URL analysis, PyMuPDF/Tesseract upload pipeline, rate limiting, live frontend wiring, and automated integration tests.

## Current & Future Enhancements
1. **Production OCR Runtime:** Install `tesseract-ocr` in the Render Docker/build environment so scanned image screenshots extract text automatically without manual paste.
2. **Internship Fraud Dataset Expansion:** Collect verified real-world student internship scam samples (with provenance) to address the 9-sample training scarcity in EMSCAD.
3. **Adaption LoRA Serving (Optional):** If GPU hosting (e.g., vLLM/TGI) becomes available for the Mixtral-8x7B LoRA checkpoint, benchmark it against `best_model.joblib` on `test.csv` using `ml/evaluate_adaption.py` before considering promotion.
4. **Live Cloud Deployment:** Deploy `frontend/` to Vercel and `backend/` + `ml/` to Render with Atlas network access and production CORS.
