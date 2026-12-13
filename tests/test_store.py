from datetime import datetime, timedelta, timezone

from wetter import store
from wetter.models import ForecastRow, ObservationRow

UTC = timezone.utc


def fc(valid_hour=15, model="icon_d2", fetched=datetime(2026, 12, 13, 14, 23, 5, tzinfo=UTC), **kw):
    return ForecastRow(
        fetched_at=fetched,
        place="wien",
        model=model,
        valid_at=datetime(2026, 12, 13, valid_hour, tzinfo=UTC),
        **kw,
    )


def ob(minute=0, station="11034", place="wien", hour=18, day=13, month=12, **kw):
    return ObservationRow(
        observed_at=datetime(2026, month, day, hour, minute, tzinfo=UTC),
        place=place,
        station_id=station,
        **kw,
    )


def test_forecasts_roundtrip_including_missing_values(tmp_path):
    rows = [fc(15, temp_c=8.5, precip_mm=0.0, wind_kmh=12.3, gust_kmh=30.0, cloud_pct=90), fc(16, temp_c=-1.2)]
    assert store.append_forecasts(tmp_path, rows) == 2
    assert list(store.read_forecasts(tmp_path)) == rows


def test_forecast_files_are_per_fetch_month_with_one_header(tmp_path):
    december = fc(15, temp_c=1.0)
    january = fc(15, temp_c=2.0, fetched=datetime(2027, 1, 1, 0, 23, tzinfo=UTC))
    store.append_forecasts(tmp_path, [december])
    store.append_forecasts(tmp_path, [fc(16, temp_c=3.0), january])

    december_file = tmp_path / "forecasts" / "2026-12.csv"
    assert (tmp_path / "forecasts" / "2027-01.csv").exists()
    lines = december_file.read_text().splitlines()
    assert lines[0].startswith("fetched_at,place,model,valid_at")
    assert len(lines) == 3  # header + 2 rows
    assert [r.temp_c for r in store.read_forecasts(tmp_path)] == [1.0, 3.0, 2.0]


def test_observations_are_deduplicated(tmp_path):
    first = [ob(0, temp_c=7.0), ob(10, temp_c=7.1)]
    assert store.append_observations(tmp_path, first) == 2
    # overlapping window: one old row, one new row
    assert store.append_observations(tmp_path, [ob(10, temp_c=7.1), ob(20, temp_c=7.2)]) == 1
    assert [r.temp_c for r in store.read_observations(tmp_path)] == [7.0, 7.1, 7.2]


def test_same_time_at_different_stations_is_not_a_duplicate(tmp_path):
    rows = [ob(0, station="11034", temp_c=7.0), ob(0, station="11035", temp_c=6.0)]
    assert store.append_observations(tmp_path, rows) == 2


def test_observations_are_split_by_observation_month(tmp_path):
    store.append_observations(tmp_path, [ob(0, day=31, hour=23, temp_c=1.0), ob(0, month=1, day=1, hour=0, temp_c=2.0)])
    assert (tmp_path / "observations" / "2026-12.csv").exists()
    assert (tmp_path / "observations" / "2026-01.csv").exists()


def test_last_observation_time_per_place(tmp_path):
    assert store.last_observation_time(tmp_path, "wien") is None
    store.append_observations(
        tmp_path,
        [ob(0, temp_c=1.0), ob(30, temp_c=1.0), ob(50, station="11350", place="salzburg", temp_c=1.0)],
    )
    assert store.last_observation_time(tmp_path, "wien") == datetime(2026, 12, 13, 18, 30, tzinfo=UTC)
    assert store.last_observation_time(tmp_path, "salzburg") == datetime(2026, 12, 13, 18, 50, tzinfo=UTC)
    assert store.last_observation_time(tmp_path, "linz") is None


def test_reading_an_empty_data_dir_gives_nothing(tmp_path):
    assert list(store.read_forecasts(tmp_path)) == []
    assert list(store.read_observations(tmp_path)) == []
