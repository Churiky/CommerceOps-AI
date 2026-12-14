"""Inference helper for Ticket Classification Joblib artifact."""

import json
from pathlib import Path
from typing import Any

import joblib

from ai.classification.text_utils import mask_pii

DEFAULT_ARTIFACT_DIR = Path("ai/artifacts/classification")
LOW_CONFIDENCE_THRESHOLD = 0.40


class ClassificationModelNotReadyError(RuntimeError):
    """Raised when the classification Joblib artifact is not available."""


class TicketClassifierPredictor:
    def __init__(self, artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> None:
        model_path = artifact_dir / "model.joblib"
        meta_path = artifact_dir / "metadata.json"
        if not model_path.exists() or not meta_path.exists():
            raise ClassificationModelNotReadyError("Classification model artifact is not available.")
        self.pipeline = joblib.load(model_path)
        with open(meta_path, "r", encoding="utf-8") as f:
            self.metadata: dict[str, Any] = json.load(f)

    def predict(self, text: str) -> dict[str, Any]:
        cleaned = mask_pii(text)
        if not cleaned:
            return {
                "predicted_label": "NEEDS_REVIEW",
                "model_name": self.metadata["model_name"],
                "model_version": self.metadata["model_version"],
                "prediction_method": self.metadata["selected_model"],
                "requires_review": True,
                "is_experimental": self.metadata.get("is_experimental", True),
            }

        label = str(self.pipeline.predict([cleaned])[0])
        requires_review = False
        clf = self.pipeline.named_steps.get("clf")

        if hasattr(clf, "predict_proba"):
            probs = self.pipeline.predict_proba([cleaned])[0]
            if float(probs.max()) < LOW_CONFIDENCE_THRESHOLD:
                label = "NEEDS_REVIEW"
                requires_review = True
        elif hasattr(clf, "decision_function"):
            scores = self.pipeline.decision_function([cleaned])[0]
            if hasattr(scores, "__len__") and len(scores) >= 2:
                sorted_s = sorted(float(s) for s in scores)
                if (sorted_s[-1] - sorted_s[-2]) < 0.15:
                    requires_review = True

        return {
            "predicted_label": label,
            "model_name": self.metadata["model_name"],
            "model_version": self.metadata["model_version"],
            "prediction_method": self.metadata["selected_model"],
            "requires_review": requires_review,
            "is_experimental": self.metadata.get("is_experimental", True),
        }
