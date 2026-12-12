# ScamShield AI – Deployment Guide

See also `deployment/render.yaml`, `backend/.python-version`, and `frontend/vercel.json`.

## 1. MongoDB Atlas
1. Create an Atlas cluster and database user.
2. Allow network access from Render outbound IPs (or `0.0.0.0/0` for initial testing).
3. Copy the SRV connection string into `MONGODB_URI`.

## 2. Backend on Render
- **Root Directory:** `.` (repo root, so `backend/` and `ml/saved_models/best_model.joblib` are both available).
- **Python Version:** `3.12.8` (pinned via `backend/.python-version` and `deployment/render.yaml` to avoid Python 3.14 `pydantic-core` Rust build issues).
- **Build Command:** `pip install -r backend/requirements.txt`
- **Start Command:** `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/health`
- **Environment Variables:** `MONGODB_URI`, `DATABASE_NAME=scamshield_ai`, `JWT_SECRET` (32+ chars), `JWT_ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=60`, `FRONTEND_URL=https://<your-vercel-app>.vercel.app`, `ENVIRONMENT=production`.

## 3. Frontend on Vercel
- **Root Directory:** `frontend`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** `frontend/vercel.json` rewrites all routes to `/index.html`.
- **Environment Variable:** `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`
