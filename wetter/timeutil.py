"""Small UTC time helpers. All stored timestamps are UTC, formatted like 2026-12-13T14:00:00Z."""

from __future__ import annotations

from datetime import datetime, timezone

_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime(_FORMAT)


def parse_iso_z(text: str) -> datetime:
    return datetime.strptime(text, _FORMAT).replace(tzinfo=timezone.utc)


def month_key(dt: datetime) -> str:
    """File name stem used for the monthly CSV files, e.g. '2026-12'."""
    return dt.astimezone(timezone.utc).strftime("%Y-%m")
