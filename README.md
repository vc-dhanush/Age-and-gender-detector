# Microscopy Cell Analysis

Brightfield microscopy cell analysis pipeline with a React/Vite frontend and FastAPI backend.

## Architecture

- **Frontend (Vercel):** React + Vite + JavaScript
- **Backend (separate Python host):** FastAPI + OpenCV + scikit-image + Cellpose + PyTorch

The Vercel frontend works in **Demo Mode** without the backend using bundled sample assets and precomputed measurements.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Environment variables:

```bash
VITE_API_URL=http://localhost:8000
VITE_DEMO_MODE=false
```

Production defaults in `frontend/.env.production`:

```bash
VITE_DEMO_MODE=true
```

Set `VITE_API_URL` in Vercel project settings when a live backend is available.

## Backend

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

Backend runs at `http://localhost:8000`.

Configure allowed frontend origins:

```bash
ALLOWED_ORIGINS=http://localhost:5173,https://your-vercel-app.vercel.app
```

## Demo assets

Regenerate bundled demo assets:

```bash
python3 scripts/generate_demo_assets.py
```

## Tests

```bash
python3 -m pytest backend/tests -q
cd frontend && npm run build
```
