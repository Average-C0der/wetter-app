"""GeoSphere INCA nowcast (radar and station based, 1 km, 15-minute steps, ~3 h ahead).

Dataset: nowcast-v1-15min-1km, point query via lat_lon. Licence CC BY 4.0,
attribute "GeoSphere Austria". A new run is published every 15 minutes.

Assumption (not confirmed by the documentation): "rr" is the precipitation
amount of one 15-minute step (the unit is kg m-2, an amount, not a rate). We
therefore only use it coarsely: rain yes/no and when it starts or stops.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from . import http
from .config import Place

URL = "https://dataset.api.hub.geosphere.at/v1/timeseries/forecast/nowcast-v1-15min-1km"


@dataclass(frozen=True)
class NowcastStep:
    valid_at: datetime
    rr_mm: float | None


@dataclass(frozen=True)
class Nowcast:
    reference_time: datetime
    steps: tuple[NowcastStep, ...]


def build_params(place: Place) -> dict[str, Any]:
    return {"parameters": "rr", "lat_lon": f"{place.lat},{place.lon}", "output_format": "geojson"}


def fetch_nowcast(place: Place, *, get_json: Callable[..., Any] = http.get_json) -> dict[str, Any]:
    return get_json(URL, build_params(place))


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(timezone.utc)


def parse_nowcast(raw: dict[str, Any]) -> Nowcast:
    try:
        reference = _utc(raw["reference_time"])
        timestamps = [_utc(t) for t in raw["timestamps"]]
        data = raw["features"][0]["properties"]["parameters"]["rr"]["data"]
    except (KeyError, IndexError, TypeError) as err:
        raise ValueError(f"unexpected nowcast response: {err!r}") from err
    steps = tuple(
        NowcastStep(valid_at=t, rr_mm=data[i] if i < len(data) else None) for i, t in enumerate(timestamps)
    )
    return Nowcast(reference_time=reference, steps=steps)
