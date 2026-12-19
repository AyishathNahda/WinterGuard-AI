"""Deterministic synthetic activity-window comparisons and 3A examples D–G."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from zoneinfo import ZoneInfo

import pytest

from app.environment import STEP, UNITS, EnvironmentalForecast, EnvironmentalHour, Source
from app.riskshield import ScoreReport, score_interval
from app.riskshield.ranking import Activity, Reason, plan_activity, rank_intervals

START = datetime(2026, 12, 19, 10, tzinfo=UTC)


def hour(t, **changes):
    fields = dict(temperature_c=10, apparent_temperature_c=10, relative_humidity_pct=50,
                  wind_speed_kmh=20, precipitation_probability_pct=10, visibility_m=10000,
                  weather_code=1, us_aqi=120, pm2_5_ug_m3=10, pm10_ug_m3=20)
    fields.update(changes)
    missing = [k for k, v in fields.items() if v is None]
    return EnvironmentalHour(time_utc=t, missing=missing, available_count=10-len(missing),
                             completeness="partial" if missing else "complete", **fields)


def interval(t=START, prefs=(), rain=10, **changes):
    return score_interval(hour(t, **changes), hour(t+STEP, precipitation_probability_pct=rain), prefs)


def sample(scores, start=START):
    return [replace(interval(start+i*STEP), personalised=D(str(score))) for i, score in enumerate(scores)]


def rank(rows, minutes=60, period="anytime", zone="UTC", now=START, activity="walking"):
    return rank_intervals(ScoreReport(tuple(rows), ()), timezone=zone, activity=activity,
                          duration_minutes=minutes, period=period, reference=now)


def example_d(preferences=()):
    # Only the two example hours have enough AQI evidence to qualify.
    source = Source(source="synthetic", source_url="test", attribution="fixture",
                    timezone="UTC", retrieved_at_utc=START, matched_hours=24)
    hours = [hour(START+i*STEP, us_aqi=None) for i in range(24)]
    hours[0] = hour(START)
    hours[4] = hour(START+4*STEP, us_aqi=40, apparent_temperature_c=-10)
    forecast = EnvironmentalForecast(
        reference_utc=START, timezone="UTC", weather=source, air_quality=source.model_copy(),
        units=UNITS, completeness="partial", complete_hours=2, available_count=218,
        expected_count=240, limitations=[], hourly=hours,
    )
    return plan_activity(forecast, activity="walking", duration_minutes=60, period="anytime",
                         reference=START, preferences=preferences)


def example_g():
    return rank([interval(us_aqi=180, rain=0),
                 interval(START+STEP, us_aqi=100, apparent_temperature_c=-24),
                 interval(START+2*STEP, us_aqi=60, apparent_temperature_c=5,
                          wind_speed_kmh=55, rain=20)])


@pytest.mark.parametrize("prefs,first,score,other", [
    ([], 10, "20", "23"), (["air_quality"], 14, "25.31", None),
    (["cold"], 10, "20", "28.775"),
    (["cold", "air_quality"], 14, "31.085", None),
])
def test_example_d(prefs, first, score, other):
    plan = example_d(prefs)
    assert plan.primary.start_utc.hour == first
    assert plan.primary.score == D(score)
    if other is None:
        # 3B excludes the 120 AQI morning for an air-quality preference.
        assert not plan.alternatives and "aqi_preference" in plan.safeguard_flags
    else:
        assert len(plan.alternatives) == 1 and plan.alternatives[0].score == D(other)


def test_example_e():
    rows = [interval(us_aqi=40, rain=20),
            interval(START+STEP, us_aqi=140, apparent_temperature_c=-14, wind_speed_kmh=44, rain=70)]
    assert [r.personalised for r in rows] == [10, 65]
    assert rank(rows, 120).reason == Reason.CONCERN
    plan = rank(rows + sample([40, 40], START+3*STEP), 120)
    assert plan.primary.score == 40 and not plan.alternatives


def test_example_f():
    result = rank([interval(us_aqi=None)])
    assert result.reason == Reason.EVIDENCE and result.primary is None


def test_example_g():
    plan = example_g()
    assert plan.status == "no_clearly_favourable_window"
    assert plan.primary is None and not plan.alternatives
    assert plan.exclusions == {Reason.SAFEGUARD: 3}
    assert set(plan.safeguard_flags) == {"aqi_all_profiles", "extreme_cold", "strong_wind"}


@pytest.mark.parametrize("activity", list(Activity))
@pytest.mark.parametrize("minutes", [30, 60, 120])
def test_duration_activity(activity, minutes):
    result = rank(sample([10, 40]), minutes, activity=activity)
    assert result.primary.start_utc == START
    assert result.primary.end_utc == START + timedelta(minutes=minutes)
    assert result.primary.score == (D("29.5") if minutes == 120 else 10)
    assert len(result.primary.intervals) == (2 if minutes == 120 else 1)
    assert all(w.start_utc.minute == 0 for w in result.alternatives)


@pytest.mark.parametrize("period,lower,upper", [
    ("morning", 6, 12), ("afternoon", 12, 17), ("evening", 17, 22),
])
def test_local_bounds(period, lower, upper):
    zone = ZoneInfo("Asia/Kolkata")
    for h, valid in [(lower-1, False), (lower, True), (upper-2, True), (upper-1, False), (upper, False)]:
        start = datetime(2026, 12, 19, h, tzinfo=zone).astimezone(UTC)
        result = rank(sample([10, 10], start), 120, period, zone.key, start)
        assert bool(result.primary) == valid
        if valid:
            assert result.primary.start_utc.minute == 30
        else:
            assert result.reason == Reason.PERIOD


def test_past_and_aware_reference():
    rows = sample([10, 20])
    now = (START+timedelta(microseconds=1)).astimezone(ZoneInfo("Asia/Qatar"))
    assert rank(rows, now=now).primary.start_utc == START+STEP
    assert rank(rows, now=START+2*STEP).reason == Reason.PERIOD
    with pytest.raises(ValueError):
        rank(rows, now=START.replace(tzinfo=None))


@pytest.mark.parametrize("month,day,hour0,hour1", [(3,29,0,3), (10,25,1,2)])
def test_dst(month, day, hour0, hour1):
    start = datetime(2026, month, day, tzinfo=UTC)
    zone = ZoneInfo("Europe/London")
    window = rank(sample([12, 13], start), 120, zone=zone.key, now=start).primary
    assert window.end_utc-window.start_utc == 2*STEP
    assert window.start_utc.astimezone(zone).hour == hour0
    assert window.end_utc.astimezone(zone).hour == hour1


def test_midnight_and_incomplete():
    t = START.replace(hour=23)
    assert rank(sample([10, 20], t), 120).primary.end_utc.day == 20
    assert rank([interval()], 120).reason == Reason.EVIDENCE
    assert rank([interval(), interval(START+2*STEP)], 120).reason == Reason.EVIDENCE
    assert rank([replace(interval(), end_utc=START+STEP/2)], 30).reason == Reason.EVIDENCE
    assert rank([interval(), interval()]).reason == Reason.EVIDENCE
    assert rank([]).reason == Reason.EVIDENCE


@pytest.mark.parametrize("scores,eligible", [
    (["49.9999999999999999999999999999999"], True), ([50], False),
    ([10, "64.99999999999999999999999999999"], True), ([10, 65], False),
    ([37, 57], False), ([36, 57], True),
])
def test_strict_cutoffs(scores, eligible):
    plan = rank(sample(scores), 60*len(scores))
    assert bool(plan.primary) == eligible
    if not eligible:
        assert plan.reason == Reason.CONCERN


@pytest.mark.parametrize("bad", [
    interval(START+STEP, visibility_m=None), interval(START+STEP, us_aqi=151),
    interval(START+STEP, prefs=["air_quality"], us_aqi=101),
])
def test_second_interval_safeguards(bad):
    assert rank([interval(), bad], 120).reason == Reason.SAFEGUARD


def test_ties_and_precision():
    # 10/30 has mean 20 and score 23. The constant pair wins by lower peak.
    rows = sample([10, 30]) + sample([23, 23], START+3*STEP)
    assert rank(rows, 120).primary.start_utc == START+3*STEP
    first, second = sample([10, 10])
    assert rank([second, first]).primary.start_utc == START
    partial = replace(first, status="partial", limitations=("missing:start.pm10_ug_m3",))
    assert rank([partial, second]).primary.start_utc == second.start_utc
    assert rank([first, replace(second, baseline=D("9"))]).primary.start_utc == second.start_utc
    assert rank(sample(["10.00000000000000000000000000001", 10])).primary.start_utc == second.start_utc


def test_distinct_then_overlapping_alternatives():
    plan = rank(sample([10]*6), 120)
    assert [w.start_utc.hour for w in plan.alternatives] == [12, 14]
    assert not any(w.overlaps_previous for w in plan.alternatives)
    plan = rank(sample([10]*5), 120)
    assert [(w.start_utc.hour, w.overlaps_previous) for w in plan.alternatives] == [(12, False), (11, True)]
    assert not rank([interval()]).alternatives


@pytest.mark.parametrize("kwargs", [{"minutes": 90}, {"minutes": 30.0}, {"activity": "other2"}, {"period": "night"}])
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        rank([interval()], **kwargs)


def test_preference_reorders_two_eligible_windows():
    def compare(prefs):
        return rank([interval(START, prefs, us_aqi=100),
                     interval(START+4*STEP, prefs, us_aqi=40, apparent_temperature_c=-5)])

    general = compare([])
    air = compare(["air_quality"])
    assert [w.score for w in (general.primary, *general.alternatives)] == [17, D("19.25")]
    assert [w.score for w in (air.primary, *air.alternatives)] == [D("21.6725"), D("23.225")]
    assert air.primary.start_utc == general.alternatives[0].start_utc


def test_fallback_overlaps_alternative_only():
    # 10-12 is separate from both 13-15 and 14-16.
    plan = rank(sample([10, 10]) + sample([20, 20, 20], START+3*STEP), 120)
    assert [(w.start_utc.hour, w.overlaps_previous) for w in plan.alternatives] == [(13, False), (14, True)]


def test_thirty_minutes_at_end_and_no_fictional_starts():
    rows = sample([10, 20])
    plan = rank(rows, 30, "morning")
    assert plan.primary.end_utc == START + STEP/2
    assert plan.alternatives[0].start_utc == START + STEP
    assert rank(sample([10], START.replace(hour=11, minute=45)), 30, "morning").reason == Reason.PERIOD
