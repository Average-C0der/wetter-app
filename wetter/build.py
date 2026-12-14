"""Builds one compact weather.json per place from stored data plus fresh measurements.

Inputs:  the stored forecasts (data branch), the newest station measurements
         (fetched now, merged with the stored ones) and the INCA nowcast.
Output:  <out_dir>/<place id>/weather.json   (the app and the Scriptable widget read this)

Every source is optional: if something cannot be fetched, the file is still
written, the affected part is empty and the reason is listed under "problems".
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from . import geosphere, http, nowcast as nowcast_mod, store, summary
from .config import Config, Place
from .models import ForecastRow, ObservationRow
from .now import current_conditions
from .timeutil import iso_z, utc_now

log = logging.getLogger(__name__)

SCHEMA_VERSION = 1
FORECAST_JSON_HOURS = 48
OBSERVATION_LOOKBACK = timedelta(hours=3)
NOWCAST_MAX_AGE = timedelta(minutes=60)
_VARIABLES = ("temp_c", "precip_mm", "wind_kmh", "gust_kmh", "cloud_pct")

SOURCES = {
    "forecasts": "Open-Meteo.com (CC BY 4.0)",
    "observations": "GeoSphere Austria, TAWES (CC BY 4.0), ungeprüfte Rohdaten",
    "nowcast": "GeoSphere Austria, INCA (CC BY 4.0)",
}


@dataclass
class BuildResult:
    places: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def _forecast_block(
    latest: dict[str, dict[datetime, ForecastRow]],
    consensus: list[summary.HourConsensus],
    models: tuple[str, ...],
) -> dict[str, Any]:
    labels = [c.label for c in consensus]
    block: dict[str, Any] = {
        "models": [m for m in models if m in latest],
        "fetched_at": {
            m: iso_z(next(iter(latest[m].values())).fetched_at) for m in models if m in latest and latest[m]
        },
        "t": [iso_z(t) for t in labels],
    }
    for variable in _VARIABLES:
        block[variable] = {
            model: [getattr(latest[model][t], variable) if t in latest[model] else None for t in labels]
            for model in models
            if model in latest
        }
    block["consensus"] = {
        "models_n": [c.models_n for c in consensus],
        "rain_votes": [c.rain_votes for c in consensus],
        "temp_median": [c.temp_median for c in consensus],
        "precip_median": [c.precip_median for c in consensus],
        "wind_median": [c.wind_median for c in consensus],
    }
    return block


def build_place(
    config: Config,
    place: Place,
    forecasts: list[ForecastRow],
    observations: list[ObservationRow],
    nowcast: nowcast_mod.Nowcast | None,
    now: datetime,
    problems: list[str],
) -> dict[str, Any]:
    horizon = config.summary_horizon_hours
    latest = summary.latest_by_model(r for r in forecasts if r.place == place.id)
    hours = max(FORECAST_JSON_HOURS, int(horizon) + 2)
    consensus = summary.hourly_consensus(latest, now, hours, config.rain_threshold_mm)

    problems = list(problems)
    if not latest:
        problems.append("no recent model forecasts available")

    current = current_conditions(
        place,
        observations,
        now,
        max_age_minutes=config.station_max_age_minutes,
        rain_threshold_mm=config.rain_threshold_mm,
    )
    if not current.get("available"):
        problems.append(f"no current measurement: {current.get('reason')}")

    slots = summary.build_slots(now, horizon, consensus, nowcast, config.nowcast_rain_mm)
    result = summary.summarize(
        now,
        raining_now=current.get("raining_now") if current.get("available") else None,
        obs_temp_c=current.get("temp_c") if current.get("available") else None,
        obs_gust_kmh=current.get("gust_kmh") if current.get("available") else None,
        obs_precip_hour_mm=current.get("precip_last_hour_mm") if current.get("available") else None,
        consensus=consensus[: int(horizon) + 1],
        slots=slots,
        horizon_hours=horizon,
    )

    return {
        "schema": SCHEMA_VERSION,
        "generated_at": iso_z(now),
        "place": {"id": place.id, "name": place.name, "lat": place.lat, "lon": place.lon},
        "now": current,
        "summary": result,
        "nowcast": None
        if nowcast is None
        else {
            "reference_time": iso_z(nowcast.reference_time),
            "steps": [{"t": iso_z(s.valid_at), "rr_mm": s.rr_mm} for s in nowcast.steps],
        },
        "forecast": _forecast_block(latest, consensus[:FORECAST_JSON_HOURS], config.models),
        "problems": problems,
        "sources": SOURCES,
    }


def build_all(
    config: Config,
    data_dir: Path,
    out_dir: Path,
    *,
    now: datetime | None = None,
    get_json: Callable[..., Any] = http.get_json,
) -> BuildResult:
    now = now or utc_now()
    result = BuildResult()

    forecasts = list(store.read_recent_forecasts(data_dir, now - timedelta(hours=config.forecast_max_age_hours)))

    since = now - OBSERVATION_LOOKBACK
    merged = {r.key: r for r in store.read_recent_observations(data_dir, since)}
    shared_problems: list[str] = []
    try:
        raw = geosphere.fetch_observations(config.all_station_ids(), since, now, get_json=get_json)
        for row in geosphere.parse_observations(raw, config.station_to_place()):
            merged[row.key] = row  # fresh values win over stored ones
    except Exception as err:
        shared_problems.append(f"fresh measurements unavailable: {err}")
        log.error("fresh measurements unavailable: %s", err)
    observations = list(merged.values())

    for place in config.places:
        problems = list(shared_problems)
        nowcast = None
        try:
            nowcast = nowcast_mod.parse_nowcast(nowcast_mod.fetch_nowcast(place, get_json=get_json))
            if nowcast.reference_time < now - NOWCAST_MAX_AGE:
                problems.append(f"nowcast too old ({iso_z(nowcast.reference_time)}), ignored")
                nowcast = None
        except Exception as err:
            problems.append(f"nowcast unavailable: {err}")
            log.error("%s: nowcast unavailable: %s", place.id, err)

        document = build_place(config, place, forecasts, observations, nowcast, now, problems)
        target = Path(out_dir) / place.id / "weather.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        result.places.append(place.id)
        result.problems.extend(f"{place.id}: {p}" for p in document["problems"])
        log.info("%s: %s", place.id, document["summary"]["text"])
    return result
