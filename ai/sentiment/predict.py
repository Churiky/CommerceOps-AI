"""Inference helper for Sentiment Analysis Joblib artifact."""

import json
from pathlib import Path
from typing import Any

import joblib

from ai.classification.text_utils import mask_pii

DEFAULT_ARTIFACT_DIR = Path("ai/artifacts/sentiment")


class SentimentModelNotReadyError(RuntimeError):
    """Raised when the sentiment Joblib artifact is not available."""


class SentimentPredictor:
    def __init__(self, artifact_dir: Path = DEFAULT_ARTIFACT_DIR) -> None:
        model_path = artifact_dir / "model.joblib"
        meta_path = artifact_dir / "metadata.json"
        if not model_path.exists() or not meta_path.exists():
            raise SentimentModelNotReadyError("Sentiment model artifact is not available.")
        self.pipeline = joblib.load(model_path)
        with open(meta_path, "r", encoding="utf-8") as f:
            self.metadata: dict[str, Any] = json.load(f)

    def predict(self, text: str) -> dict[str, Any]:
        cleaned = mask_pii(text)
        if not cleaned:
            return {
                "predicted_label": "NEUTRAL",
                "model_name": self.metadata["model_name"],
                "model_version": self.metadata["model_version"],
                "prediction_method": self.metadata["selected_model"],
                "requires_review": True,
            }
        label = str(self.pipeline.predict([cleaned])[0])
        return {
            "predicted_label": label,
            "model_name": self.metadata["model_name"],
            "model_version": self.metadata["model_version"],
            "prediction_method": self.metadata["selected_model"],
            "requires_review": False,
        }
