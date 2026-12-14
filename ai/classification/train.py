"""Train and evaluate exploratory TF-IDF baselines for Ticket Classification (weak-labeled)."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from ai.evaluation.metrics import evaluate_classifier

MODEL_VERSION = "1.0.0-experimental-weak"
RANDOM_STATE = 42


def train_classification_models(
    dataset_dir: Path = Path("data/processed/classification"),
    artifact_dir: Path = Path("ai/artifacts/classification"),
) -> dict:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(dataset_dir / "train.parquet")
    val_df = pd.read_parquet(dataset_dir / "val.parquet")
    test_df = pd.read_parquet(dataset_dir / "test.parquet")

    labels = sorted(train_df["predicted_label"].unique().tolist())
    X_train, y_train = train_df["text"].tolist(), train_df["predicted_label"].tolist()
    X_val, y_val = val_df["text"].tolist(), val_df["predicted_label"].tolist()
    X_test, y_test = test_df["text"].tolist(), test_df["predicted_label"].tolist()

    candidates = {
        "tfidf_logistic_regression": Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=25000, sublinear_tf=True)),
                ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=RANDOM_STATE)),
            ]
        ),
        "tfidf_linear_svc": Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=25000, sublinear_tf=True)),
                ("clf", LinearSVC(class_weight="balanced", random_state=RANDOM_STATE)),
            ]
        ),
    }

    val_results = {}
    best_name = ""
    best_macro_f1 = -1.0
    best_pipeline = None

    for name, pipe in candidates.items():
        pipe.fit(X_train, y_train)
        val_pred = pipe.predict(X_val).tolist()
        metrics = evaluate_classifier(y_val, val_pred, labels)
        val_results[name] = metrics
        if metrics["macro_f1"] > best_macro_f1:
            best_macro_f1 = metrics["macro_f1"]
            best_name = name
            best_pipeline = pipe

    test_pred = best_pipeline.predict(X_test).tolist()
    test_metrics = evaluate_classifier(y_test, test_pred, labels)

    joblib.dump(best_pipeline, artifact_dir / "model.joblib")
    metadata = {
        "model_name": "ticket_classifier",
        "model_version": MODEL_VERSION,
        "selected_model": best_name,
        "is_experimental": True,
        "gold_verified": False,
        "labels": labels,
        "random_state": RANDOM_STATE,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_dir": str(dataset_dir),
        "note": "EXPERIMENTAL WEAK-LABEL BASELINE. Pending pilot human annotation for gold evaluation.",
        "validation_comparison": val_results,
        "test_metrics": test_metrics,
    }
    with open(artifact_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path("data/processed/classification"))
    parser.add_argument("--artifact-dir", type=Path, default=Path("ai/artifacts/classification"))
    args = parser.parse_args()
    res = train_classification_models(dataset_dir=args.dataset, artifact_dir=args.artifact_dir)
    print(f"Selected: {res['selected_model']} | Weak Test Macro-F1: {res['test_metrics']['macro_f1']}")
