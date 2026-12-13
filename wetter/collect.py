"""One collection run: forecasts of all models for all places, plus station measurements.

Every source is handled on its own, so one failing request does not throw away
the data that did arrive. Problems are collected in CollectResult.errors and
turn the exit code non-zero, which makes the GitHub run show up red.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from . import geosphere, http, openmeteo, store
from .config import Config
from .timeutil import utc_now

log = logging.getLogger(__name__)


@dataclass
class CollectResult:
    forecast_rows: int = 0
    observation_rows: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def observation_window(config: Config, data_dir: Path, now: datetime) -> tuple[datetime, datetime]:
    """Time range to request. Normally the last few hours; longer after an outage.

    Rows already stored are skipped, so overlap is harmless. The start is pulled
    back to just before the newest stored value, but never further than
    observation_max_backfill_hours.
    """
    start = now - timedelta(hours=config.observation_window_hours)
    for place in config.places:
        last = store.last_observation_time(data_dir, place.id)
        if last is not None:
            start = min(start, last - timedelta(hours=1))
    earliest = now - timedelta(hours=config.observation_max_backfill_hours)
    return max(start, earliest), now


def collect(
    config: Config,
    data_dir: Path,
    *,
    now: datetime | None = None,
    get_json: Callable[..., Any] = http.get_json,
) -> CollectResult:
    now = now or utc_now()
    result = CollectResult()

    for place in config.places:
        try:
            raw = openmeteo.fetch_forecast(place, config.models, get_json=get_json)
            rows, missing = openmeteo.parse_forecast(
                raw,
                place_id=place.id,
                models=config.models,
                fetched_at=now,
                horizon_hours=config.forecast_horizon_hours,
            )
            result.forecast_rows += store.append_forecasts(data_dir, rows)
            for model in missing:
                result.errors.append(f"{place.id}: Open-Meteo returned no data for model {model!r}")
            log.info("%s: %d forecast rows stored", place.id, len(rows))
        except Exception as err:  # keep going with the other places
            result.errors.append(f"{place.id}: forecast failed: {err}")
            log.error("%s: forecast failed: %s", place.id, err)

    try:
        start, end = observation_window(config, Path(data_dir), now)
        raw = geosphere.fetch_observations(config.all_station_ids(), start, end, get_json=get_json)
        rows = geosphere.parse_observations(raw, config.station_to_place())
        added = store.append_observations(data_dir, rows)
        result.observation_rows += added
        log.info("observations: %d fetched, %d new (window %s .. %s)", len(rows), added, start, end)
    except Exception as err:
        result.errors.append(f"observations failed: {err}")
        log.error("observations failed: %s", err)

    return result
