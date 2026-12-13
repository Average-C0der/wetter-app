import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from wetter import collect, geosphere, openmeteo, store
from wetter.config import load_config

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
UTC = timezone.utc

# Fixture hours are 2026-12-15 16:00..23:00 UTC; observations 2026-12-13 18:00..20:00.
NOW = datetime(2026, 12, 15, 15, 20, tzinfo=UTC)


@pytest.fixture()
def config():
    return load_config(ROOT / "config.json")


@pytest.fixture()
def fixtures():
    return {
        "forecast": json.loads((FIXTURES / "openmeteo_wien_tail.json").read_text(encoding="utf-8")),
        "observations": json.loads((FIXTURES / "geosphere_tawes.json").read_text(encoding="utf-8")),
    }


def fake_get_json(fixtures, fail_forecast_for=None, fail_observations=False):
    calls = []

    def get_json(url, params=None, **kwargs):
        calls.append((url, params))
        if url == openmeteo.BASE_URL:
            if fail_forecast_for and params["latitude"] == fail_forecast_for:
                raise http_error("forecast down")
            return fixtures["forecast"]
        if url == geosphere.URL:
            if fail_observations:
                raise http_error("geosphere down")
            return fixtures["observations"]
        raise AssertionError(f"unexpected URL {url}")

    get_json.calls = calls
    return get_json


def http_error(message):
    from wetter.http import HttpError

    return HttpError(message)


def test_collects_forecasts_and_observations(config, fixtures, tmp_path):
    get_json = fake_get_json(fixtures)
    result = collect.collect(config, tmp_path, now=NOW, get_json=get_json)

    assert result.ok, result.errors
    # 2 places x (8 + 6 + 8 + 8 model hours); the same fixture answers both places
    assert result.forecast_rows == 2 * 30
    assert result.observation_rows == 4 * 13
    assert len(list(store.read_forecasts(tmp_path))) == 60
    assert {r.place for r in store.read_forecasts(tmp_path)} == {"wien", "salzburg"}
    assert len(get_json.calls) == 3  # one forecast call per place, one for all stations


def test_requests_use_configured_places_and_stations(config, fixtures, tmp_path):
    get_json = fake_get_json(fixtures)
    collect.collect(config, tmp_path, now=NOW, get_json=get_json)

    forecast_calls = [p for url, p in get_json.calls if url == openmeteo.BASE_URL]
    assert {(p["latitude"], p["longitude"]) for p in forecast_calls} == {(48.2082, 16.3738), (47.8095, 13.055)}
    (obs_params,) = [p for url, p in get_json.calls if url == geosphere.URL]
    assert obs_params["station_ids"] == "11034,11035,11350,11150"


def test_second_run_does_not_duplicate_observations(config, fixtures, tmp_path):
    get_json = fake_get_json(fixtures)
    collect.collect(config, tmp_path, now=NOW, get_json=get_json)
    second = collect.collect(config, tmp_path, now=NOW + timedelta(hours=3), get_json=get_json)
    assert second.observation_rows == 0
    assert len(list(store.read_observations(tmp_path))) == 4 * 13


def test_one_failing_place_does_not_lose_the_rest(config, fixtures, tmp_path):
    get_json = fake_get_json(fixtures, fail_forecast_for=48.2082)  # Wien
    result = collect.collect(config, tmp_path, now=NOW, get_json=get_json)

    assert not result.ok
    assert any("wien" in e and "forecast failed" in e for e in result.errors)
    assert {r.place for r in store.read_forecasts(tmp_path)} == {"salzburg"}
    assert result.observation_rows == 4 * 13  # observations unaffected


def test_failing_observations_do_not_lose_forecasts(config, fixtures, tmp_path):
    result = collect.collect(config, tmp_path, now=NOW, get_json=fake_get_json(fixtures, fail_observations=True))
    assert not result.ok
    assert result.forecast_rows == 60
    assert any("observations failed" in e for e in result.errors)


def test_a_model_that_disappears_is_reported(config, fixtures, tmp_path):
    for key in [k for k in fixtures["forecast"]["hourly"] if k.endswith("icon_eu")]:
        del fixtures["forecast"]["hourly"][key]
    result = collect.collect(config, tmp_path, now=NOW, get_json=fake_get_json(fixtures))
    assert not result.ok
    assert sum("icon_eu" in e for e in result.errors) == 2  # once per place
    assert {r.model for r in store.read_forecasts(tmp_path)} == {"geosphere_claef_austria", "icon_d2", "ecmwf_ifs"}


class TestObservationWindow:
    def test_default_is_the_configured_window(self, config, tmp_path):
        start, end = collect.observation_window(config, tmp_path, NOW)
        assert (start, end) == (NOW - timedelta(hours=8), NOW)

    def test_reaches_back_to_the_last_stored_value_after_an_outage(self, config, fixtures, tmp_path):
        collect.collect(config, tmp_path, now=NOW, get_json=fake_get_json(fixtures))  # newest obs: 2026-12-13 20:00
        later = NOW + timedelta(days=1)
        start, _ = collect.observation_window(config, tmp_path, later)
        assert start == datetime(2026, 12, 13, 19, 0, tzinfo=UTC)

    def test_backfill_is_capped(self, config, fixtures, tmp_path):
        collect.collect(config, tmp_path, now=NOW, get_json=fake_get_json(fixtures))
        much_later = NOW + timedelta(days=30)
        start, _ = collect.observation_window(config, tmp_path, much_later)
        assert start == much_later - timedelta(hours=config.observation_max_backfill_hours)
