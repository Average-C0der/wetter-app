import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from wetter import build, geosphere, nowcast, store
from wetter.config import load_config
from wetter.http import HttpError
from wetter.models import ForecastRow

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
UTC = timezone.utc
NOW = datetime(2026, 12, 14, 10, 47, tzinfo=UTC)
MODELS = ("geosphere_claef_austria", "icon_d2", "icon_eu", "ecmwf_ifs")

# Real Wien-Innere-Stadt measurements, 14 Dec 2026 (it was raining): time, T, RR per 10 min, wind, RH
REAL = [
    (910, 6.8, 0.2, 21.6, 82), (920, 6.8, 0.2, 23.4, 82), (930, 6.8, 0.3, 19.1, 83),
    (940, 6.7, 0.4, 15.5, 85), (950, 6.4, 0.7, 19.1, 84), (1000, 6.0, 0.8, 17.3, 86),
    (1010, 5.8, 0.5, 18.4, 85), (1020, 5.7, 0.3, 18.4, 85), (1030, 5.3, 0.2, 18.7, 84),
    (1040, 5.0, 0.2, 19.1, 85),
]


@pytest.fixture()
def config():
    return load_config(ROOT / "config.json")


def geosphere_response():
    """A TAWES GeoJSON answer for station 11034 built from the real measurements above."""
    stamps = [f"2026-12-14T{t // 100:02d}:{t % 100:02d}+00:00" for t, *_ in REAL]
    column = lambda i: [r[i] for r in REAL]  # noqa: E731
    param = lambda name, data: {"name": name, "unit": "", "data": data}  # noqa: E731
    return {
        "timestamps": stamps,
        "features": [{"properties": {"station": "11034", "parameters": {
            "TL": param("TL", column(1)), "RR": param("RR", column(2)),
            "FFAM": param("FFAM", [round(v / 3.6, 2) for v in column(3)]), "RF": param("RF", column(4)),
        }}}],
    }


def fake_get_json(*, fail_observations=False, fail_nowcast=False, nowcast_reference=None):
    calls = []

    def get_json(url, params=None, **kwargs):
        calls.append(url)
        if url == geosphere.URL:
            if fail_observations:
                raise HttpError("geosphere down")
            return geosphere_response()
        if url == nowcast.URL:
            if fail_nowcast:
                raise HttpError("nowcast down")
            raw = json.loads((FIXTURES / "nowcast_wien.json").read_text())
            if nowcast_reference:
                raw["reference_time"] = nowcast_reference
            return raw
        raise AssertionError(f"unexpected url {url}")

    get_json.calls = calls
    return get_json


def store_models_without_rain(data_dir, fetched=datetime(2026, 12, 14, 10, 0, tzinfo=UTC)):
    """Stored forecasts of all four models for 11:00..23:00 UTC: dry, 6 degC (the models missed the rain)."""
    rows = [
        ForecastRow(fetched_at=fetched, place=place, model=model, valid_at=datetime(2026, 12, 14, h, tzinfo=UTC),
                    temp_c=6.0, precip_mm=0.0, wind_kmh=15.0, gust_kmh=30.0, cloud_pct=100.0)
        for place in ("wien", "salzburg") for model in MODELS for h in range(11, 24)
    ]
    store.append_forecasts(data_dir, rows)


def read(out, place):
    return json.loads((out / place / "weather.json").read_text(encoding="utf-8"))


def test_writes_one_weather_json_per_place(config, tmp_path):
    store_models_without_rain(tmp_path / "data")
    result = build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW, get_json=fake_get_json())
    assert result.places == ["wien", "salzburg"]
    assert (tmp_path / "out" / "wien" / "weather.json").exists()
    assert (tmp_path / "out" / "salzburg" / "weather.json").exists()


def test_the_real_rain_situation_end_to_end(config, tmp_path):
    store_models_without_rain(tmp_path / "data")
    build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW, get_json=fake_get_json())
    doc = read(tmp_path / "out", "wien")

    assert doc["schema"] == 1 and doc["generated_at"] == "2026-12-14T10:47:00Z"
    assert doc["place"]["name"] == "Wien"

    now = doc["now"]
    assert now["available"] and now["raining_now"] is True
    assert now["station"] == {"id": "11034", "name": "WIEN-INNERE STADT", "distance_km": 1.2, "altitude_m": 177.0}
    assert (now["temp_c"], now["age_minutes"], now["precip_last_hour_mm"]) == (5.0, 7, 2.7)
    assert now["wind_kmh"] == 19.1

    # The models say dry but it rains: the sentence follows the measurement and the nowcast,
    # and the model agreement is shown as it is (0 of 4).
    assert doc["summary"]["text"] == "Es regnet noch bis mindestens 14:30 Uhr, Regenjacke oder Schirm."
    assert doc["summary"]["agreement"]["text"] == "Nächste Stunde: 0 von 4 Modellen sagen Regen"
    assert doc["nowcast"]["reference_time"] == "2026-12-14T10:30:00Z" and len(doc["nowcast"]["steps"]) == 12
    assert doc["problems"] == []
    assert "CC BY 4.0" in doc["sources"]["nowcast"]


def test_forecast_block_is_compact_and_aligned(config, tmp_path):
    store_models_without_rain(tmp_path / "data")
    build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW, get_json=fake_get_json())
    path = tmp_path / "out" / "wien" / "weather.json"
    fc = read(tmp_path / "out", "wien")["forecast"]

    assert fc["models"] == list(MODELS)
    assert len(fc["t"]) == 48 and fc["t"][0] == "2026-12-14T11:00:00Z"
    for variable in ("temp_c", "precip_mm", "wind_kmh", "gust_kmh", "cloud_pct"):
        assert set(fc[variable]) == set(MODELS)
        assert all(len(series) == 48 for series in fc[variable].values())
    assert fc["temp_c"]["icon_d2"][0] == 6.0 and fc["temp_c"]["icon_d2"][13] is None  # stored up to 23:00 UTC only
    assert fc["consensus"]["models_n"][0] == 4 and fc["consensus"]["rain_votes"][0] == 0
    assert fc["fetched_at"]["icon_d2"] == "2026-12-14T10:00:00Z"
    assert path.stat().st_size < 25_000  # small enough for a widget and a phone


def test_a_place_without_measurements_still_gets_a_file(config, tmp_path):
    store_models_without_rain(tmp_path / "data")
    build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW, get_json=fake_get_json())
    doc = read(tmp_path / "out", "salzburg")  # the fake only knows station 11034
    assert doc["now"] == {"available": False, "reason": "no measurements"}
    assert any("no current measurement" in p for p in doc["problems"])
    assert doc["summary"]["text"]  # still a sentence, from the nowcast and the models


def test_failing_nowcast_is_reported_and_the_models_take_over(config, tmp_path):
    store_models_without_rain(tmp_path / "data")
    result = build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW, get_json=fake_get_json(fail_nowcast=True))
    doc = read(tmp_path / "out", "wien")
    assert doc["nowcast"] is None
    assert any("nowcast unavailable" in p for p in doc["problems"])
    assert any("nowcast unavailable" in p for p in result.problems)
    assert doc["summary"]["kind"] == "rain_ends_soon"  # raining now, but the hourly models are all dry


def test_an_old_nowcast_run_is_ignored(config, tmp_path):
    store_models_without_rain(tmp_path / "data")
    build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW,
                    get_json=fake_get_json(nowcast_reference="2026-12-14T08:00+00:00"))
    doc = read(tmp_path / "out", "wien")
    assert doc["nowcast"] is None and any("too old" in p for p in doc["problems"])


def test_stored_measurements_are_used_when_the_fresh_fetch_fails(config, tmp_path):
    data = tmp_path / "data"
    store_models_without_rain(data)
    store.append_observations(data, geosphere.parse_observations(geosphere_response(), {"11034": "wien"}))
    build.build_all(config, data, tmp_path / "out", now=NOW, get_json=fake_get_json(fail_observations=True))
    doc = read(tmp_path / "out", "wien")
    assert doc["now"]["available"] and doc["now"]["age_minutes"] == 7
    assert any("fresh measurements unavailable" in p for p in doc["problems"])


def test_without_any_stored_forecast_the_file_says_so(config, tmp_path):
    build.build_all(config, tmp_path / "empty", tmp_path / "out", now=NOW, get_json=fake_get_json())
    doc = read(tmp_path / "out", "wien")
    assert "no recent model forecasts available" in doc["problems"]
    assert doc["forecast"]["models"] == [] and doc["summary"]["agreement"]["text"] == "Keine Modelldaten"


def test_stale_forecasts_are_not_used(config, tmp_path):
    store_models_without_rain(tmp_path / "data", fetched=NOW - timedelta(hours=10))  # older than 9 h
    build.build_all(config, tmp_path / "data", tmp_path / "out", now=NOW, get_json=fake_get_json())
    assert "no recent model forecasts available" in read(tmp_path / "out", "wien")["problems"]
