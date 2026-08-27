from __future__ import annotations

import io

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.pipeline import AnalysisError, analyze_image, validate_image_bytes


@pytest.fixture
def sample_png_bytes() -> bytes:
    image = np.full((200, 200, 3), 230, dtype=np.uint8)
    cv2.circle(image, (100, 100), 35, (160, 160, 160), -1)
    success, encoded = cv2.imencode(".png", image)
    assert success
    return encoded.tobytes()


def test_validate_image_bytes_rejects_empty() -> None:
    with pytest.raises(AnalysisError) as exc:
        validate_image_bytes(b"", "image/png")
    assert exc.value.code == "invalid_image"


def test_analyze_image_returns_measurements(sample_png_bytes: bytes) -> None:
    result = analyze_image(sample_png_bytes, "image/png", use_cellpose=False)
    assert result["cell_count"] >= 1
    assert "csv" in result
    assert set(result["images"]) == {
        "original",
        "preprocessed",
        "mask",
        "overlay",
        "labels",
    }


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze_endpoint(sample_png_bytes: bytes) -> None:
    client = TestClient(app)
    response = client.post(
        "/api/analyze",
        files={"image": ("sample.png", io.BytesIO(sample_png_bytes), "image/png")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["cell_count"] >= 1
