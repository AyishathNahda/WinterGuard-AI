"""Synthetic RiskShield policy and integration checks, no network."""

from datetime import UTC, datetime
from decimal import Decimal as D
from itertools import combinations

import pytest
from pydantic import ValidationError

from app.environment import STEP, UNITS, EnvironmentalForecast, EnvironmentalHour, Source
from app.riskshield import Preference, score_forecast, score_interval
from app.riskshield.components import aqi_category

START = datetime(2026, 12, 31, 23, 30, tzinfo=UTC)


def hour(index=0, **changes):
    fields = dict(temperature_c=2, apparent_temperature_c=0, relative_humidity_pct=55,
                  wind_speed_kmh=20, precipitation_probability_pct=30, visibility_m=10000,
                  weather_code=2, us_aqi=80, pm2_5_ug_m3=10, pm10_ug_m3=20)
    fields.update(changes)
    missing = [key for key, value in fields.items() if value is None]
    return EnvironmentalHour(time_utc=START + STEP * index, missing=missing,
                             available_count=10-len(missing),
                             completeness="partial" if missing else "complete", **fields)


def forecast():
    source = Source(source="fixture", source_url="test", attribution="test",
                    timezone="Asia/Kolkata", matched_hours=24, retrieved_at_utc=START)
    return EnvironmentalForecast(
        reference_utc=START, timezone=source.timezone, weather=source,
        air_quality=source.model_copy(), units=UNITS, completeness="complete",
        complete_hours=24, available_count=240, expected_count=240, limitations=[],
        hourly=[hour(i) for i in range(24)],
    )


@pytest.mark.parametrize("prefs,chosen,expected", [
    ([], "0", "25.5"), (["air_quality"], "12", "29.97"), (["cold"], "7.5", "28.29375"),
    (["cold", "air_quality"], "19.5", "32.76375"),
])
def test_examples_abc(prefs, chosen, expected):
    result = score_interval(hour(), hour(1), prefs)
    assert result.baseline == D("25.5") and result.selected_contribution == D(chosen)
    assert result.personalised == D(expected)
    assert [item.score for item in result.contributions] == [40, 25, 0, 30]
    assert result.passes_safeguards


@pytest.mark.parametrize("key,field,points", [
    ("air_quality", "us_aqi", [(0,0), (50,25), (100,50), (200,100), (350,100)]),
    ("cold", "apparent_temperature_c", [(20,0), (10,0), (0,25), (-10,50), (-30,100), (-50,100)]),
    ("wind", "wind_speed_kmh", [(0,0), (20,0), (40,50), (60,100), (120,100)]),
    ("precipitation", "visibility_m", [(0,100), (500,90), (2500,50), (5000,0), (9000,0)]),
])
def test_component_curves(key, field, points):
    for value, expected in points:
        result = score_interval(hour(**{field:value}), hour(1, precipitation_probability_pct=0))
        assert next(c.score for c in result.contributions if c.component == key) == expected


@pytest.mark.parametrize("code,expected", [
    (0,0),(1,0),(2,0),(3,0),(45,40),(48,75),(51,30),(53,30),(55,30),(61,40),
    (80,40),(63,60),(81,60),(65,85),(82,85),(71,45),(77,45),(85,45),(73,65),
    (75,90),(86,90),(56,100),(57,100),(66,100),(67,100),(95,100),(96,100),(97,100),(99,100),
])
def test_weather_code(code, expected):
    instant = code <= 48
    result = score_interval(hour(weather_code=code if instant else 0),
                            hour(1, weather_code=0 if instant else code, precipitation_probability_pct=0))
    assert result.contributions[-1].score == expected
    assert result.passes_safeguards == (expected < 75)


@pytest.mark.parametrize("aqi,general,sensitive", [
    (100,True,True), (100.1,True,False), (101,True,False), (150,True,False),
    (151,False,False), (300,False,False),
])
def test_aqi_policy(aqi, general, sensitive):
    start = hour(us_aqi=aqi)
    assert score_interval(start, hour(1)).passes_safeguards == general
    assert score_interval(start, hour(1), ["air_quality"]).passes_safeguards == sensitive


def test_official_bands():
    for low, high, label in [(0,50,"Good"), (51,100,"Moderate"),
                            (101,150,"Unhealthy for Sensitive Groups"), (151,200,"Unhealthy"),
                            (201,300,"Very Unhealthy"), (301,500,"Hazardous")]:
        assert aqi_category(low) == aqi_category(high) == label
    assert aqi_category(None) is None


@pytest.mark.parametrize("field,value,passes", [
    ("wind_speed_kmh",49.99,True), ("wind_speed_kmh",50,False),
    ("apparent_temperature_c",-19.99,True), ("apparent_temperature_c",-20,False),
    ("visibility_m",500,True), ("visibility_m",499.99,False),
])
def test_safeguard_boundaries(field, value, passes):
    assert score_interval(hour(**{field:value}), hour(1)).passes_safeguards == passes


@pytest.mark.parametrize("boundary,field,value", [
    (0,"us_aqi",None), (0,"apparent_temperature_c",None), (0,"wind_speed_kmh",None),
    (1,"precipitation_probability_pct",None), (0,"weather_code",None),
    (1,"weather_code",None), (0,"weather_code",42), (1,"weather_code",42),
])
def test_insufficient(boundary, field, value):
    rows = [hour(), hour(1)]
    rows[boundary] = hour(boundary, **{field:value})
    result = score_interval(*rows)
    assert result.status == "insufficient_data" and result.personalised is None
    assert not result.passes_safeguards and field in result.limitations[0]


def test_known_blocks_survive_missing_data():
    result = score_interval(hour(us_aqi=151, weather_code=95, wind_speed_kmh=50,
                                 apparent_temperature_c=-20, visibility_m=250),
                            hour(1, precipitation_probability_pct=None, weather_code=66))
    assert result.personalised is None
    assert set(result.safeguards) == {"aqi_all_profiles", "extreme_cold", "strong_wind",
                                     "low_visibility", "severe_weather:start=95", "severe_weather:end=66"}


def test_context_and_visibility():
    result = score_interval(hour(visibility_m=None), hour(1))
    assert result.personalised == D("25.5") and result.status == "partial"
    assert not result.passes_safeguards and "visibility_unverified" in result.safeguards
    result = score_interval(hour(temperature_c=None, relative_humidity_pct=None,
                                 pm2_5_ug_m3=None, pm10_ug_m3=None), hour(1))
    assert result.passes_safeguards and result.status == "partial"
    assert result.personalised == D("25.5")


@pytest.mark.parametrize("field,value", [
    ("us_aqi",-1), ("wind_speed_kmh",float("inf")), ("visibility_m",-1),
    ("precipitation_probability_pct",101), ("weather_code",True),
    ("apparent_temperature_c",float("nan")),
])
def test_invalid_measurements(field, value):
    with pytest.raises(ValidationError):
        score_interval(hour().model_copy(update={field:value}), hour(1))


def test_subsets_and_bounds():
    for start, end in [
        (hour(), hour(1)), (hour(wind_speed_kmh=42, us_aqi=135, visibility_m=900), hour(1)),
        (hour(us_aqi=400, apparent_temperature_c=-40, wind_speed_kmh=100),
         hour(1, precipitation_probability_pct=100)),
        (hour(us_aqi=0, apparent_temperature_c=15), hour(1, precipitation_probability_pct=0)),
    ]:
        for size in range(5):
            for prefs in combinations(Preference, size):
                r = score_interval(start, end, prefs)
                assert r == score_interval(start, end, list(reversed(prefs)) * 2)
                assert 0 <= r.baseline <= r.personalised <= 100
                assert all(0 <= c.score <= 100 for c in r.contributions)
                assert sum(c.total for c in r.contributions) == r.personalised
                assert r.personalised == r.baseline + D("0.5") * r.selected_contribution * (1-r.baseline/100)
                for extra in Preference:
                    assert score_interval(start, end, (*prefs, extra)).personalised >= r.personalised
    with pytest.raises(ValueError):
        score_interval(hour(), hour(1), ["unrecognized"])


def test_timing_and_maximum():
    result = score_interval(hour(precipitation_probability_pct=100, weather_code=63, visibility_m=3000),
                            hour(1, precipitation_probability_pct=20, weather_code=45, us_aqi=300))
    assert result.contributions[-1].score == 40
    assert result.passes_safeguards
    assert score_interval(hour(), hour(2)).personalised is None
    data = forecast()
    data.hourly[1].precipitation_probability_pct = 88
    data.hourly.reverse()
    rows = score_forecast(data).intervals
    assert len(rows) == 23 and rows[0].start_utc == START
    assert rows[0].end_utc == START + STEP and rows[-1].end_utc == START + STEP * 23
    assert rows[0].contributions[-1].score == 88 and rows[1].contributions[-1].score == 30


@pytest.mark.parametrize("issue", ["provider", "zone", "duplicate", "empty"])
def test_forecast_issues(issue):
    data = forecast()
    if issue == "provider":
        data.weather.status = "unavailable"
    elif issue == "zone":
        data.air_quality.timezone = "UTC"
    elif issue == "duplicate":
        data.hourly[1].time_utc = START
    else:
        data.hourly.clear()
    report = score_forecast(data)
    assert report.limitations and all(x.personalised is None for x in report.intervals)


@pytest.mark.parametrize("code", [48, 56, 57, 65, 66, 67, 75, 82, 86, 95, 96, 97, 99])
def test_severe_at_either_boundary(code):
    for start, end in [(hour(weather_code=code), hour(1)), (hour(), hour(1, weather_code=code))]:
        result = score_interval(start, end)
        assert not result.passes_safeguards
        assert any(reason.endswith(f"={code}") for reason in result.safeguards)


def test_worsening_components_and_unsupported_code():
    normal = score_interval(hour(), hour(1), Preference)
    for start, end in [
        (hour(us_aqi=85), hour(1)), (hour(apparent_temperature_c=-2), hour(1)),
        (hour(wind_speed_kmh=30), hour(1)), (hour(), hour(1, precipitation_probability_pct=65)),
    ]:
        assert score_interval(start, end, Preference).personalised > normal.personalised
    unknown = score_interval(hour(weather_code=98), hour(1, weather_code=95))
    assert unknown.status == "insufficient_data" and "severe_weather:end=95" in unknown.safeguards


def test_context_cannot_double_count_pollution_or_cold():
    changed = hour(temperature_c=-10, relative_humidity_pct=90, pm2_5_ug_m3=55, pm10_ug_m3=175)
    assert score_interval(changed, hour(1), Preference) == score_interval(hour(), hour(1), Preference)
