"""GeoSphere Austria Data Hub client for TAWES station measurements.

Dataset: tawes-v1-10min (10-minute raw data from ~270 stations, UTC).
Docs:    https://dataset.api.hub.geosphere.at/v1/docs/
Licence: CC BY 4.0 - attribute "GeoSphere Austria". Rate limit: 5 requests/s
and 240 requests/hour. These are unchecked raw measurements.

We use the "historical" endpoint: the "current" endpoint only returns the latest
10-minute value, but the collector runs only every few hours.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable, Iterable

from . import http
from .models import ObservationRow

log = logging.getLogger(__name__)

URL = "https://dataset.api.hub.geosphere.at/v1/station/historical/tawes-v1-10min"

# TAWES parameter codes we request.
#   TL air temperature (degC)      RR precipitation of the last 10 min (mm)
#   FF / FFAM mean wind (m/s)      FFX gust of the last 10 min (m/s)
#   RF relative humidity (%)       P pressure (hPa)
#   SO sunshine seconds in 10 min  GLOW global radiation (W/m2)
PARAMETERS = ("TL", "RR", "FF", "FFAM", "FFX", "RF", "P", "SO", "GLOW")

MS_TO_KMH = 3.6


def build_params(station_ids: Iterable[str], start: datetime, end: datetime) -> dict[str, Any]:
    fmt = "%Y-%m-%dT%H:%M"  # interpreted as UTC by the API
    return {
        "parameters": ",".join(PARAMETERS),
        "station_ids": ",".join(station_ids),
        "start": start.astimezone(timezone.utc).strftime(fmt),
        "end": end.astimezone(timezone.utc).strftime(fmt),
        "output_format": "geojson",
    }


def fetch_observations(
    station_ids: Iterable[str],
    start: datetime,
    end: datetime,
    *,
    get_json: Callable[..., Any] = http.get_json,
) -> dict[str, Any]:
    return get_json(URL, build_params(station_ids, start, end))


def _kmh(ms: float | None) -> float | None:
    return None if ms is None else round(ms * MS_TO_KMH, 1)


def _at(data: list[float | None] | None, index: int) -> float | None:
    if data is None or index >= len(data):
        return None
    return data[index]


def parse_observations(raw: dict[str, Any], station_to_place: dict[str, str]) -> list[ObservationRow]:
    """Turn a GeoJSON response into rows. Stations that are not configured are ignored.

    Wind uses FFAM (arithmetic mean) and falls back to FF where a station does
    not deliver FFAM. Intervals in which a station delivered nothing are skipped,
    so a later fetch can still fill them in.
    """
    if "timestamps" not in raw or "features" not in raw:
        raise ValueError("GeoSphere response has no timestamps/features")

    timestamps = [datetime.fromisoformat(t).astimezone(timezone.utc) for t in raw["timestamps"]]
    rows: list[ObservationRow] = []

    for feature in raw["features"]:
        props = feature["properties"]
        station_id = str(props["station"])
        place = station_to_place.get(station_id)
        if place is None:
            continue

        series = {name: p["data"] for name, p in props["parameters"].items()}
        for index, observed_at in enumerate(timestamps):
            wind_ms = _at(series.get("FFAM"), index)
            if wind_ms is None:
                wind_ms = _at(series.get("FF"), index)
            row = ObservationRow(
                observed_at=observed_at,
                place=place,
                station_id=station_id,
                temp_c=_at(series.get("TL"), index),
                precip_mm=_at(series.get("RR"), index),
                wind_kmh=_kmh(wind_ms),
                gust_kmh=_kmh(_at(series.get("FFX"), index)),
                humidity_pct=_at(series.get("RF"), index),
                pressure_hpa=_at(series.get("P"), index),
                sunshine_s=_at(series.get("SO"), index),
                global_w_m2=_at(series.get("GLOW"), index),
            )
            if row.has_values():
                rows.append(row)
    return rows
