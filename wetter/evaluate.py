"""Forecast verification: how good was each model, per place and lead time?

Pairing rules (all documented in README.md):

* An hourly "observed" value is built from the 10-minute station data, using the
  first station of the place that has the value (config.json order):
    - temperature: the reading at exactly hh:00
    - wind:        the reading at exactly hh:00
    - precipitation: the sum of the six 10-minute values ending at hh:00,
      matching Open-Meteo's "sum of the preceding hour". Missing any of the six
      means the hour is not used.
* Lead time = valid time minus fetch time (NOT minus the model's start time,
  which Open-Meteo does not give us). For each valid hour and each target lead
  (e.g. 3, 12, 24, 48 h) the forecast fetched closest to that lead is used,
  provided it lies within the configured tolerance.
* "Rain" means at least rain_threshold_mm in the hour, for forecast and
  observation alike.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable

from . import store
from .config import Config
from .models import ForecastRow, ObservationRow
from .timeutil import iso_z, utc_now

ALL_PLACES = "alle"
STEP = timedelta(minutes=10)
MIN_RELIABLE_HOURS = 100  # below this the summary warns that numbers are not meaningful yet


@dataclass
class Observed:
    temp_c: float | None
    precip_mm: float | None
    wind_kmh: float | None


class ObservationIndex:
    """Builds hourly observed values from 10-minute rows."""

    def __init__(self, config: Config, observations: Iterable[ObservationRow]):
        self._order = {p.id: [s.id for s in p.stations] for p in config.places}
        self._rows: dict[tuple[str, str], dict[datetime, ObservationRow]] = defaultdict(dict)
        self.latest: datetime | None = None
        for row in observations:
            self._rows[(row.place, row.station_id)][row.observed_at] = row
            if self.latest is None or row.observed_at > self.latest:
                self.latest = row.observed_at
        self._cache: dict[tuple[str, datetime], Observed] = {}

    def hour(self, place: str, valid_at: datetime) -> Observed:
        key = (place, valid_at)
        if key not in self._cache:
            self._cache[key] = Observed(
                temp_c=self._first(place, lambda s: self._instant(place, s, valid_at, "temp_c")),
                precip_mm=self._first(place, lambda s: self._hour_sum(place, s, valid_at)),
                wind_kmh=self._first(place, lambda s: self._instant(place, s, valid_at, "wind_kmh")),
            )
        return self._cache[key]

    def _first(self, place: str, getter):
        for station in self._order.get(place, []):
            value = getter(station)
            if value is not None:
                return value
        return None

    def _instant(self, place: str, station: str, at: datetime, attribute: str) -> float | None:
        row = self._rows.get((place, station), {}).get(at)
        return None if row is None else getattr(row, attribute)

    def _hour_sum(self, place: str, station: str, end: datetime) -> float | None:
        rows = self._rows.get((place, station), {})
        total = 0.0
        for k in range(6):
            row = rows.get(end - k * STEP)
            if row is None or row.precip_mm is None:
                return None
            total += row.precip_mm
        return round(total, 2)


@dataclass
class Accumulator:
    temp_n: int = 0
    temp_abs: float = 0.0
    temp_err: float = 0.0
    precip_n: int = 0
    precip_abs: float = 0.0
    precip_err: float = 0.0
    wind_n: int = 0
    wind_abs: float = 0.0
    wind_err: float = 0.0
    hit: int = 0  # rain forecast, rain observed
    false_alarm: int = 0  # rain forecast, dry observed
    miss: int = 0  # dry forecast, rain observed
    correct_dry: int = 0

    def add(self, forecast: ForecastRow, observed: Observed, rain_threshold: float) -> None:
        if forecast.temp_c is not None and observed.temp_c is not None:
            err = forecast.temp_c - observed.temp_c
            self.temp_n += 1
            self.temp_abs += abs(err)
            self.temp_err += err
        if forecast.wind_kmh is not None and observed.wind_kmh is not None:
            err = forecast.wind_kmh - observed.wind_kmh
            self.wind_n += 1
            self.wind_abs += abs(err)
            self.wind_err += err
        if forecast.precip_mm is not None and observed.precip_mm is not None:
            err = forecast.precip_mm - observed.precip_mm
            self.precip_n += 1
            self.precip_abs += abs(err)
            self.precip_err += err
            predicted_rain = forecast.precip_mm >= rain_threshold - 1e-9
            actual_rain = observed.precip_mm >= rain_threshold - 1e-9
            if predicted_rain and actual_rain:
                self.hit += 1
            elif predicted_rain:
                self.false_alarm += 1
            elif actual_rain:
                self.miss += 1
            else:
                self.correct_dry += 1

    def summary(self) -> dict:
        def mean(total: float, n: int, digits: int = 2):
            return round(total / n, digits) if n else None

        n_rain = self.hit + self.false_alarm + self.miss + self.correct_dry
        predicted = self.hit + self.false_alarm
        actual = self.hit + self.miss
        return {
            "temp": {"n": self.temp_n, "mae_c": mean(self.temp_abs, self.temp_n), "bias_c": mean(self.temp_err, self.temp_n)},
            "precip": {
                "n": self.precip_n,
                "mae_mm": mean(self.precip_abs, self.precip_n, 3),
                "bias_mm": mean(self.precip_err, self.precip_n, 3),
            },
            "rain": {
                "n": n_rain,
                "accuracy": mean(self.hit + self.correct_dry, n_rain, 3),
                "rain_detected": mean(self.hit, actual, 3),  # share of rainy hours that were forecast
                "false_alarm_ratio": mean(self.false_alarm, predicted, 3),  # share of forecast rain that stayed dry
                "observed_rain_share": mean(actual, n_rain, 3),
                "hits": self.hit,
                "false_alarms": self.false_alarm,
                "misses": self.miss,
                "correct_dry": self.correct_dry,
            },
            "wind": {"n": self.wind_n, "mae_kmh": mean(self.wind_abs, self.wind_n, 1), "bias_kmh": mean(self.wind_err, self.wind_n, 1)},
        }


def evaluate(
    forecasts: Iterable[ForecastRow],
    observations: Iterable[ObservationRow],
    config: Config,
    *,
    now: datetime | None = None,
) -> dict:
    index = ObservationIndex(config, observations)
    buckets = config.lead_buckets_hours
    tolerance = config.lead_tolerance_hours

    # For every (place, model, valid hour, target lead) keep the closest forecast.
    best: dict[tuple, tuple[float, ForecastRow]] = {}
    for row in forecasts:
        lead = (row.valid_at - row.fetched_at).total_seconds() / 3600
        for bucket in buckets:
            distance = abs(lead - bucket)
            if distance > tolerance:
                continue
            key = (row.place, row.model, row.valid_at, bucket)
            current = best.get(key)
            if current is None or distance < current[0]:
                best[key] = (distance, row)

    accumulators: dict[tuple[str, str, float], Accumulator] = defaultdict(Accumulator)
    first_valid = last_valid = None
    for (place, model, valid_at, bucket), (_, row) in best.items():
        if index.latest is None or valid_at > index.latest:
            continue
        observed = index.hour(place, valid_at)
        if observed.temp_c is None and observed.precip_mm is None and observed.wind_kmh is None:
            continue
        for scope in (place, ALL_PLACES):
            accumulators[(scope, model, bucket)].add(row, observed, config.rain_threshold_mm)
        first_valid = valid_at if first_valid is None else min(first_valid, valid_at)
        last_valid = valid_at if last_valid is None else max(last_valid, valid_at)

    results = []
    for (place, model, bucket), acc in sorted(accumulators.items(), key=lambda kv: (kv[0][0] == ALL_PLACES, *kv[0])):
        results.append({"place": place, "model": model, "lead_hours": bucket, **acc.summary()})

    return {
        "generated_at": iso_z(now or utc_now()),
        "settings": {
            "lead_buckets_hours": list(buckets),
            "lead_tolerance_hours": tolerance,
            "rain_threshold_mm": config.rain_threshold_mm,
            "models": list(config.models),
        },
        "period": {
            "first_valid": iso_z(first_valid) if first_valid else None,
            "last_valid": iso_z(last_valid) if last_valid else None,
        },
        "results": results,
        "sources": {
            "forecasts": "Open-Meteo.com (CC BY 4.0)",
            "observations": "GeoSphere Austria, TAWES raw data (CC BY 4.0)",
        },
    }


# --- text output -----------------------------------------------------------


def _fmt(value, template="{:.2f}", missing="–"):
    return missing if value is None else template.format(value)


def _percent(value):
    return _fmt(None if value is None else value * 100, "{:.0f} %")


def render_markdown(result: dict, config: Config) -> str:
    place_names = {p.id: p.name for p in config.places}
    place_names[ALL_PLACES] = "Beide Orte zusammen"
    lines = [
        "# Modell-Trefferquote",
        "",
        f"Stand: {result['generated_at']} (UTC)",
    ]
    period = result["period"]
    if not result["results"]:
        lines += [
            "",
            "Noch keine auswertbaren Daten. Es braucht Prognosen **und** die passenden Messwerte; "
            "nach dem ersten Tag erscheinen hier die ersten Zahlen.",
        ]
        return "\n".join(lines) + "\n"

    lines += [
        f"Ausgewertete Stunden: {period['first_valid']} bis {period['last_valid']}",
        "",
        "Fehler = Prognose minus Messung. **MAE** = mittlerer Betrag des Fehlers (kleiner ist besser), "
        "**Bias** = mittlerer Fehler mit Vorzeichen (positiv = Modell zu warm / zu nass). "
        f"\"Regen\" = mindestens {result['settings']['rain_threshold_mm']} mm in der Stunde. "
        "**Treffer** = Anteil der Stunden mit richtigem Ja/Nein. "
        "Wichtig: Weil es meist trocken ist, liegt auch ein Modell, das nie Regen sagt, schon bei ca. "
        "\"1 − Regenanteil\"; vergleiche deshalb mit der Spalte **Regenanteil**.",
        "",
        "Vorlaufzeit = Zeit zwischen Abruf und Gültigkeitszeitpunkt der Prognose.",
    ]

    for scope in [p.id for p in config.places] + [ALL_PLACES]:
        scope_rows = [r for r in result["results"] if r["place"] == scope]
        if not scope_rows:
            continue
        lines += ["", f"## {place_names[scope]}"]
        for bucket in result["settings"]["lead_buckets_hours"]:
            rows = [r for r in scope_rows if r["lead_hours"] == bucket]
            if not rows:
                continue
            hours = max(r["rain"]["n"] for r in rows)
            warn = " (noch wenig Daten, Zahlen sind unsicher)" if hours < MIN_RELIABLE_HOURS else ""
            lines += [
                "",
                f"### Vorlaufzeit ca. {bucket:g} h{warn}",
                "",
                "| Modell | Temp. MAE | Temp. Bias | Regen: Treffer | Regenanteil | Regen erkannt | Fehlalarm | Niederschlag MAE | Wind MAE | Stunden |",
                "|---|---|---|---|---|---|---|---|---|---|",
            ]
            for r in sorted(rows, key=lambda r: (r["temp"]["mae_c"] is None, r["temp"]["mae_c"] or 0)):
                lines.append(
                    "| {model} | {tmae} | {tbias} | {acc} | {share} | {det} | {far} | {pmae} | {wmae} | {n} |".format(
                        model=r["model"],
                        tmae=_fmt(r["temp"]["mae_c"], "{:.2f} °C"),
                        tbias=_fmt(r["temp"]["bias_c"], "{:+.2f} °C"),
                        acc=_percent(r["rain"]["accuracy"]),
                        share=_percent(r["rain"]["observed_rain_share"]),
                        det=_percent(r["rain"]["rain_detected"]),
                        far=_percent(r["rain"]["false_alarm_ratio"]),
                        pmae=_fmt(r["precip"]["mae_mm"], "{:.2f} mm"),
                        wmae=_fmt(r["wind"]["mae_kmh"], "{:.1f} km/h"),
                        n=r["rain"]["n"],
                    )
                )
    lines += [
        "",
        "---",
        "Datenquellen: Prognosen von Open-Meteo.com (CC BY 4.0); Messwerte von GeoSphere Austria, "
        "TAWES-Rohdaten (CC BY 4.0, ungeprüft).",
    ]
    return "\n".join(lines) + "\n"


def run(config: Config, data_dir: Path, *, now: datetime | None = None) -> tuple[dict, str]:
    """Evaluate everything stored in data_dir and write evaluation/latest.json + summary.md."""
    result = evaluate(store.read_forecasts(data_dir), store.read_observations(data_dir), config, now=now)
    markdown = render_markdown(result, config)
    out = Path(data_dir) / "evaluation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "latest.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown, encoding="utf-8")
    return result, markdown
