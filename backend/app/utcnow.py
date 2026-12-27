"""Naive-UTC now helper (avoids datetime.utcnow deprecation)."""
from __future__ import annotations
from datetime import datetime, timezone

def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
