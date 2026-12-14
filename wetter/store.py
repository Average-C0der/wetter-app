"""Plain CSV storage, one file per month and kind:

    <data_dir>/forecasts/2026-12.csv      appended, grouped by fetch month
    <data_dir>/observations/2026-12.csv   appended, de-duplicated

CSV keeps the git history small (new lines only) and can be opened in any
spreadsheet app.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Iterable, Iterator

from .models import (
    FORECAST_COLUMNS,
    OBSERVATION_COLUMNS,
    ForecastRow,
    ObservationRow,
)
from .timeutil import iso_z, month_key


def _file(data_dir: Path, kind: str, month: str) -> Path:
    return Path(data_dir) / kind / f"{month}.csv"


def _append(path: Path, columns: tuple[str, ...], lines: list[list[str]]) -> None:
    if not lines:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if is_new:
            writer.writerow(columns)
        writer.writerows(lines)


def _read(path: Path) -> Iterator[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        yield from csv.DictReader(handle)


def _month_files(data_dir: Path, kind: str) -> list[Path]:
    folder = Path(data_dir) / kind
    return sorted(folder.glob("*.csv")) if folder.is_dir() else []


# --- forecasts -------------------------------------------------------------


def append_forecasts(data_dir: Path, rows: Iterable[ForecastRow]) -> int:
    by_month: dict[str, list[list[str]]] = {}
    count = 0
    for row in rows:
        by_month.setdefault(month_key(row.fetched_at), []).append(row.to_csv())
        count += 1
    for month, lines in by_month.items():
        _append(_file(data_dir, "forecasts", month), FORECAST_COLUMNS, lines)
    return count


def read_forecasts(data_dir: Path) -> Iterator[ForecastRow]:
    for path in _month_files(data_dir, "forecasts"):
        for record in _read(path):
            yield ForecastRow.from_csv(record)


# --- observations ----------------------------------------------------------


def append_observations(data_dir: Path, rows: Iterable[ObservationRow]) -> int:
    """Append rows that are not stored yet; returns how many were new."""
    by_month: dict[str, list[ObservationRow]] = {}
    for row in rows:
        by_month.setdefault(month_key(row.observed_at), []).append(row)

    added = 0
    for month, month_rows in by_month.items():
        path = _file(data_dir, "observations", month)
        known = {r.key for r in _iter_file(path)} if path.exists() else set()
        fresh: list[list[str]] = []
        for row in month_rows:
            if row.key in known:
                continue
            known.add(row.key)
            fresh.append(row.to_csv())
        _append(path, OBSERVATION_COLUMNS, fresh)
        added += len(fresh)
    return added


def _iter_file(path: Path) -> Iterator[ObservationRow]:
    for record in _read(path):
        yield ObservationRow.from_csv(record)


def read_observations(data_dir: Path) -> Iterator[ObservationRow]:
    for path in _month_files(data_dir, "observations"):
        yield from _iter_file(path)


def last_observation_time(data_dir: Path, place: str) -> datetime | None:
    """Newest stored observation of a place (looks at the two newest monthly files)."""
    latest: datetime | None = None
    for path in _month_files(data_dir, "observations")[-2:]:
        for row in _iter_file(path):
            if row.place == place and (latest is None or row.observed_at > latest):
                latest = row.observed_at
    return latest


# --- recent data (for building the live JSON quickly) ------------------------


def read_recent_forecasts(data_dir: Path, since: datetime) -> Iterator[ForecastRow]:
    """Forecasts fetched at or after `since` (reads only the two newest monthly files)."""
    cutoff = iso_z(since)
    for path in _month_files(data_dir, "forecasts")[-2:]:
        for record in _read(path):
            if record["fetched_at"] >= cutoff:  # fixed-format ISO strings sort chronologically
                yield ForecastRow.from_csv(record)


def read_recent_observations(data_dir: Path, since: datetime) -> Iterator[ObservationRow]:
    cutoff = iso_z(since)
    for path in _month_files(data_dir, "observations")[-2:]:
        for record in _read(path):
            if record["observed_at"] >= cutoff:
                yield ObservationRow.from_csv(record)
