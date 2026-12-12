# ScamShield AI – Setup & Deployment Guide

## 1. Local Development Setup

### Prerequisites
- Python 3.12 or 3.13
- Node.js 18+ and npm
- MongoDB Atlas cluster (or local MongoDB URI)
- Optional: Tesseract OCR (`tesseract` in PATH) for scanned image OCR

### Backend (`ScamShield/backend`)
1. Copy `backend/.env.example` to `backend/.env` and configure:
   - `MONGODB_URI`
   - `DATABASE_NAME=scamshield_ai`
   - `JWT_SECRET` (32+ random characters)
   - `FRONTEND_URL=http://localhost:5173`
   - Optional: `ADAPTION_API_KEY`, `ADAPTION_MODEL_NAME`, `ADAPTION_API_BASE_URL`, `ADAPTION_DATASET_ID`
2. Activate `.venv` and install dependencies:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```
3. Run the FastAPI server from `ScamShield/backend`:
   ```powershell
   ..\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
   ```

### Frontend (`ScamShield/frontend`)
1. Copy `frontend/.env.example` to `frontend/.env.local` (defaults to `http://localhost:8000`).
2. Install dependencies & run Vite:
   ```powershell
   npm install
   npm run dev -- --port 5173
   ```

---

## 2. Production Deployment

### Backend on Render
- **Root Directory:** `backend` (Wait: if deploying `ml/` alongside `backend/`, set Root Directory to the repo root or ensure `ml/saved_models/best_model.joblib`, `ml/predict.py`, `ml/prepare_training_data.py`, `ml/preprocessing.py`, `ml/train.py` are accessible! Recommended: Root Directory `.` with Build Command `pip install -r backend/requirements.txt` and Start Command `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`).
- **Python Version:** Pinned via `backend/.python-version` (`3.12.8`) so `pydantic-core` and `scikit-learn` install from prebuilt wheels instead of compiling Rust/C++ on Python 3.14.
- **Environment Variables:**
  - `MONGODB_URI`
  - `DATABASE_NAME=scamshield_ai`
  - `JWT_SECRET`
  - `FRONTEND_URL=https://<your-vercel-app>.vercel.app`
  - `ENVIRONMENT=production`

### Frontend on Vercel
- **Root Directory:** `frontend`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** Configured in `frontend/vercel.json`
- **Environment Variable:** `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`

---

## 3. ML & OCR Notes
- **Baseline ML Model:** `ml/saved_models/best_model.joblib` (TF-IDF + Linear SVM) is loaded once at FastAPI startup (`lifespan`) and paired with deterministic verification checks in `backend/app/services/fraud_engine.py`.
- **Adaption AutoScientist:** Configured endpoints (`/ml/adaption/*`) manage AutoScientist runs. Note that AutoScientist outputs a downloadable LoRA checkpoint archive rather than an API-hosted inference model, so production inference continues to use the verified Linear SVM baseline.
- **PDF & Image OCR:** Digital PDFs extract embedded text via `PyMuPDF`. Image OCR uses `pytesseract` when the `tesseract` binary is installed on the host; otherwise users can review/paste text manually in the UI.
