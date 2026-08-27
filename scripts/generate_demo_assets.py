#!/usr/bin/env python3
"""Generate bundled demo assets with deterministic precomputed analysis."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.pipeline import (  # noqa: E402
    analyze_image,
    encode_image,
    measurements_to_csv,
    preprocess_image,
    render_label_image,
    render_overlay,
    segment_with_watershed,
    postprocess_labels,
    extract_measurements,
)


def create_sample_image(path: Path) -> None:
    image = np.full((480, 640, 3), 235, dtype=np.uint8)
    centers = [
        (120, 120, 34),
        (260, 140, 30),
        (420, 160, 36),
        (180, 300, 32),
        (340, 320, 35),
        (500, 280, 31),
        (90, 380, 29),
        (250, 420, 33),
    ]
    for x, y, radius in centers:
        cv2.circle(image, (x, y), radius, (180, 180, 180), -1)
        cv2.circle(image, (x, y), radius, (120, 120, 120), 2)
        cv2.circle(image, (x - 8, y - 8), max(radius // 4, 4), (90, 90, 90), -1)
    cv2.imwrite(str(path), image)


def build_demo_assets(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    sample_path = output_dir / "original.png"
    create_sample_image(sample_path)

    image_bytes = sample_path.read_bytes()
    original = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    preprocessed = preprocess_image(original)
    labels = postprocess_labels(segment_with_watershed(preprocessed))
    measurements = extract_measurements(preprocessed, labels)
    overlay = render_overlay(preprocessed, labels)
    label_image = render_label_image(labels)
    mask = (labels > 0).astype(np.uint8) * 255

    cv2.imwrite(str(output_dir / "preprocessed.png"), preprocessed)
    cv2.imwrite(str(output_dir / "mask.png"), mask)
    cv2.imwrite(str(output_dir / "overlay.png"), overlay)
    cv2.imwrite(str(output_dir / "labels.png"), label_image)

    payload = {
        "cell_count": len(measurements),
        "measurements": [
            {
                "label": item.label,
                "area": round(item.area, 3),
                "perimeter": round(item.perimeter, 3),
                "circularity": round(item.circularity, 3),
                "mean_intensity": round(item.mean_intensity, 3),
                "centroid_x": round(item.centroid_x, 3),
                "centroid_y": round(item.centroid_y, 3),
            }
            for item in measurements
        ],
        "images": {
            "original": encode_image(original),
            "preprocessed": encode_image(preprocessed),
            "mask": encode_image(cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)),
            "overlay": encode_image(overlay),
            "labels": encode_image(label_image),
        },
        "csv": measurements_to_csv(measurements),
    }

    (output_dir / "results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (output_dir / "measurements.csv").write_text(payload["csv"], encoding="utf-8")
    print(f"Demo assets written to {output_dir} ({payload['cell_count']} cells)")


if __name__ == "__main__":
    build_demo_assets(ROOT / "frontend" / "public" / "demo" / "sample")
