from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"

AGE_BUCKETS = [
    "(0-2)",
    "(4-6)",
    "(8-12)",
    "(15-20)",
    "(25-32)",
    "(38-43)",
    "(48-53)",
    "(60-100)",
]

GENDER_LABELS = ["Male", "Female"]


@dataclass(frozen=True)
class FacePrediction:
    x: int
    y: int
    width: int
    height: int
    age: str
    gender: str
    confidence: float


class AgeGenderDetector:
    def __init__(self, models_dir: Path = MODELS_DIR) -> None:
        self.models_dir = models_dir
        self.face_detector = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.age_net = cv2.dnn.readNet(
            str(models_dir / "age_deploy.prototxt"),
            str(models_dir / "age_net.caffemodel"),
        )
        self.gender_net = cv2.dnn.readNet(
            str(models_dir / "gender_deploy.prototxt"),
            str(models_dir / "gender_net.caffemodel"),
        )

    def detect(self, image_bytes: bytes) -> list[FacePrediction]:
        image_array = np.frombuffer(image_bytes, dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Unable to decode image")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
        )

        predictions: list[FacePrediction] = []
        for (x, y, width, height) in faces:
            face = image[max(y, 0) : y + height, max(x, 0) : x + width]
            if face.size == 0:
                continue

            blob = cv2.dnn.blobFromImage(
                face,
                scalefactor=1.0,
                size=(227, 227),
                mean=(78.4263377603, 87.7689143744, 114.895847746),
                swapRB=False,
            )

            self.gender_net.setInput(blob)
            gender_scores = self.gender_net.forward()[0]
            gender_index = int(gender_scores.argmax())
            gender_confidence = float(gender_scores[gender_index])

            self.age_net.setInput(blob)
            age_scores = self.age_net.forward()[0]
            age_index = int(age_scores.argmax())
            age_confidence = float(age_scores[age_index])

            predictions.append(
                FacePrediction(
                    x=int(x),
                    y=int(y),
                    width=int(width),
                    height=int(height),
                    age=AGE_BUCKETS[age_index],
                    gender=GENDER_LABELS[gender_index],
                    confidence=round((gender_confidence + age_confidence) / 2, 3),
                )
            )

        return predictions
