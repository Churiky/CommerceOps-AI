"""Shared Vietnamese text normalization, PII masking, and low-RAM near-duplicate analysis."""

import re
import unicodedata

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE_RE = re.compile(r"(?:\+?84|0)(?:[\s.-]?\d){8,10}\b")
_SPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")


def normalize_display_text(text: str) -> str:
    """Normalize Unicode NFC and collapse whitespace while keeping Vietnamese accents and punctuation."""
    nfc = unicodedata.normalize("NFC", text or "")
    return _SPACE_RE.sub(" ", nfc).strip()


def mask_pii(text: str) -> str:
    """Replace URLs, emails, and phone numbers with neutral placeholders."""
    cleaned = _URL_RE.sub("[URL]", text or "")
    cleaned = _EMAIL_RE.sub("[EMAIL]", cleaned)
    cleaned = _PHONE_RE.sub("[PHONE]", cleaned)
    return normalize_display_text(cleaned)


def normalize_for_dedup(text: str) -> str:
    """Create canonical lowercase, punctuation-free string strictly for deduplication."""
    nfc = unicodedata.normalize("NFC", (text or "").lower())
    no_punct = _PUNCT_RE.sub(" ", nfc)
    return _SPACE_RE.sub(" ", no_punct).strip()


def find_near_duplicates(
    texts: list[str],
    threshold: float = 0.88,
    max_samples: int = 4000,
    max_pairs: int = 50,
) -> dict:
    """Analyze near-duplicates using sparse TF-IDF + NearestNeighbors (low-RAM, no full N x N matrix)."""
    subset = texts[:max_samples]
    if len(subset) < 2:
        return {"checked_samples": len(subset), "threshold": threshold, "near_duplicate_pairs": 0, "examples": []}

    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=15000)
    X = vec.fit_transform(subset)
    nn = NearestNeighbors(n_neighbors=min(3, len(subset)), metric="cosine", algorithm="brute")
    nn.fit(X)
    distances, indices = nn.kneighbors(X)

    seen_pairs: set[tuple[int, int]] = set()
    examples: list[dict] = []
    total_pairs = 0

    for i in range(len(subset)):
        for dist, j in zip(distances[i], indices[i]):
            if i == j:
                continue
            sim = 1.0 - float(dist)
            if sim >= threshold and sim < 0.9999:
                pair = (min(i, int(j)), max(i, int(j)))
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    total_pairs += 1
                    if len(examples) < max_pairs:
                        examples.append(
                            {
                                "similarity": round(sim, 4),
                                "text_a": subset[pair[0]][:120],
                                "text_b": subset[pair[1]][:120],
                            }
                        )

    return {
        "checked_samples": len(subset),
        "threshold": threshold,
        "near_duplicate_pairs": total_pairs,
        "examples": examples[:15],
    }
