from __future__ import annotations

import base64
import csv
import io
from dataclasses import asdict, dataclass
from typing import Any

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt
from skimage import measure, morphology
from skimage.segmentation import watershed
from skimage.feature import peak_local_max

try:
    from cellpose import models as cellpose_models
except ImportError:  # pragma: no cover
    cellpose_models = None


SUPPORTED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/tif",
    "image/tiff",
    "image/bmp",
}


@dataclass
class CellMeasurement:
    label: int
    area: float
    perimeter: float
    circularity: float
    mean_intensity: float
    centroid_x: float
    centroid_y: float


class AnalysisError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def validate_image_bytes(image_bytes: bytes, content_type: str | None) -> np.ndarray:
    if not image_bytes:
        raise AnalysisError("invalid_image", "Uploaded file is empty.")

    if content_type and content_type not in SUPPORTED_CONTENT_TYPES:
        raise AnalysisError(
            "unsupported_format",
            f"Unsupported image format: {content_type}. Use PNG, JPEG, or TIFF.",
        )

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is None:
        raise AnalysisError(
            "unsupported_format",
            "Could not decode image. Upload a valid PNG, JPEG, or TIFF file.",
        )
    return image


def correct_illumination(gray: np.ndarray) -> np.ndarray:
    background = cv2.GaussianBlur(gray, (0, 0), sigmaX=25, sigmaY=25)
    corrected = cv2.divide(gray, background, scale=128)
    return np.clip(corrected, 0, 255).astype(np.uint8)


def denoise_image(gray: np.ndarray) -> np.ndarray:
    return cv2.fastNlMeansDenoising(gray, None, h=10, templateWindowSize=7, searchWindowSize=21)


def preprocess_image(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    corrected = correct_illumination(gray)
    denoised = denoise_image(corrected)
    return cv2.cvtColor(denoised, cv2.COLOR_GRAY2BGR)


def segment_with_cellpose(image: np.ndarray) -> np.ndarray:
    if cellpose_models is None:
        raise AnalysisError(
            "analysis_failed",
            "Cellpose is not installed on this backend server.",
        )

    model = cellpose_models.Cellpose(gpu=False, model_type="cyto")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    masks, _, _, _ = model.eval(gray, diameter=None, channels=[0, 0])
    return masks.astype(np.int32)


def segment_with_watershed(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    binary = morphology.remove_small_objects(binary.astype(bool), min_size=64)
    distance = distance_transform_edt(binary)
    coords = peak_local_max(distance, min_distance=12, labels=binary)
    markers = np.zeros_like(distance, dtype=np.int32)
    for index, (row, col) in enumerate(coords, start=1):
        markers[row, col] = index
    if markers.max() == 0:
        return np.zeros_like(gray, dtype=np.int32)
    labels = watershed(-distance, markers, mask=binary)
    return labels.astype(np.int32)


def postprocess_labels(labels: np.ndarray, min_area: int = 80) -> np.ndarray:
    cleaned = morphology.remove_small_objects(labels > 0, min_size=min_area)
    relabeled = measure.label(cleaned, background=0)
    return relabeled.astype(np.int32)


def extract_measurements(image: np.ndarray, labels: np.ndarray) -> list[CellMeasurement]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    regions = measure.regionprops(labels, intensity_image=gray)
    measurements: list[CellMeasurement] = []

    for region in regions:
        if region.area <= 0:
            continue
        perimeter = max(float(region.perimeter), 1.0)
        circularity = float((4.0 * np.pi * region.area) / (perimeter ** 2))
        centroid_y, centroid_x = region.centroid
        measurements.append(
            CellMeasurement(
                label=int(region.label),
                area=float(region.area),
                perimeter=perimeter,
                circularity=circularity,
                mean_intensity=float(region.mean_intensity),
                centroid_x=float(centroid_x),
                centroid_y=float(centroid_y),
            )
        )

    return sorted(measurements, key=lambda item: item.label)


def render_overlay(image: np.ndarray, labels: np.ndarray) -> np.ndarray:
    overlay = image.copy()
    rng = np.random.default_rng(42)
    for label in np.unique(labels):
        if label == 0:
            continue
        color = rng.integers(40, 255, size=3, dtype=np.uint8).tolist()
        overlay[labels == label] = (
            0.55 * overlay[labels == label] + 0.45 * np.array(color, dtype=np.float32)
        ).astype(np.uint8)
    return overlay


def render_label_image(labels: np.ndarray) -> np.ndarray:
    colored = cv2.applyColorMap(
        (labels % 256).astype(np.uint8),
        cv2.COLORMAP_TURBO,
    )
    colored[labels == 0] = 0
    return colored


def encode_image(image: np.ndarray) -> str:
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise AnalysisError("analysis_failed", "Failed to encode analysis image.")
    return base64.b64encode(encoded.tobytes()).decode("ascii")


def measurements_to_csv(measurements: list[CellMeasurement]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "label",
            "area",
            "perimeter",
            "circularity",
            "mean_intensity",
            "centroid_x",
            "centroid_y",
        ],
    )
    writer.writeheader()
    for measurement in measurements:
        writer.writerow(asdict(measurement))
    return buffer.getvalue()


def analyze_image(
    image_bytes: bytes,
    content_type: str | None,
    use_cellpose: bool = True,
) -> dict[str, Any]:
    original = validate_image_bytes(image_bytes, content_type)
    preprocessed = preprocess_image(original)

    labels = None
    if use_cellpose and cellpose_models is not None:
        try:
            labels = segment_with_cellpose(preprocessed)
        except Exception:
            labels = None

    if labels is None:
        labels = segment_with_watershed(preprocessed)

    labels = postprocess_labels(labels)
    measurements = extract_measurements(preprocessed, labels)

    if not measurements:
        raise AnalysisError(
            "empty_segmentation",
            "No cells were detected after segmentation. Try a clearer microscopy image.",
        )

    overlay = render_overlay(preprocessed, labels)
    label_image = render_label_image(labels)
    mask = (labels > 0).astype(np.uint8) * 255

    return {
        "cell_count": len(measurements),
        "measurements": [asdict(item) for item in measurements],
        "images": {
            "original": encode_image(original),
            "preprocessed": encode_image(preprocessed),
            "mask": encode_image(cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)),
            "overlay": encode_image(overlay),
            "labels": encode_image(label_image),
        },
        "csv": measurements_to_csv(measurements),
    }
