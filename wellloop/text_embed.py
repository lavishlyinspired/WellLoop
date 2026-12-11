"""Deterministic text embeddings for Relate's vector index.

The embedding is deliberately simple: hashed character trigrams, L2-normalised,
256 dimensions. It runs offline, needs no model download, and gives the same
vector on every machine, so the committed store is reproducible.

    embed_text("late workout") -> [0.0, 0.12, ..., 0.0]

Used by the seed (HabitEvent.embedding) and by the semantic-search endpoint.
"""
from __future__ import annotations

import math
import re
import unicodedata

DIMS = 256


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKD", str(text or "").lower())
    stripped = "".join(char for char in folded if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", stripped).strip()


def _fnv1a32(value: str) -> int:
    hash_value = 0x811C9DC5
    for byte in value.encode("utf-8"):
        hash_value ^= byte
        hash_value = (hash_value * 0x01000193) & 0xFFFFFFFF
    return hash_value


def embed_text(text: str) -> list[float]:
    vector = [0.0] * DIMS
    for word in normalize(text).split():
        padded = f" {word} "
        for index in range(0, max(0, len(padded) - 2)):
            vector[_fnv1a32(padded[index : index + 3]) % DIMS] += 1.0
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return vector
    return [round(value / norm, 6) for value in vector]


def habit_text(habit: dict) -> str:
    return " ".join(
        str(habit.get(key) or "") for key in ("label", "type", "notes")
    ).strip()
