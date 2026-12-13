"""Row types and their CSV representation.

Forecast row: one model's forecast for one place and one valid hour, as seen
at one fetch time (so the same valid hour appears many times, once per fetch).

Observation row: one 10-minute measurement of one station.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .timeutil import iso_z, parse_iso_z

FORECAST_COLUMNS = (
    "fetched_at",
    "place",
    "model",
    "valid_at",
    "temp_c",
    "precip_mm",
    "wind_kmh",
    "gust_kmh",
    "cloud_pct",
)

OBSERVATION_COLUMNS = (
    "observed_at",
    "place",
    "station_id",
    "temp_c",
    "precip_mm",
    "wind_kmh",
    "gust_kmh",
    "humidity_pct",
    "pressure_hpa",
    "sunshine_s",
    "global_w_m2",
)


def _fmt(value: float | None) -> str:
    return "" if value is None else format(value, ".10g")


def _num(text: str) -> float | None:
    return None if text == "" else float(text)


@dataclass(frozen=True, slots=True)
class ForecastRow:
    fetched_at: datetime
    place: str
    model: str
    valid_at: datetime
    temp_c: float | None = None
    precip_mm: float | None = None  # sum of the hour that ENDS at valid_at
    wind_kmh: float | None = None
    gust_kmh: float | None = None
    cloud_pct: float | None = None

    def to_csv(self) -> list[str]:
        return [
            iso_z(self.fetched_at),
            self.place,
            self.model,
            iso_z(self.valid_at),
            _fmt(self.temp_c),
            _fmt(self.precip_mm),
            _fmt(self.wind_kmh),
            _fmt(self.gust_kmh),
            _fmt(self.cloud_pct),
        ]

    @classmethod
    def from_csv(cls, record: dict[str, str]) -> "ForecastRow":
        return cls(
            fetched_at=parse_iso_z(record["fetched_at"]),
            place=record["place"],
            model=record["model"],
            valid_at=parse_iso_z(record["valid_at"]),
            temp_c=_num(record["temp_c"]),
            precip_mm=_num(record["precip_mm"]),
            wind_kmh=_num(record["wind_kmh"]),
            gust_kmh=_num(record["gust_kmh"]),
            cloud_pct=_num(record["cloud_pct"]),
        )


@dataclass(frozen=True, slots=True)
class ObservationRow:
    observed_at: datetime  # end of the 10-minute interval, UTC
    place: str
    station_id: str
    temp_c: float | None = None
    precip_mm: float | None = None  # sum of the 10 minutes that END at observed_at
    wind_kmh: float | None = None
    gust_kmh: float | None = None
    humidity_pct: float | None = None
    pressure_hpa: float | None = None
    sunshine_s: float | None = None
    global_w_m2: float | None = None

    @property
    def key(self) -> tuple[str, str, datetime]:
        return (self.place, self.station_id, self.observed_at)

    def has_values(self) -> bool:
        return any(
            v is not None
            for v in (
                self.temp_c,
                self.precip_mm,
                self.wind_kmh,
                self.gust_kmh,
                self.humidity_pct,
                self.pressure_hpa,
                self.sunshine_s,
                self.global_w_m2,
            )
        )

    def to_csv(self) -> list[str]:
        return [
            iso_z(self.observed_at),
            self.place,
            self.station_id,
            _fmt(self.temp_c),
            _fmt(self.precip_mm),
            _fmt(self.wind_kmh),
            _fmt(self.gust_kmh),
            _fmt(self.humidity_pct),
            _fmt(self.pressure_hpa),
            _fmt(self.sunshine_s),
            _fmt(self.global_w_m2),
        ]

    @classmethod
    def from_csv(cls, record: dict[str, str]) -> "ObservationRow":
        return cls(
            observed_at=parse_iso_z(record["observed_at"]),
            place=record["place"],
            station_id=record["station_id"],
            temp_c=_num(record["temp_c"]),
            precip_mm=_num(record["precip_mm"]),
            wind_kmh=_num(record["wind_kmh"]),
            gust_kmh=_num(record["gust_kmh"]),
            humidity_pct=_num(record["humidity_pct"]),
            pressure_hpa=_num(record["pressure_hpa"]),
            sunshine_s=_num(record["sunshine_s"]),
            global_w_m2=_num(record["global_w_m2"]),
        )
