"""PAN validation helpers."""

from __future__ import annotations

import re

PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def normalize_pan(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def has_valid_format(value: str) -> bool:
    return bool(PAN_RE.fullmatch(normalize_pan(value)))
