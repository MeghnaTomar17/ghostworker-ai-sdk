"""Weighted confidence scoring for deterministic validation."""

from __future__ import annotations

from decimal import Decimal

_SEVERITY_PENALTIES = {
    "error": 18,
    "warning": 7,
    "info": 2,
}


def calculate_confidence(
    issues: list[dict],
    *,
    average_ocr_confidence: float | None,
) -> Decimal:
    score = 100.0

    for issue in issues:
        score -= _SEVERITY_PENALTIES.get(str(issue.get("severity", "warning")), 7)

    if average_ocr_confidence is not None:
        score = (score * 0.75) + (average_ocr_confidence * 0.25)

    score = max(0.0, min(100.0, score))
    return Decimal(str(round(score, 2)))
