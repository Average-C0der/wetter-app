"""Loads config.json into small immutable objects."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Station:
    id: str
    name: str
    lat: float
    lon: float
    altitude_m: float


@dataclass(frozen=True)
class Place:
    id: str
    name: str
    lat: float
    lon: float
    # Ordered by preference: the first station that has a value is used.
    stations: tuple[Station, ...]


@dataclass(frozen=True)
class Config:
    places: tuple[Place, ...]
    models: tuple[str, ...]
    forecast_horizon_hours: float
    observation_window_hours: float
    observation_max_backfill_hours: float
    lead_buckets_hours: tuple[float, ...]
    lead_tolerance_hours: float
    rain_threshold_mm: float
    # Phase 2 ("now" and summary)
    summary_horizon_hours: float = 12.0
    station_max_age_minutes: float = 40.0
    forecast_max_age_hours: float = 9.0
    nowcast_rain_mm: float = 0.1  # INCA nowcast step counts as "rain" from this amount

    def station_to_place(self) -> dict[str, str]:
        return {s.id: p.id for p in self.places for s in p.stations}

    def all_station_ids(self) -> list[str]:
        return [s.id for p in self.places for s in p.stations]


def load_config(path: str | Path) -> Config:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    places = tuple(
        Place(
            id=p["id"],
            name=p["name"],
            lat=float(p["lat"]),
            lon=float(p["lon"]),
            stations=tuple(
                Station(
                    id=str(s["id"]),
                    name=s["name"],
                    lat=float(s["lat"]),
                    lon=float(s["lon"]),
                    altitude_m=float(s["altitude_m"]),
                )
                for s in p["stations"]
            ),
        )
        for p in raw["places"]
    )
    ids = [p.id for p in places]
    if len(set(ids)) != len(ids):
        raise ValueError("config.json: place ids must be unique")
    for p in places:
        if not p.stations:
            raise ValueError(f"config.json: place {p.id!r} needs at least one station")
    station_ids = [s.id for p in places for s in p.stations]
    if len(set(station_ids)) != len(station_ids):
        raise ValueError("config.json: a station may only belong to one place")
    models = tuple(raw["models"])
    if not models:
        raise ValueError("config.json: at least one model is required")

    ev = raw["evaluation"]
    sm = raw.get("summary", {})
    return Config(
        places=places,
        models=models,
        forecast_horizon_hours=float(raw["forecast_horizon_hours"]),
        observation_window_hours=float(raw["observation_window_hours"]),
        observation_max_backfill_hours=float(raw["observation_max_backfill_hours"]),
        lead_buckets_hours=tuple(float(x) for x in ev["lead_buckets_hours"]),
        lead_tolerance_hours=float(ev["lead_tolerance_hours"]),
        rain_threshold_mm=float(ev["rain_threshold_mm"]),
        summary_horizon_hours=float(sm.get("horizon_hours", 12)),
        station_max_age_minutes=float(sm.get("station_max_age_minutes", 40)),
        forecast_max_age_hours=float(sm.get("forecast_max_age_hours", 9)),
        nowcast_rain_mm=float(sm.get("nowcast_rain_mm_per_15min", 0.1)),
    )
