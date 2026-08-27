from __future__ import annotations

import os

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from backend.config import get_allowed_origins
from backend.pipeline import AnalysisError, analyze_image

app = FastAPI(title="Microscopy Cell Analysis API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "mode": "live"}


@app.post("/api/analyze")
async def analyze(image: UploadFile = File(...)) -> JSONResponse:
    try:
        image_bytes = await image.read()
        result = analyze_image(image_bytes, image.content_type, use_cellpose=True)
        return JSONResponse(result)
    except AnalysisError as exc:
        status_codes = {
            "invalid_image": 400,
            "unsupported_format": 415,
            "empty_segmentation": 422,
            "analysis_failed": 500,
            "timeout": 504,
        }
        return JSONResponse(
            status_code=status_codes.get(exc.code, 500),
            content={"error": exc.code, "message": exc.message},
        )
    except Exception:  # pragma: no cover
        return JSONResponse(
            status_code=500,
            content={
                "error": "server_error",
                "message": "Unexpected server error during analysis.",
            },
        )


@app.post("/api/analyze/csv")
async def analyze_csv(image: UploadFile = File(...)) -> PlainTextResponse:
    try:
        image_bytes = await image.read()
        result = analyze_image(image_bytes, image.content_type, use_cellpose=True)
        return PlainTextResponse(result["csv"], media_type="text/csv")
    except AnalysisError as exc:
        raise HTTPException(status_code=400, detail=exc.message) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
