# Age and Gender Detector

Detect age range and gender from face photos using OpenCV DNN models and a FastAPI web interface.

## Quick start

```bash
./scripts/install.sh
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://localhost:8000`, upload a photo with a visible face, and view predictions.

## API

- `GET /health` — health check
- `POST /api/detect` — multipart image upload; returns detected faces with age range and gender

## Tests

```bash
python3 -m pytest tests/ -q
```

## Project layout

- `app/` — FastAPI application and detector logic
- `models/` — downloaded OpenCV age/gender model weights (created by install)
- `scripts/` — environment install and model download helpers
- `static/` — web UI
- `tests/` — automated tests
