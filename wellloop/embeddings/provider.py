"""Retrieval providers.

The default is a deterministic, offline hashed-trigram embedding — the same idea
the existing semantic search uses. A pretrained model can be selected with
``WELLLOOP_EMBEDDINGS=pretrained`` when ``sentence-transformers`` is installed;
it is never required, and the fallback is silent and safe.
"""
from __future__ import annotations

import hashlib
import math
import os
from typing import Iterable, Protocol

DIM = 256


def trigrams(text: str) -> Iterable[str]:
    cleaned = " ".join((text or "").lower().split())
    if not cleaned:
        return []
    padded = f"  {cleaned}  "
    return (padded[i : i + 3] for i in range(len(padded) - 2))


class EmbeddingProvider(Protocol):
    name: str

    def embed(self, text: str) -> list[float]: ...


class HashedTrigramProvider:
    name = "hashed-trigram-256"

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * DIM
        for gram in trigrams(text):
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % DIM
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class PretrainedProvider:
    """Lazy sentence-transformers adapter; never imported unless selected."""

    name = "sentence-transformers"

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer  # noqa: PLC0415

        self._model = SentenceTransformer(model_name)

    def embed(self, text: str) -> list[float]:
        vector = self._model.encode(text or "", normalize_embeddings=True)
        return [float(value) for value in vector]


def choose() -> EmbeddingProvider:
    mode = os.environ.get("WELLLOOP_EMBEDDINGS", "hashed").strip().lower()
    if mode.startswith("pretrained"):
        try:
            return PretrainedProvider(os.environ.get("WELLLOOP_EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
        except Exception:  # noqa: BLE001 - offline fallback is the contract
            pass
    return HashedTrigramProvider()


def similarity(a: list[float], b: list[float]) -> float:
    return sum(left * right for left, right in zip(a, b))
