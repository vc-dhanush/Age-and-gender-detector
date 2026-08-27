from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient

from app.detector import AgeGenderDetector
from app.main import app

SAMPLE_IMAGE = Path(__file__).resolve().parent.parent / "sample_images" / "face.jpg"


@pytest.fixture(scope="module")
def detector() -> AgeGenderDetector:
    return AgeGenderDetector()


def test_detector_finds_face(detector: AgeGenderDetector) -> None:
    image_bytes = SAMPLE_IMAGE.read_bytes()
    faces = detector.detect(image_bytes)

    assert len(faces) >= 1
    face = faces[0]
    assert face.age.startswith("(")
    assert face.gender in {"Male", "Female"}
    assert 0 <= face.confidence <= 1


def test_detect_endpoint() -> None:
    import asyncio

    async def run() -> None:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/detect",
                files={"image": ("face.jpg", SAMPLE_IMAGE.read_bytes(), "image/jpeg")},
            )
        assert response.status_code == 200
        payload = response.json()
        assert payload["face_count"] >= 1
        assert payload["faces"][0]["gender"] in {"Male", "Female"}

    asyncio.run(run())


def test_health_endpoint() -> None:
    import asyncio

    async def run() -> None:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    asyncio.run(run())
