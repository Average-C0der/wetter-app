import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from wetter import nowcast
from wetter.config import load_config

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = Path(__file__).parent / "fixtures" / "nowcast_wien.json"
UTC = timezone.utc


def test_request_parameters():
    place = load_config(ROOT / "config.json").places[0]
    assert nowcast.build_params(place) == {
        "parameters": "rr",
        "lat_lon": "48.2082,16.3738",
        "output_format": "geojson",
    }


def test_parses_the_real_response():
    result = nowcast.parse_nowcast(json.loads(FIXTURE.read_text()))
    assert result.reference_time == datetime(2026, 12, 14, 10, 30, tzinfo=UTC)
    assert len(result.steps) == 12
    assert result.steps[0].valid_at == datetime(2026, 12, 14, 10, 45, tzinfo=UTC)
    assert result.steps[-1].valid_at == datetime(2026, 12, 14, 13, 30, tzinfo=UTC)
    assert [s.rr_mm for s in result.steps[:3]] == [0.64, 0.49, 0.4]


def test_missing_values_stay_missing():
    raw = json.loads(FIXTURE.read_text())
    raw["features"][0]["properties"]["parameters"]["rr"]["data"][2] = None
    assert nowcast.parse_nowcast(raw).steps[2].rr_mm is None


def test_unexpected_response_is_an_error():
    with pytest.raises(ValueError):
        nowcast.parse_nowcast({"detail": "nope"})
