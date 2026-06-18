"""Fuzzy name matching across extracted documents."""

from __future__ import annotations

import re
from difflib import SequenceMatcher


def normalize_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z\s]", " ", value or "").upper()
    return re.sub(r"\s+", " ", cleaned).strip()


def similarity(left: str, right: str) -> float:
    left_normalized = normalize_name(left)
    right_normalized = normalize_name(right)
    if not left_normalized or not right_normalized:
        return 0.0
    return SequenceMatcher(None, left_normalized, right_normalized).ratio()


def names_match(left: str, right: str, *, threshold: float = 0.85) -> bool:
    return similarity(left, right) >= threshold
