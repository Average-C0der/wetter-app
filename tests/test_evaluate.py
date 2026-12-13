from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from wetter import evaluate, store
from wetter.config import load_config
from wetter.models import ForecastRow, ObservationRow

ROOT = Path(__file__).resolve().parent.parent
UTC = timezone.utc
T0 = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)  # a valid hour, hh:00


@pytest.fixture()
def config():
    return load_config(ROOT / "config.json")  # wien: stations 11034 (primary), 11035 (fallback)


def forecast(valid_at, lead_h, model="m", place="wien", **values):
    return ForecastRow(
        fetched_at=valid_at - timedelta(hours=lead_h), place=place, model=model, valid_at=valid_at, **values
    )


def observed_hour(valid_at, *, temp=None, precip=None, wind=None, station="11034", place="wien", intervals=6):
    """10-minute rows for the hour ending at valid_at; precip is the hour total."""
    rows = []
    for k in range(intervals):
        rows.append(
            ObservationRow(
                observed_at=valid_at - timedelta(minutes=10 * k),
                place=place,
                station_id=station,
                temp_c=temp if k == 0 else None,
                wind_kmh=wind if k == 0 else None,
                precip_mm=None if precip is None else round(precip / 6, 4),
                pressure_hpa=990.0,  # keeps rows "non-empty" even without the others
            )
        )
    return rows


def result_for(result, place="wien", model="m", lead=3.0):
    (row,) = [r for r in result["results"] if (r["place"], r["model"], r["lead_hours"]) == (place, model, lead)]
    return row


def test_temperature_mae_and_bias(config):
    h1, h2 = T0, T0 + timedelta(hours=1)
    forecasts = [forecast(h1, 3, temp_c=10.0), forecast(h2, 3, temp_c=5.0)]
    obs = observed_hour(h1, temp=8.0) + observed_hour(h2, temp=6.0)
    row = result_for(evaluate.evaluate(forecasts, obs, config))
    assert row["temp"] == {"n": 2, "mae_c": 1.5, "bias_c": 0.5}  # errors +2 and -1


def test_rain_contingency_and_precip_errors(config):
    hours = [T0 + timedelta(hours=i) for i in range(4)]
    forecasts = [
        forecast(hours[0], 3, precip_mm=0.5),  # rain forecast, rain observed  -> hit
        forecast(hours[1], 3, precip_mm=0.3),  # rain forecast, dry            -> false alarm
        forecast(hours[2], 3, precip_mm=0.0),  # dry forecast, rain observed   -> miss
        forecast(hours[3], 3, precip_mm=0.0),  # dry, dry                      -> correct dry
    ]
    obs = (
        observed_hour(hours[0], precip=0.6)
        + observed_hour(hours[1], precip=0.0)
        + observed_hour(hours[2], precip=0.4)
        + observed_hour(hours[3], precip=0.0)
    )
    row = result_for(evaluate.evaluate(forecasts, obs, config))
    rain = row["rain"]
    assert (rain["hits"], rain["false_alarms"], rain["misses"], rain["correct_dry"]) == (1, 1, 1, 1)
    assert rain["accuracy"] == 0.5
    assert rain["rain_detected"] == 0.5
    assert rain["false_alarm_ratio"] == 0.5
    assert rain["observed_rain_share"] == 0.5
    assert row["precip"] == {"n": 4, "mae_mm": 0.2, "bias_mm": -0.05}


def test_trace_amounts_below_threshold_are_dry(config):
    forecasts = [forecast(T0, 3, precip_mm=0.05)]
    obs = observed_hour(T0, precip=0.0)
    assert result_for(evaluate.evaluate(forecasts, obs, config))["rain"]["correct_dry"] == 1


def test_forecast_is_matched_to_the_closest_lead_per_bucket(config):
    forecasts = [
        forecast(T0, 2.0, temp_c=10.0),
        forecast(T0, 12.5, temp_c=20.0),
        forecast(T0, 30.0, temp_c=30.0),  # 6 h away from the 24 h bucket: too far
    ]
    result = evaluate.evaluate(forecasts, observed_hour(T0, temp=10.0), config)
    assert result_for(result, lead=3.0)["temp"]["bias_c"] == 0.0
    assert result_for(result, lead=12.0)["temp"]["bias_c"] == 10.0
    leads = {r["lead_hours"] for r in result["results"]}
    assert leads == {3.0, 12.0}


def test_nearest_of_several_forecasts_wins(config):
    forecasts = [forecast(T0, 4.0, temp_c=12.0), forecast(T0, 2.5, temp_c=11.0)]
    result = evaluate.evaluate(forecasts, observed_hour(T0, temp=10.0), config)
    assert result_for(result, lead=3.0)["temp"]["bias_c"] == 1.0  # the 2.5 h forecast (11 degC)


def test_a_forecast_between_buckets_is_not_used(config):
    result = evaluate.evaluate([forecast(T0, 7.5, temp_c=10.0)], observed_hour(T0, temp=10.0), config)
    assert result["results"] == []


def test_fallback_station_supplies_missing_values(config):
    obs = observed_hour(T0, temp=8.0, station="11034", intervals=1) + observed_hour(
        T0, precip=0.6, station="11035"
    )
    row = result_for(evaluate.evaluate([forecast(T0, 3, temp_c=9.0, precip_mm=0.6)], obs, config))
    assert row["temp"]["bias_c"] == 1.0  # temperature from the primary station
    assert row["precip"]["n"] == 1 and row["precip"]["mae_mm"] == 0.0  # precipitation from the fallback


def test_hour_with_incomplete_precipitation_is_skipped_for_precip_only(config):
    obs = observed_hour(T0, temp=8.0, precip=0.6, intervals=5)  # one 10-minute value missing
    row = result_for(evaluate.evaluate([forecast(T0, 3, temp_c=9.0, precip_mm=0.6)], obs, config))
    assert row["temp"]["n"] == 1
    assert row["precip"]["n"] == 0 and row["rain"]["n"] == 0


def test_wind_error(config):
    obs = observed_hour(T0, wind=20.0)
    row = result_for(evaluate.evaluate([forecast(T0, 3, wind_kmh=26.0)], obs, config))
    assert row["wind"] == {"n": 1, "mae_kmh": 6.0, "bias_kmh": 6.0}


def test_hours_after_the_latest_observation_are_ignored(config):
    later = T0 + timedelta(hours=5)
    forecasts = [forecast(T0, 3, temp_c=9.0), forecast(later, 3, temp_c=100.0)]
    row = result_for(evaluate.evaluate(forecasts, observed_hour(T0, temp=8.0), config))
    assert row["temp"]["n"] == 1


def test_models_and_places_are_kept_apart_and_pooled(config):
    forecasts = [
        forecast(T0, 3, model="a", temp_c=10.0),
        forecast(T0, 3, model="b", temp_c=12.0),
        forecast(T0, 3, model="a", place="salzburg", temp_c=3.0),
    ]
    obs = observed_hour(T0, temp=8.0) + observed_hour(T0, temp=4.0, station="11350", place="salzburg")
    result = evaluate.evaluate(forecasts, obs, config)
    assert result_for(result, "wien", "a")["temp"]["bias_c"] == 2.0
    assert result_for(result, "wien", "b")["temp"]["bias_c"] == 4.0
    assert result_for(result, "salzburg", "a")["temp"]["bias_c"] == -1.0
    pooled = result_for(result, evaluate.ALL_PLACES, "a")
    assert pooled["temp"]["n"] == 2 and pooled["temp"]["bias_c"] == 0.5  # (+2 and -1) / 2


def test_without_data_the_result_is_empty_and_says_so(config):
    result = evaluate.evaluate([], [], config)
    assert result["results"] == [] and result["period"]["first_valid"] is None
    assert "Noch keine auswertbaren Daten" in evaluate.render_markdown(result, config)


def test_run_writes_json_and_markdown(config, tmp_path):
    store.append_forecasts(tmp_path, [forecast(T0, 3, model="icon_d2", temp_c=9.0, precip_mm=0.0)])
    store.append_observations(tmp_path, observed_hour(T0, temp=8.0, precip=0.0))
    result, markdown = evaluate.run(config, tmp_path, now=T0)

    assert (tmp_path / "evaluation" / "latest.json").exists()
    assert (tmp_path / "evaluation" / "summary.md").read_text(encoding="utf-8") == markdown
    assert "## Wien" in markdown and "icon_d2" in markdown
    assert "noch wenig Daten" in markdown  # a single hour is not reliable
    assert result["generated_at"] == "2026-12-10T12:00:00Z"
    assert result["sources"]["observations"].startswith("GeoSphere Austria")
