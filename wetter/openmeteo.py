"""Open-Meteo forecast client.

Docs: https://open-meteo.com/en/docs  (free for non-commercial use, CC BY 4.0,
no API key; under 10,000 calls/day). With several models in one request the
response names every series "<variable>_<model>", e.g. temperature_2m_icon_d2.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable

from . import http
from .config import Place
from .models import ForecastRow

log = logging.getLogger(__name__)

BASE_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo variable -> column of ForecastRow
HOURLY_VARIABLES = {
    "temperature_2m": "temp_c",
    "precipitation": "precip_mm",  # sum of the preceding hour
    "wind_speed_10m": "wind_kmh",
    "wind_gusts_10m": "gust_kmh",
    "cloud_cover": "cloud_pct",
}

# The series starts at 00:00 UTC of the current day. 4 days therefore always
# reach at least 72 h into the future, more than the longest lead we store.
FORECAST_DAYS = 4


def build_params(place: Place, models: tuple[str, ...] | list[str]) -> dict[str, Any]:
    return {
        "latitude": place.lat,
        "longitude": place.lon,
        "hourly": ",".join(HOURLY_VARIABLES),
        "models": ",".join(models),
        "forecast_days": FORECAST_DAYS,
        "timeformat": "unixtime",  # unambiguous, no daylight-saving trouble
        "timezone": "GMT",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }


def fetch_forecast(
    place: Place,
    models: tuple[str, ...] | list[str],
    *,
    get_json: Callable[..., Any] = http.get_json,
) -> dict[str, Any]:
    return get_json(BASE_URL, build_params(place, models))


def parse_forecast(
    raw: dict[str, Any],
    *,
    place_id: str,
    models: tuple[str, ...] | list[str],
    fetched_at: datetime,
    horizon_hours: float,
) -> tuple[list[ForecastRow], list[str]]:
    """Turn a response into rows for the future hours only (0 < lead <= horizon).

    Returns (rows, missing_models). A model counts as missing when the response
    holds none of its series; the other models are still returned.
    """
    hourly = raw.get("hourly")
    if not isinstance(hourly, dict) or "time" not in hourly:
        raise ValueError("Open-Meteo response has no hourly.time")

    times = [datetime.fromtimestamp(t, tz=timezone.utc) for t in hourly["time"]]
    rows: list[ForecastRow] = []
    missing: list[str] = []

    for model in models:
        series: dict[str, list[float | None] | None] = {}
        for variable, column in HOURLY_VARIABLES.items():
            key = f"{variable}_{model}"
            if key not in hourly and len(models) == 1:
                key = variable  # a single model may come without suffix
            series[column] = hourly.get(key)

        if all(values is None for values in series.values()):
            missing.append(model)
            continue

        for index, valid_at in enumerate(times):
            lead_hours = (valid_at - fetched_at).total_seconds() / 3600
            if lead_hours <= 0 or lead_hours > horizon_hours:
                continue
            values = {
                column: (data[index] if data is not None and index < len(data) else None)
                for column, data in series.items()
            }
            if all(v is None for v in values.values()):
                continue  # beyond this model's forecast length
            rows.append(
                ForecastRow(
                    fetched_at=fetched_at,
                    place=place_id,
                    model=model,
                    valid_at=valid_at,
                    **values,
                )
            )
    return rows, missing
