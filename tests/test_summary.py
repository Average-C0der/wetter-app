import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from wetter import nowcast as nowcast_mod
from wetter import summary
from wetter.models import ForecastRow

UTC = timezone.utc
FIXTURES = Path(__file__).parent / "fixtures"
MODELS = ("a", "b", "c", "d")


def at(h, m=0, day=14):
    return datetime(2026, 12, day, h, m, tzinfo=UTC)


def forecast_rows(by_hour, fetched=None, models=MODELS):
    """by_hour: {label_hour_utc: (temp, [precip per model])} for 14 Dec 2026."""
    fetched = fetched or at(10, 0)
    rows = []
    for hour, (temp, precips) in by_hour.items():
        for model, precip in zip(models, precips):
            if precip is None:
                continue
            rows.append(
                ForecastRow(fetched_at=fetched, place="wien", model=model, valid_at=at(hour), temp_c=temp,
                            precip_mm=precip, wind_kmh=10.0, gust_kmh=25.0)
            )
    return rows


def consensus_for(by_hour, now, hours=14, fetched=None):
    latest = summary.latest_by_model(forecast_rows(by_hour, fetched))
    return summary.hourly_consensus(latest, now, hours, 0.1)


def dry_day(temp=10.0, hours=range(12, 30)):
    return {h % 24 + (0 if h < 24 else 0): (temp, [0.0] * 4) for h in hours if h < 24}


# ---------------------------------------------------------------- consensus


def test_votes_and_classes():
    now = at(11, 20)
    cons = consensus_for(
        {12: (9, [0.0, 0.3, 0.5, 0.2]),   # 3 of 4 -> rain
         13: (9, [0.0, 0.0, 0.1, 0.0]),   # 1 of 4 -> possible
         14: (9, [0.5, 0.5, 0.0, 0.0]),   # 2 of 4 -> possible (no majority)
         15: (9, [0.0, 0.0, 0.0, 0.0])},  # dry
        now, hours=5)
    assert [(c.label.hour, c.rain_votes, c.models_n, c.rain_class) for c in cons] == [
        (12, 3, 4, "rain"), (13, 1, 4, "possible"), (14, 2, 4, "possible"), (15, 0, 4, "dry"), (16, 0, 0, "unknown")]


def test_below_threshold_is_no_vote():
    cons = consensus_for({12: (9, [0.05, 0.09, 0.0, 0.0])}, at(11, 20), hours=1)
    assert cons[0].rain_votes == 0


def test_only_the_newest_fetch_of_each_model_counts():
    old = forecast_rows({12: (9, [1.0, 1.0, 1.0, 1.0])}, fetched=at(7, 0))
    new = forecast_rows({12: (9, [0.0, 0.0, 0.0, 0.0])}, fetched=at(10, 0), models=("a", "b", "c"))
    latest = summary.latest_by_model(old + new)
    cons = summary.hourly_consensus(latest, at(11, 20), 1, 0.1)[0]
    assert cons.models_n == 4 and cons.rain_votes == 1  # model d only has the old fetch (1 mm), a, b, c the new


def test_medians():
    cons = consensus_for({12: (None, [0.0, 0.2, 0.4, 0.6])}, at(11, 20), hours=1)[0]
    assert cons.precip_median == 0.3


def test_agreement_texts():
    now = at(11, 20)
    wet = consensus_for({12: (9, [0.0] * 4), 16: (9, [0.4, 0.2, 0.0, 0.3])}, now, hours=6)
    assert summary.agreement(False, wet)["text"] == "3 von 4 Modellen sagen Regen (zwischen 16 und 17 Uhr)"  # 16:00 UTC = 17 Uhr Wien
    dry = consensus_for({h: (9, [0.0] * 4) for h in (12, 13, 14)}, now, hours=3)
    assert summary.agreement(False, dry)["text"] == "Alle 4 Modelle sagen trocken (bis 15 Uhr)"
    assert summary.agreement(True, wet)["text"] == "Nächste Stunde: 0 von 4 Modellen sagen Regen"
    assert summary.agreement(False, [])["text"] == "Keine Modelldaten"


# ------------------------------------------------------------------- slots


def test_nowcast_decides_the_first_hours_models_the_rest():
    now = at(10, 47)
    nc = nowcast_mod.parse_nowcast(json.loads((FIXTURES / "nowcast_wien.json").read_text()))
    cons = consensus_for({h: (9, [0.0] * 4) for h in range(11, 24)}, now, hours=13)
    slots = summary.build_slots(now, 12, cons, nc, 0.1)
    assert slots[0].start == at(10, 45) and slots[0].end == at(11, 0)
    rainy = [s for s in slots if s.state == "rain"]
    assert rainy[0].start == at(10, 45) and rainy[-1].end == at(13, 30)  # the nowcast sees rain until 13:30
    assert all(s.state == "dry" for s in slots if s.start >= at(13, 30))  # beyond it the models say dry


def test_without_nowcast_hour_votes_fill_the_slots():
    now = at(12, 20)
    # label 13 covers 12:00-13:00 (dry), label 14 covers 13:00-14:00 (3 of 4 vote rain), label 15 has no data
    cons = consensus_for({13: (9, [0.0] * 4), 14: (9, [0.5, 0.5, 0.5, 0.0])}, now, hours=3)
    slots = summary.build_slots(now, 2, cons, None, 0.1)
    assert [(s.start.strftime("%H:%M"), s.state) for s in slots] == [
        ("12:15", "dry"), ("12:30", "dry"), ("12:45", "dry"),
        ("13:00", "rain"), ("13:15", "rain"), ("13:30", "rain"), ("13:45", "rain"),
        ("14:00", "unknown"), ("14:15", "unknown"),
    ]


# --------------------------------------------------------------- sentences


def slots_from(states, now):
    t0 = now.replace(minute=(now.minute // 15) * 15, second=0, microsecond=0)
    return [summary.Slot(t0 + i * summary.SLOT, t0 + (i + 1) * summary.SLOT, s) for i, s in enumerate(states)]


# now = 09:00 UTC = 10:00 Vienna; slot k starts at 09:00 UTC + 15 min * k
@pytest.mark.parametrize(
    "raining, states, expected, kind",
    [
        (False, ["dry"] * 8 + ["rain"] * 4, "Trocken bis 12 Uhr, danach Regen", "rain_later"),
        (False, ["dry", "dry", "rain", "rain"], "Regen beginnt in ca. 30 Min", "rain_soon"),
        (False, ["dry", "rain"], "Regen beginnt gleich", "rain_soon"),
        (True, ["rain", "rain", "dry"], "Regen hört in ca. 30 Min auf", "rain_ends_soon"),
        (True, ["dry", "dry"], "Regen hört gleich auf", "rain_ends_soon"),
        (True, ["rain"] * 8 + ["dry"] * 4, "Es regnet noch bis ca. 12 Uhr, danach meist trocken", "rain_ends_later"),
        (True, ["rain"] * 4, "Es regnet, laut Vorhersage mindestens bis 11 Uhr", "rain_continues"),
        (True, ["rain"] * 6 + ["unknown"] * 2, "Es regnet noch bis mindestens 11:30 Uhr", "rain_continues"),
        (False, ["dry", "dry", "dry", "possible"], "Meist trocken, ab 10:45 Uhr ist Regen möglich", "rain_possible"),
        (False, ["possible", "dry"], "Meist trocken, aber Regen ist möglich", "rain_possible"),
        (False, ["dry"] * 4, "Die nächsten 12 Stunden trocken", "dry"),
        (False, ["dry"] * 3 + ["unknown"], "Bis 10:45 Uhr trocken", "dry"),
        (False, ["unknown"] * 4, "Keine aktuellen Vorhersagedaten", "no_data"),
    ],
)
def test_rain_clause(raining, states, expected, kind):
    now = at(9, 0)
    assert summary.rain_clause(now, raining, slots_from(states, now), 12) == (expected, kind)


def test_raining_now_without_any_forecast_still_says_so():
    now = at(9, 0)
    assert summary.rain_clause(now, True, slots_from(["unknown"] * 4, now), 12) == ("Es regnet gerade", "raining")


def test_rain_that_ends_inside_the_nowcast_window_is_stated_with_a_time():
    now = at(9, 0)
    slots = slots_from(["rain"] * 8 + ["dry"] * 4, now)
    slots = [summary.Slot(s.start, s.end, s.state, "nowcast") for s in slots]
    assert summary.rain_clause(now, True, slots, 12) == ("Es regnet noch bis ca. 12 Uhr, danach meist trocken", "rain_ends_later")


def test_station_says_rain_but_nowcast_slots_say_dry_means_rain_ends_now():
    now = at(9, 0)
    assert summary.rain_clause(now, True, slots_from(["dry"] * 4, now), 12)[1] == "rain_ends_soon"


def test_unknown_raining_state_follows_the_first_slot():
    now = at(9, 0)
    assert summary.rain_clause(now, None, slots_from(["rain", "rain", "dry", "dry"], now), 12)[1] == "rain_ends_soon"
    assert summary.rain_clause(now, None, slots_from(["dry", "dry", "dry", "dry"], now), 12)[1] == "dry"


def test_clock_uses_vienna_time_including_summer_time():
    assert summary.clock(datetime(2026, 12, 14, 16, 0, tzinfo=UTC)) == "17 Uhr"
    assert summary.clock(datetime(2026, 7, 1, 15, 0, tzinfo=UTC)) == "17 Uhr"
    assert summary.clock(datetime(2026, 12, 14, 12, 15, tzinfo=UTC)) == "13:15 Uhr"
    assert summary.clock(datetime(2026, 12, 14, 23, 0, tzinfo=UTC)) == "Mitternacht"  # 00:00 in Vienna
    assert summary.clock(datetime(2026, 12, 14, 23, 15, tzinfo=UTC)) == "0:15 Uhr"


# ------------------------------------------------------------------ advice


@pytest.mark.parametrize(
    "t, expected",
    [(-3, "Winterjacke"), (0, "warme Jacke"), (6.9, "warme Jacke"), (7, "Jacke"), (13.9, "Jacke"), (14, "leichte Jacke"), (20, "T-Shirt")],
)
def test_clothing_by_temperature(t, expected):
    assert summary.clothing(t) == expected


def test_advice_variants():
    adv = summary.advice
    assert adv(10, 8, rain=False, heavy=False, gust_max=20) == "Jacke reicht"
    assert adv(10, 8, rain=True, heavy=False, gust_max=20) == "Jacke reicht"
    assert adv(22, 18, rain=True, heavy=False, gust_max=20) == "dünne Regenjacke mitnehmen"
    assert adv(10, 8, rain=True, heavy=True, gust_max=20) == "Regenjacke oder Schirm"
    assert adv(10, 8, rain=True, heavy=True, gust_max=55) == "Regenjacke statt Schirm"
    assert adv(2, -1, rain=False, heavy=False, gust_max=20) == "warme Jacke reicht, Frost möglich"
    assert adv(10, 8, rain=False, heavy=False, gust_max=70) == "Jacke reicht, Sturmböen"
    assert adv(None, None, rain=True, heavy=False, gust_max=None) is None


# ----------------------------------------------------------- full sentence


def test_the_example_sentence_from_the_brief():
    now = at(11, 20)  # 12:20 Vienna
    by_hour = {h: (10.0, [0.0] * 4) for h in range(12, 17)}
    by_hour[17] = (10.0, [0.3, 0.2, 0.4, 0.0])  # label 17 = the hour 16:00-17:00 UTC = 17-18 Uhr in Vienna
    cons = consensus_for(by_hour, now, hours=13)
    slots = summary.build_slots(now, 12, cons, None, 0.1)
    result = summary.summarize(now, raining_now=False, obs_temp_c=9.0, obs_gust_kmh=30.0, obs_precip_hour_mm=0.0,
                               consensus=cons, slots=slots, horizon_hours=12)
    # rain hour 16:00-17:00 UTC = 17-18 Uhr Vienna
    assert result["text"] == "Trocken bis 17 Uhr, danach Regen, Jacke reicht."
    assert result["agreement"]["text"] == "3 von 4 Modellen sagen Regen (zwischen 17 und 18 Uhr)"
    assert result["kind"] == "rain_later"


def test_real_rain_situation_of_14_dec_2026():
    now = at(10, 47)
    nc = nowcast_mod.parse_nowcast(json.loads((FIXTURES / "nowcast_wien.json").read_text()))
    cons = consensus_for({h: (6.0, [0.0] * 4) for h in range(11, 24)}, now, hours=13)
    slots = summary.build_slots(now, 12, cons, nc, 0.1)
    result = summary.summarize(now, raining_now=True, obs_temp_c=5.0, obs_gust_kmh=None, obs_precip_hour_mm=2.7,
                               consensus=cons, slots=slots, horizon_hours=12)
    # The nowcast still sees rain in its last step (13:30 UTC = 14:30 Uhr); after that only the hourly model
    # votes remain, and they missed today's rain. So the sentence must not claim that the rain ends there.
    assert result["text"] == "Es regnet noch bis mindestens 14:30 Uhr, Regenjacke oder Schirm."
    assert result["kind"] == "rain_continues"
    assert result["agreement"]["text"] == "Nächste Stunde: 0 von 4 Modellen sagen Regen"  # models miss the rain - shown honestly
    assert result["advice"] == "Regenjacke oder Schirm"  # 2.7 mm measured in the last hour counts as heavy


def test_no_data_at_all_still_gives_a_sentence():
    now = at(10, 47)
    slots = summary.build_slots(now, 12, [], None, 0.1)
    result = summary.summarize(now, raining_now=None, obs_temp_c=None, obs_gust_kmh=None, obs_precip_hour_mm=None,
                               consensus=[], slots=slots, horizon_hours=12)
    assert result["text"] == "Keine aktuellen Vorhersagedaten."
    assert result["advice"] is None and result["agreement"]["text"] == "Keine Modelldaten"
