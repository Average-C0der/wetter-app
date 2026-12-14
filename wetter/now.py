"""Current conditions from station measurements (not from a model).

Station choice: the first station of the place (config order) whose newest
measurement is not older than max_age_minutes; otherwise the freshest one,
flagged as stale; beyond 3 hours nothing is shown. Single values that the
chosen station does not deliver (e.g. a missing wind mean) are taken from the
next station and listed under "substitutions".
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Iterable

from .config import Place, Station
from .models import ObservationRow
from .timeutil import iso_z

STEP = timedelta(minutes=10)
UNAVAILABLE_AFTER_MINUTES = 180

# The values shown under "now" (precipitation is handled separately).
_VARIABLES = ("temp_c", "humidity_pct", "wind_kmh", "gust_kmh", "pressure_hpa")


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance (haversine)."""
    radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def _minutes(delta: timedelta) -> float:
    return max(0.0, delta.total_seconds() / 60)


def _newest_with_data(rows: list[ObservationRow]) -> ObservationRow | None:
    for row in rows:  # rows are sorted newest first
        if row.has_values():
            return row
    return None


def _precip_sum(rows: dict[datetime, ObservationRow], end: datetime, steps: int) -> float | None:
    """Sum of `steps` 10-minute values ending at `end`; None if any is missing."""
    total = 0.0
    for k in range(steps):
        row = rows.get(end - k * STEP)
        if row is None or row.precip_mm is None:
            return None
        total += row.precip_mm
    return round(total, 2)


def current_conditions(
    place: Place,
    observations: Iterable[ObservationRow],
    now: datetime,
    *,
    max_age_minutes: float,
    rain_threshold_mm: float,
) -> dict:
    stations: list[Station] = list(place.stations)
    rows: dict[str, list[ObservationRow]] = {s.id: [] for s in stations}
    for row in observations:
        if row.place == place.id and row.station_id in rows and row.observed_at <= now + STEP:
            rows[row.station_id].append(row)
    for station_rows in rows.values():
        station_rows.sort(key=lambda r: r.observed_at, reverse=True)

    newest = {s.id: _newest_with_data(rows[s.id]) for s in stations}
    candidates = [(s, newest[s.id]) for s in stations if newest[s.id] is not None]
    if not candidates:
        return {"available": False, "reason": "no measurements"}

    def age(row: ObservationRow) -> float:
        return _minutes(now - row.observed_at)

    fresh = [(s, r) for s, r in candidates if age(r) <= max_age_minutes]
    chosen, chosen_row = fresh[0] if fresh else min(candidates, key=lambda c: age(c[1]))
    if age(chosen_row) > UNAVAILABLE_AFTER_MINUTES:
        return {"available": False, "reason": "measurements older than 3 hours"}

    order = [chosen] + [s for s in stations if s.id != chosen.id]
    substitutions: dict[str, dict] = {}

    def substitute(key: str, station: Station) -> None:
        if station.id != chosen.id:
            substitutions[key] = {"id": station.id, "name": station.name}

    values: dict[str, float | None] = {}
    for variable in _VARIABLES:
        values[variable] = None
        for station in order:
            row = next((r for r in rows[station.id] if getattr(r, variable) is not None), None)
            if row is not None and age(row) <= max(max_age_minutes, age(chosen_row)):
                values[variable] = getattr(row, variable)
                substitute(variable, station)
                break

    # Precipitation: sums over the last 30 / 60 minutes ending at that station's newest value.
    precip_30 = precip_60 = None
    for station in order:
        station_newest = newest[station.id]
        if station_newest is None or age(station_newest) > max(max_age_minutes, age(chosen_row)):
            continue
        by_time = {r.observed_at: r for r in rows[station.id]}
        p30 = _precip_sum(by_time, station_newest.observed_at, 3)
        if p30 is not None:
            precip_30 = p30
            precip_60 = _precip_sum(by_time, station_newest.observed_at, 6)
            substitute("precip", station)
            break

    return {
        "available": True,
        "stale": age(chosen_row) > max_age_minutes,
        "observed_at": iso_z(chosen_row.observed_at),
        "age_minutes": int(round(age(chosen_row))),
        "station": {
            "id": chosen.id,
            "name": chosen.name,
            "distance_km": round(distance_km(place.lat, place.lon, chosen.lat, chosen.lon), 1),
            "altitude_m": chosen.altitude_m,
        },
        **values,
        "precip_last_30min_mm": precip_30,
        "precip_last_hour_mm": precip_60,
        "raining_now": None if precip_30 is None else precip_30 >= rain_threshold_mm - 1e-9,
        "substitutions": substitutions,
    }
