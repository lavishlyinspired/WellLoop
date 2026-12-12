"""Evidence quality as named dimensions, not an opaque score."""
from __future__ import annotations

from typing import Any

DIMENSIONS = ("sample", "missingness", "recency", "confounders", "effect")


def assess(
    sample_size: int = 0,
    missing: int = 0,
    window_days: int = 28,
    confounders: int = 0,
    effect: float | None = None,
    ci: dict | None = None,
) -> dict[str, Any]:
    notes: list[str] = []

    if sample_size >= 10:
        sample = "usable"
        notes.append(f"{sample_size} observations available")
    elif sample_size >= 5:
        sample = "thin"
        notes.append(f"only {sample_size} observations; treat differences as hints")
    else:
        sample = "insufficient"
        notes.append("fewer than 5 observations; no conclusion is defensible")

    if missing == 0:
        missingness = "complete"
    elif missing <= max(1, sample_size // 5):
        missingness = "minor"
        notes.append(f"{missing} expected observations are missing")
    else:
        missingness = "material"
        notes.append(f"{missing} missing observations; gaps are not zeroes")

    if window_days <= 60:
        recency = "current"
    elif window_days <= 120:
        recency = "mixed"
        notes.append("a window this long mixes several life periods")
    else:
        recency = "stale"
        notes.append("over 120 days: seasons and routines change inside the window")

    confounder_level = "none" if not confounders else ("some" if confounders <= 2 else "many")
    if confounders:
        notes.append(f"{confounders} context tag(s) overlap the period")

    if effect is None:
        effect_level = "none"
    elif ci and (ci.get("low", 0) <= 0 <= ci.get("high", 0)):
        effect_level = "uncertain"
        notes.append("the interval spans zero, so the direction is not settled")
    else:
        effect_level = "directional"

    levels = {
        "sample": sample,
        "missingness": missingness,
        "recency": recency,
        "confounders": confounder_level,
        "effect": effect_level,
    }
    if sample == "insufficient":
        verdict = "insufficient"
    elif sample == "thin" or missingness == "material":
        verdict = "thin"
    else:
        verdict = "usable"

    return {
        "level": verdict,
        "dimensions": levels,
        "sampleSize": sample_size,
        "missing": missing,
        "windowDays": window_days,
        "notes": notes,
        "rules": {
            "association": "reported as an association, never as a cause",
            "missing": "missing data is excluded, not treated as zero",
        },
    }
