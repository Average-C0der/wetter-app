"""Model agreement, a one-sentence German summary and a clothing hint.

Everything here is plain, deterministic rules (no AI), so the sentence can be
traced back to the numbers. The rules, in short:

* Per forecast hour, each model "votes" rain if it forecasts at least the rain
  threshold. Rain is "likely" when a strict majority votes rain (3 of 4),
  "possible" when some but not a majority do (1-2 of 4), else "dry".
* The next 15-minute slots take their state from the INCA nowcast while it
  reaches (about 3 h), after that from the hourly model votes.
* Whether it rains right now comes from the station measurement.
* The clothing hint uses the median temperature of the next hours; the
  thresholds are fixed defaults (a personal "feels like" profile comes later).
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable
from zoneinfo import ZoneInfo

from .models import ForecastRow
from .nowcast import Nowcast

VIENNA = ZoneInfo("Europe/Vienna")
SLOT = timedelta(minutes=15)
HOUR = timedelta(hours=1)

HEAVY_RAIN_MM_PER_HOUR = 1.0  # forecast median of the rainy hours
HEAVY_OBSERVED_MM_PER_HOUR = 2.0  # measured in the last hour
STRONG_GUST_KMH = 50.0
STORM_GUST_KMH = 60.0


def floor_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def clock(dt: datetime) -> str:
    """Vienna wall-clock time in 24 h style: '17 Uhr', '17:15 Uhr' or 'Mitternacht'."""
    local = dt.astimezone(VIENNA)
    if local.minute == 0:
        return "Mitternacht" if local.hour == 0 else f"{local.hour} Uhr"
    return f"{local.hour}:{local.minute:02d} Uhr"


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 2) if values else None


# --- model agreement per hour ------------------------------------------------


@dataclass(frozen=True)
class HourConsensus:
    label: datetime  # the hour ENDS at this time (Open-Meteo convention)
    models_n: int  # models that deliver precipitation for this hour
    rain_votes: int
    temp_median: float | None
    precip_median: float | None
    wind_median: float | None
    gust_max: float | None

    @property
    def rain_class(self) -> str:
        if self.models_n == 0:
            return "unknown"
        if self.rain_votes == 0:
            return "dry"
        return "rain" if self.rain_votes * 2 > self.models_n else "possible"


def latest_by_model(rows: Iterable[ForecastRow]) -> dict[str, dict[datetime, ForecastRow]]:
    """Only the rows of each model's newest fetch, keyed by valid time."""
    rows = list(rows)
    newest: dict[str, datetime] = {}
    for row in rows:
        newest[row.model] = max(newest.get(row.model, row.fetched_at), row.fetched_at)
    result: dict[str, dict[datetime, ForecastRow]] = {}
    for row in rows:
        if row.fetched_at == newest[row.model]:
            result.setdefault(row.model, {})[row.valid_at] = row
    return result


def hourly_consensus(
    latest: dict[str, dict[datetime, ForecastRow]], now: datetime, hours: int, rain_threshold_mm: float
) -> list[HourConsensus]:
    first = floor_hour(now) + HOUR
    result = []
    for i in range(hours):
        label = first + i * HOUR
        rows = [by_time[label] for by_time in latest.values() if label in by_time]
        precip = [r.precip_mm for r in rows if r.precip_mm is not None]
        temps = [r.temp_c for r in rows if r.temp_c is not None]
        winds = [r.wind_kmh for r in rows if r.wind_kmh is not None]
        gusts = [r.gust_kmh for r in rows if r.gust_kmh is not None]
        result.append(
            HourConsensus(
                label=label,
                models_n=len(precip),
                rain_votes=sum(1 for p in precip if p >= rain_threshold_mm - 1e-9),
                temp_median=_median(temps),
                precip_median=_median(precip),
                wind_median=_median(winds),
                gust_max=max(gusts) if gusts else None,
            )
        )
    return result


def agreement(raining_now: bool | None, consensus: list[HourConsensus]) -> dict:
    """How much do the models agree? Expressed as 'x of y models', never as a percentage."""
    known = [c for c in consensus if c.models_n > 0]
    if not known:
        return {"text": "Keine Modelldaten", "rain_votes": None, "models": 0, "hour_start": None}
    if raining_now:
        c = known[0]
        text = f"Nächste Stunde: {c.rain_votes} von {c.models_n} Modellen sagen Regen"
        return {"text": text, "rain_votes": c.rain_votes, "models": c.models_n, "hour_start": _iso(c.label - HOUR)}
    wet = next((c for c in known if c.rain_votes > 0), None)
    if wet is not None:
        start = (wet.label - HOUR).astimezone(VIENNA).hour
        end = wet.label.astimezone(VIENNA).hour
        text = f"{wet.rain_votes} von {wet.models_n} Modellen sagen Regen (zwischen {start} und {end} Uhr)"
        return {"text": text, "rain_votes": wet.rain_votes, "models": wet.models_n, "hour_start": _iso(wet.label - HOUR)}
    n = max(c.models_n for c in known)
    who = f"Alle {n} Modelle sagen" if n > 1 else "Das einzige verfügbare Modell sagt"
    return {"text": f"{who} trocken (bis {clock(known[-1].label)})", "rain_votes": 0, "models": n, "hour_start": None}


def _iso(dt: datetime) -> str:
    from .timeutil import iso_z

    return iso_z(dt)


# --- 15-minute timeline ------------------------------------------------------


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime
    state: str  # rain | possible | dry | unknown
    source: str = "models"  # "nowcast" (INCA, first ~3 h) or "models" (hourly votes)


def build_slots(
    now: datetime,
    horizon_hours: float,
    consensus: list[HourConsensus],
    nowcast: Nowcast | None,
    nowcast_rain_mm: float,
) -> list[Slot]:
    by_label = {c.label: c for c in consensus}
    steps = {s.valid_at: s for s in nowcast.steps} if nowcast else {}
    start = now.replace(minute=(now.minute // 15) * 15, second=0, microsecond=0)
    limit = now + timedelta(hours=horizon_hours)
    slots: list[Slot] = []
    while start < limit:
        end = start + SLOT
        if end > now:
            step = steps.get(end)
            source = "models"
            if step is not None and step.rr_mm is not None:
                state = "rain" if step.rr_mm >= nowcast_rain_mm - 1e-9 else "dry"
                source = "nowcast"
            else:
                label = end if end.minute == 0 else floor_hour(end) + HOUR
                cons = by_label.get(label)
                state = cons.rain_class if cons else "unknown"
            slots.append(Slot(start, end, state, source))
        start = end
    return slots


# --- sentence ----------------------------------------------------------------


def _round5(minutes: float) -> int:
    return max(5, 5 * round(minutes / 5))


def rain_clause(now: datetime, raining_now: bool | None, slots: list[Slot], horizon_hours: float) -> tuple[str, str]:
    """Returns (text, kind). `kind` is a short code that tests and the app can use."""
    known = [s for s in slots if s.state != "unknown"]
    if not known and raining_now is not True:
        return "Keine aktuellen Vorhersagedaten", "no_data"
    if not known:
        return "Es regnet gerade", "raining"

    raining = raining_now if raining_now is not None else slots[0].state == "rain"

    if raining:
        end_index = next((i for i, s in enumerate(slots) if s.state != "rain"), None)
        if end_index is None:
            return f"Es regnet, laut Vorhersage mindestens bis {clock(slots[-1].end)}", "rain_continues"
        end = slots[end_index]
        previous = slots[end_index - 1] if end_index > 0 else None
        if end.source == "models" and previous is not None and previous.source == "nowcast":
            # Hand-over from nowcast to models: the nowcast still shows rain in its last step, and the
            # models cannot tell us when it stops. Do not claim an end that nobody knows.
            return f"Es regnet noch bis mindestens {clock(end.start)}", "rain_continues"
        minutes = (end.start - now).total_seconds() / 60
        if minutes <= 20:
            return "Regen hört gleich auf", "rain_ends_soon"
        if minutes <= 60:
            return f"Regen hört in ca. {_round5(minutes)} Min auf", "rain_ends_soon"
        if end.state == "unknown":
            return f"Es regnet noch bis mindestens {clock(end.start)}", "rain_continues"
        return f"Es regnet noch bis ca. {clock(end.start)}, danach meist trocken", "rain_ends_later"

    start = next((s for s in slots if s.state == "rain"), None)
    if start is not None:
        minutes = (start.start - now).total_seconds() / 60
        if minutes <= 20:
            return "Regen beginnt gleich", "rain_soon"
        if minutes <= 60:
            return f"Regen beginnt in ca. {_round5(minutes)} Min", "rain_soon"
        return f"Trocken bis {clock(start.start)}, danach Regen", "rain_later"

    possible = next((s for s in slots if s.state == "possible"), None)
    if possible is not None:
        minutes = (possible.start - now).total_seconds() / 60
        if minutes <= 20:
            return "Meist trocken, aber Regen ist möglich", "rain_possible"
        return f"Meist trocken, ab {clock(possible.start)} ist Regen möglich", "rain_possible"

    unknown = next((s for s in slots if s.state == "unknown"), None)
    if unknown is not None:
        return f"Bis {clock(unknown.start)} trocken", "dry"
    return f"Die nächsten {int(horizon_hours)} Stunden trocken", "dry"


def clothing(temp_c: float) -> str:
    if temp_c < 0:
        return "Winterjacke"
    if temp_c < 7:
        return "warme Jacke"
    if temp_c < 14:
        return "Jacke"
    if temp_c < 20:
        return "leichte Jacke"
    return "T-Shirt"


def advice(
    t_ref: float | None, t_min: float | None, rain: bool, heavy: bool, gust_max: float | None
) -> str | None:
    if t_ref is None:
        return None
    gust = gust_max or 0.0
    base = clothing(t_ref)
    if not rain:
        text = f"{base} reicht"
    elif heavy:
        text = "Regenjacke statt Schirm" if gust >= STRONG_GUST_KMH else "Regenjacke oder Schirm"
    elif base == "T-Shirt":
        text = "dünne Regenjacke mitnehmen"
    else:
        text = f"{base} reicht"
    if t_min is not None and t_min <= 0:
        text += ", Frost möglich"
    if gust >= STORM_GUST_KMH:
        text += ", Sturmböen"
    return text


def summarize(
    now: datetime,
    *,
    raining_now: bool | None,
    obs_temp_c: float | None,
    obs_gust_kmh: float | None,
    obs_precip_hour_mm: float | None,
    consensus: list[HourConsensus],
    slots: list[Slot],
    horizon_hours: float,
) -> dict:
    window_end = now + timedelta(hours=horizon_hours) + HOUR
    near = [c for c in consensus if c.label <= window_end]

    temps = ([obs_temp_c] if obs_temp_c is not None else []) + [c.temp_median for c in near if c.temp_median is not None]
    t_ref = _median(temps)
    t_min = min(temps) if temps else None
    gusts = ([obs_gust_kmh] if obs_gust_kmh is not None else []) + [c.gust_max for c in near if c.gust_max is not None]
    gust_max = max(gusts) if gusts else None

    rain_expected = raining_now is True or any(s.state == "rain" for s in slots)
    heavy = any(
        c.rain_class == "rain" and (c.precip_median or 0) >= HEAVY_RAIN_MM_PER_HOUR for c in near
    ) or (obs_precip_hour_mm or 0) >= HEAVY_OBSERVED_MM_PER_HOUR

    clause, kind = rain_clause(now, raining_now, slots, horizon_hours)
    hint = advice(t_ref, t_min, rain_expected, heavy, gust_max)
    text = f"{clause}, {hint}." if hint else f"{clause}."
    return {
        "text": text,
        "rain": clause,
        "kind": kind,
        "advice": hint,
        "agreement": agreement(raining_now, near),
    }
