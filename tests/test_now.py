from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from wetter import now as now_mod
from wetter.config import load_config
from wetter.models import ObservationRow

ROOT = Path(__file__).resolve().parent.parent
UTC = timezone.utc


@pytest.fixture()
def wien():
    return load_config(ROOT / "config.json").places[0]  # stations 11034 (primary), 11035


def row(station, hhmm, *, temp=None, rr=None, wind=None, rh=None, gust=None, place="wien", day=14):
    h, m = divmod(hhmm, 100)
    return ObservationRow(
        observed_at=datetime(2026, 12, day, h, m, tzinfo=UTC),
        place=place,
        station_id=station,
        temp_c=temp,
        precip_mm=rr,
        wind_kmh=wind,
        humidity_pct=rh,
        gust_kmh=gust,
    )


# Real measurements of WIEN-INNERE STADT on 2026-12-14 (it was raining): time, T, RR per 10 min, wind, RH
REAL = [
    (910, 6.8, 0.2, 21.6, 82), (920, 6.8, 0.2, 23.4, 82), (930, 6.8, 0.3, 19.1, 83),
    (940, 6.7, 0.4, 15.5, 85), (950, 6.4, 0.7, 19.1, 84), (1000, 6.0, 0.8, 17.3, 86),
    (1010, 5.8, 0.5, 18.4, 85), (1020, 5.7, 0.3, 18.4, 85), (1030, 5.3, 0.2, 18.7, 84),
    (1040, 5.0, 0.2, 19.1, 85),
]


def real_rows():
    return [row("11034", t, temp=T, rr=rr, wind=w, rh=rh) for t, T, rr, w, rh in REAL]


def conditions(wien, rows, at, **kw):
    kw.setdefault("max_age_minutes", 40)
    kw.setdefault("rain_threshold_mm", 0.1)
    return now_mod.current_conditions(wien, rows, at, **kw)


def test_distance_to_the_station_matches_the_documented_value(wien):
    inner_city = wien.stations[0]
    assert now_mod.distance_km(wien.lat, wien.lon, inner_city.lat, inner_city.lon) == pytest.approx(1.2, abs=0.1)
    hohe_warte = wien.stations[1]
    assert now_mod.distance_km(wien.lat, wien.lon, hohe_warte.lat, hohe_warte.lon) == pytest.approx(4.7, abs=0.1)


def test_real_rain_situation(wien):
    result = conditions(wien, real_rows(), datetime(2026, 12, 14, 10, 47, tzinfo=UTC))
    assert result["available"] and not result["stale"]
    assert result["observed_at"] == "2026-12-14T10:40:00Z"
    assert result["age_minutes"] == 7
    assert result["station"] == {"id": "11034", "name": "WIEN-INNERE STADT", "distance_km": 1.2, "altitude_m": 177.0}
    assert (result["temp_c"], result["humidity_pct"], result["wind_kmh"]) == (5.0, 85, 19.1)
    assert result["precip_last_30min_mm"] == 0.7  # 0.3 + 0.2 + 0.2
    assert result["precip_last_hour_mm"] == 2.7  # 0.7 + 0.8 + 0.5 + 0.3 + 0.2 + 0.2 (09:50 .. 10:40)
    assert result["raining_now"] is True
    assert result["substitutions"] == {}


def test_dry_when_the_last_half_hour_has_no_rain(wien):
    rows = [row("11034", t, temp=8.0, rr=0.0) for t in (1010, 1020, 1030, 1040)]
    assert conditions(wien, rows, datetime(2026, 12, 14, 10, 45, tzinfo=UTC))["raining_now"] is False


def test_raining_is_unknown_without_complete_precipitation_data(wien):
    rows = [row("11034", t, temp=8.0) for t in (1020, 1030, 1040)]  # temperature only
    result = conditions(wien, rows, datetime(2026, 12, 14, 10, 45, tzinfo=UTC))
    assert result["raining_now"] is None and result["precip_last_30min_mm"] is None


def test_old_primary_station_is_replaced_by_a_fresh_one(wien):
    rows = [row("11034", 800, temp=3.0, rr=0.0)] + [row("11035", t, temp=6.0, rr=0.0) for t in (1020, 1030, 1040)]
    result = conditions(wien, rows, datetime(2026, 12, 14, 10, 45, tzinfo=UTC))
    assert result["station"]["id"] == "11035"
    assert result["temp_c"] == 6.0 and result["stale"] is False


def test_single_missing_values_come_from_the_next_station(wien):
    # primary station has temperature but no wind; Hohe Warte has wind at the same time
    rows = [row("11034", t, temp=6.0, rr=0.0) for t in (1020, 1030, 1040)]
    rows.append(row("11035", 1040, temp=5.0, wind=30.0, gust=55.0))
    result = conditions(wien, rows, datetime(2026, 12, 14, 10, 45, tzinfo=UTC))
    assert result["temp_c"] == 6.0
    assert result["wind_kmh"] == 30.0
    assert result["substitutions"]["wind_kmh"]["id"] == "11035"
    assert "temp_c" not in result["substitutions"]


def test_stale_data_is_flagged_and_very_old_data_is_hidden(wien):
    rows = [row("11034", t, temp=6.0, rr=0.0) for t in (1020, 1030, 1040)]
    stale = conditions(wien, rows, datetime(2026, 12, 14, 11, 40, tzinfo=UTC))  # 60 min old
    assert stale["available"] and stale["stale"] and stale["age_minutes"] == 60
    gone = conditions(wien, rows, datetime(2026, 12, 14, 14, 0, tzinfo=UTC))  # 200 min old
    assert gone == {"available": False, "reason": "measurements older than 3 hours"}


def test_no_measurements_at_all(wien):
    assert conditions(wien, [], datetime(2026, 12, 14, 10, 45, tzinfo=UTC))["available"] is False


def test_other_places_are_ignored(wien):
    rows = [row("11350", 1040, temp=1.0, place="salzburg")]
    assert conditions(wien, rows, datetime(2026, 12, 14, 10, 45, tzinfo=UTC))["available"] is False
