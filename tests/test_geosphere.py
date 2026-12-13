import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from wetter import geosphere

FIXTURE = Path(__file__).parent / "fixtures" / "geosphere_tawes.json"
STATION_TO_PLACE = {"11034": "wien", "11035": "wien", "11350": "salzburg", "11150": "salzburg"}


@pytest.fixture()
def raw():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def by_station(rows):
    out = {}
    for row in rows:
        out.setdefault(row.station_id, []).append(row)
    return out


def test_request_parameters():
    start = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
    end = datetime(2026, 12, 13, 18, 20, 59, tzinfo=timezone.utc)
    params = geosphere.build_params(["11034", "11350"], start, end)
    assert params["station_ids"] == "11034,11350"
    assert params["start"] == "2026-12-13T10:00"
    assert params["end"] == "2026-12-13T18:20"
    assert params["parameters"] == "TL,RR,FF,FFAM,FFX,RF,P,SO,GLOW"
    assert params["output_format"] == "geojson"


def test_parses_four_stations_with_13_timestamps(raw):
    rows = geosphere.parse_observations(raw, STATION_TO_PLACE)
    grouped = by_station(rows)
    assert set(grouped) == {"11034", "11035", "11150", "11350"}
    assert all(len(v) == 13 for v in grouped.values())
    assert {r.place for r in grouped["11034"]} == {"wien"}
    assert {r.place for r in grouped["11150"]} == {"salzburg"}


def test_timestamps_are_utc_and_ten_minutes_apart(raw):
    rows = by_station(geosphere.parse_observations(raw, STATION_TO_PLACE))["11034"]
    assert rows[0].observed_at == datetime(2026, 12, 13, 18, 0, tzinfo=timezone.utc)
    assert rows[-1].observed_at == datetime(2026, 12, 13, 20, 0, tzinfo=timezone.utc)
    gaps = {(b.observed_at - a.observed_at).seconds for a, b in zip(rows, rows[1:])}
    assert gaps == {600}


def test_values_and_unit_conversion(raw):
    first = by_station(geosphere.parse_observations(raw, STATION_TO_PLACE))["11034"][0]
    assert first.temp_c == 7.3
    assert first.precip_mm == 0.0
    assert first.wind_kmh == 18.4  # FFAM 5.1 m/s * 3.6
    assert first.gust_kmh == 36.4  # FFX 10.1 m/s * 3.6
    assert first.humidity_pct == 74.0
    assert first.pressure_hpa == 989.6


def test_wind_falls_back_to_ff_when_ffam_is_missing(raw):
    # Salzburg-Flughafen delivers no FFAM; FF is 3.1 m/s at 18:00
    first = by_station(geosphere.parse_observations(raw, STATION_TO_PLACE))["11150"][0]
    assert first.wind_kmh == 11.2
    assert first.global_w_m2 is None  # no radiation sensor
    assert first.temp_c == 2.3


def test_unconfigured_stations_are_ignored(raw):
    rows = geosphere.parse_observations(raw, {"11034": "wien"})
    assert {r.station_id for r in rows} == {"11034"}


def test_intervals_without_any_value_are_skipped(raw):
    for feature in raw["features"]:
        for parameter in feature["properties"]["parameters"].values():
            parameter["data"][0] = None  # first timestamp: nothing delivered yet
    rows = geosphere.parse_observations(raw, STATION_TO_PLACE)
    assert all(r.observed_at.minute != 0 or r.observed_at.hour != 18 for r in rows)
    assert len(rows) == 4 * 12


def test_malformed_response_is_an_error():
    with pytest.raises(ValueError):
        geosphere.parse_observations({"detail": "nope"}, STATION_TO_PLACE)
