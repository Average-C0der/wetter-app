import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from wetter import openmeteo
from wetter.config import load_config

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = Path(__file__).parent / "fixtures" / "openmeteo_wien_tail.json"
MODELS = ("geosphere_claef_austria", "icon_d2", "icon_eu", "ecmwf_ifs")

# The fixture covers 2026-12-15 16:00 .. 23:00 UTC.
FETCHED = datetime(2026, 12, 15, 15, 20, tzinfo=timezone.utc)


@pytest.fixture()
def raw():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def parse(raw, models=MODELS, horizon=54, fetched=FETCHED):
    return openmeteo.parse_forecast(
        raw, place_id="wien", models=models, fetched_at=fetched, horizon_hours=horizon
    )


def test_request_parameters():
    place = load_config(ROOT / "config.json").places[0]
    params = openmeteo.build_params(place, MODELS)
    assert params["models"] == "geosphere_claef_austria,icon_d2,icon_eu,ecmwf_ifs"
    assert params["timeformat"] == "unixtime"
    assert params["timezone"] == "GMT"
    assert params["wind_speed_unit"] == "kmh"
    assert (params["latitude"], params["longitude"]) == (48.2082, 16.3738)
    assert set(params["hourly"].split(",")) == set(openmeteo.HOURLY_VARIABLES)


def test_parses_all_models_and_skips_null_tail(raw):
    rows, missing = parse(raw)
    assert missing == []
    per_model = {m: [r for r in rows if r.model == m] for m in MODELS}
    # icon_d2 is null for the last two hours (48 h model), the others have 8 hours
    assert {m: len(r) for m, r in per_model.items()} == {
        "geosphere_claef_austria": 8,
        "icon_d2": 6,
        "icon_eu": 8,
        "ecmwf_ifs": 8,
    }


def test_values_are_assigned_to_the_right_model_and_hour(raw):
    rows, _ = parse(raw)
    first = {r.model: r for r in rows if r.valid_at.hour == 16}
    assert first["geosphere_claef_austria"].temp_c == 8.7
    assert first["icon_d2"].temp_c == 9.1
    assert first["icon_eu"].wind_kmh == 10.4
    assert first["ecmwf_ifs"].gust_kmh == 29.9
    assert first["geosphere_claef_austria"].precip_mm == 0.0
    assert first["icon_d2"].cloud_pct == 100

    claef_17 = next(r for r in rows if r.model == "geosphere_claef_austria" and r.valid_at.hour == 17)
    assert claef_17.precip_mm == 0.1
    assert claef_17.valid_at == datetime(2026, 12, 15, 17, tzinfo=timezone.utc)
    assert claef_17.fetched_at == FETCHED
    assert claef_17.place == "wien"


def test_horizon_limits_rows(raw):
    rows, _ = parse(raw, horizon=3)  # 16:00, 17:00, 18:00 are within 3 h of 15:20
    assert {r.valid_at.hour for r in rows} == {16, 17, 18}


def test_past_hours_are_dropped(raw):
    late = datetime(2026, 12, 15, 20, 30, tzinfo=timezone.utc)
    rows, _ = parse(raw, fetched=late)
    assert {r.valid_at.hour for r in rows} == {21, 22, 23}


def test_missing_model_is_reported_not_fatal(raw):
    rows, missing = parse(raw, models=MODELS + ("geosphere_arome_austria",))
    assert missing == ["geosphere_arome_austria"]
    assert len(rows) == 30  # the four real models still parsed


def test_single_model_without_suffix(raw):
    hourly = {"time": raw["hourly"]["time"]}
    for variable in openmeteo.HOURLY_VARIABLES:
        hourly[variable] = raw["hourly"][f"{variable}_icon_eu"]
    rows, missing = parse({"hourly": hourly}, models=("icon_eu",))
    assert missing == []
    assert len(rows) == 8 and rows[0].temp_c == 8.5


def test_response_without_hourly_is_an_error():
    with pytest.raises(ValueError):
        parse({"error": True, "reason": "something"})
