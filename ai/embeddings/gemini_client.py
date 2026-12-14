from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx

logger = logging.getLogger(__name__)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


class GeminiConfigError(RuntimeError):
    """Raised when Gemini API credentials or configuration are invalid."""


class GeminiApiError(RuntimeError):
    """Raised when Gemini API fails after retries or returns an invalid response."""


class EmbeddingDimensionError(ValueError):
    """Raised when returned vector dimension does not match configured database dimension."""


@dataclass(frozen=True)
class EmbeddingTelemetry:
    model_id: str
    input_count: int
    status: str
    latency_ms: float
    error_category: str | None
    timestamp: str


class GeminiEmbeddingClient:
    """Reusable HTTPX client for Gemini Embedding 1 (`gemini-embedding-001`)."""

    def __init__(
        self,
        api_key: str,
        model_id: str = "gemini-embedding-001",
        expected_dimension: int = 3072,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        batch_size: int = 50,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model_id = (model_id or "gemini-embedding-001").strip()
        self.expected_dimension = expected_dimension
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.batch_size = max(1, min(batch_size, 100))
        self._client = httpx.Client(timeout=timeout_seconds)
        self.last_telemetry: EmbeddingTelemetry | None = None

    def close(self) -> None:
        self._client.close()

    def _validate_vector(self, values: Any) -> list[float]:
        if not isinstance(values, list) or not values:
            raise GeminiApiError("Gemini returned an empty embedding vector.")
        if len(values) != self.expected_dimension:
            raise EmbeddingDimensionError(
                f"Embedding dimension mismatch: expected {self.expected_dimension}, got {len(values)}."
            )
        floats: list[float] = []
        for v in values:
            if not isinstance(v, (int, float)) or not math.isfinite(float(v)):
                raise GeminiApiError("Gemini returned non-finite embedding values.")
            floats.append(float(v))
        return floats

    def _post_with_retry(self, url: str, payload: dict[str, Any], input_count: int) -> dict[str, Any]:
        if not self.api_key:
            raise GeminiConfigError("GEMINI_API_KEY is not configured.")

        started = time.perf_counter()
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._client.post(url, params={"key": self.api_key}, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    self.last_telemetry = EmbeddingTelemetry(
                        model_id=self.model_id,
                        input_count=input_count,
                        status="SUCCESS",
                        latency_ms=round((time.perf_counter() - started) * 1000, 2),
                        error_category=None,
                        timestamp=datetime.now(timezone.utc).isoformat(),
                    )
                    return data

                if resp.status_code in TRANSIENT_STATUS_CODES and attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue

                err_cat = f"HTTP_{resp.status_code}"
                self.last_telemetry = EmbeddingTelemetry(
                    model_id=self.model_id,
                    input_count=input_count,
                    status="FAILED",
                    latency_ms=round((time.perf_counter() - started) * 1000, 2),
                    error_category=err_cat,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                )
                if resp.status_code in {400, 401, 403}:
                    raise GeminiConfigError(f"Gemini embedding request rejected ({resp.status_code}).")
                raise GeminiApiError(f"Gemini embedding API error ({resp.status_code}).")

            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                self.last_telemetry = EmbeddingTelemetry(
                    model_id=self.model_id,
                    input_count=input_count,
                    status="FAILED",
                    latency_ms=round((time.perf_counter() - started) * 1000, 2),
                    error_category=type(exc).__name__,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                )
                raise GeminiApiError(f"Gemini embedding network/timeout error: {type(exc).__name__}") from exc

        raise GeminiApiError(f"Gemini embedding failed: {last_exc}")

    def embed_query(self, text: str) -> list[float]:
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Query text for embedding must not be empty.")
        url = f"{GEMINI_API_BASE}/models/{self.model_id}:embedContent"
        payload = {
            "model": f"models/{self.model_id}",
            "content": {"parts": [{"text": cleaned}]},
            "taskType": "RETRIEVAL_QUERY",
        }
        data = self._post_with_retry(url, payload, input_count=1)
        return self._validate_vector(data.get("embedding", {}).get("values"))

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        cleaned_texts = [(t or "").strip() for t in texts]
        if any(not t for t in cleaned_texts):
            raise ValueError("Document chunk texts for embedding must not be empty.")

        all_vectors: list[list[float]] = []
        url = f"{GEMINI_API_BASE}/models/{self.model_id}:batchEmbedContents"
        for i in range(0, len(cleaned_texts), self.batch_size):
            batch = cleaned_texts[i : i + self.batch_size]
            requests_payload = [
                {
                    "model": f"models/{self.model_id}",
                    "content": {"parts": [{"text": item}]},
                    "taskType": "RETRIEVAL_DOCUMENT",
                }
                for item in batch
            ]
            data = self._post_with_retry(url, {"requests": requests_payload}, input_count=len(batch))
            embeddings = data.get("embeddings")
            if not isinstance(embeddings, list) or len(embeddings) != len(batch):
                raise GeminiApiError("Gemini batchEmbedContents returned unexpected embedding count.")
            for emb in embeddings:
                all_vectors.append(self._validate_vector(emb.get("values")))
        return all_vectors


class GeminiGenerationClient:
    """Reusable HTTPX client for Gemini text generation (`gemini-2.5-flash`)."""

    def __init__(
        self,
        api_key: str,
        model_id: str = "gemini-2.5-flash",
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model_id = (model_id or "").strip()
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._client = httpx.Client(timeout=timeout_seconds)

    def close(self) -> None:
        self._client.close()

    def generate_text(self, system_instruction: str, user_prompt: str) -> str:
        if not self.api_key:
            raise GeminiConfigError("GEMINI_API_KEY is not configured.")
        if not self.model_id:
            raise GeminiConfigError("GEMINI_GENERATION_MODEL is not configured.")

        url = f"{GEMINI_API_BASE}/models/{self.model_id}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 1024,
            },
        }
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._client.post(url, params={"key": self.api_key}, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates") or []
                    if not candidates:
                        raise GeminiApiError("Gemini generation returned no candidates.")
                    parts = candidates[0].get("content", {}).get("parts") or []
                    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                    if not text:
                        raise GeminiApiError("Gemini generation returned empty text.")
                    return text

                if resp.status_code in TRANSIENT_STATUS_CODES and attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                if resp.status_code in {400, 401, 403}:
                    raise GeminiConfigError(f"Gemini generation rejected ({resp.status_code}).")
                raise GeminiApiError(f"Gemini generation API error ({resp.status_code}).")
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise GeminiApiError(f"Gemini generation network/timeout error: {type(exc).__name__}") from exc

        raise GeminiApiError("Gemini generation failed.")
