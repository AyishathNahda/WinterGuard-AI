"""Synthetic provider results. No internet or personal coordinates."""

import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import httpx
import pytest

from app.air_quality import AirHour
from app.air_quality_routes import get_air_provider
from app.environment import Series, Source, combine
from app.forecast_service import aggregate
from app.locations import Coordinates
from app.main import create_app
from app.provider import ProviderError
from app.weather import Hour
from app.weather_routes import get_weather_provider

REF = datetime(2026, 12, 31, 23, 29, 59, tzinfo=UTC)
START = REF + timedelta(seconds=1)
POINT = Coordinates(latitude=0, longitude=0)
STEP = timedelta(hours=1)


@pytest.fixture
def anyio_backend():
    return "asyncio"


def series(air=False, start=START, zone="Asia/Kolkata"):
    rows = []
    for i in range(24):
        t = start + i * STEP
        if air:
            rows.append(AirHour(time_utc=t, us_aqi=i, pm2_5_ug_m3=2, pm10_ug_m3=4))
        else:
            rows.append(Hour(time_utc=t, temperature_c=i, apparent_temperature_c=-1,
                             wind_speed_kmh=1, relative_humidity_pct=20,
                             precipitation_probability_pct=0, visibility_m=400, weather_code=0))
    return Series(metadata=Source(source="fixture", source_url="test", attribution="test",
                                  timezone=zone, retrieved_at_utc=REF), rows=rows)


def test_exact_join_and_year_boundary():
    air = series(True)
    air.rows.reverse()
    result = combine(REF, series(), air)
    assert result.completeness == "complete" and result.complete_hours == 24
    assert result.available_count == result.expected_count == 240
    assert result.hourly[0].time_utc == START
    assert result.hourly[1].time_utc.year == 2027
    for i, row in enumerate(result.hourly):
        assert row.temperature_c == row.us_aqi == i and row.time_utc.minute == 30


@pytest.mark.parametrize("minutes,matches", [(60, 23), (30, 0), (-60, 23)])
def test_offset(minutes, matches):
    air = series(True, START + timedelta(minutes=minutes))
    result = combine(REF, series(), air)
    assert result.air_quality.matched_hours == matches
    assert result.available_count == 168 + 3 * matches
    assert result.completeness == "partial"
    if minutes > 0:
        assert result.hourly[0].us_aqi is None
    if minutes == 60:
        assert result.hourly[1].us_aqi == 0


def test_gaps_and_nulls():
    w, a = series(), series(True)
    w.rows.pop(2)
    a.rows.pop(2)
    a.rows.pop(0)
    w.rows[0].visibility_m = None
    result = combine(REF, w, a)
    assert result.available_count == 226 and result.complete_hours == 22
    assert result.hourly[2].completeness == "insufficient"
    assert result.hourly[0].available_count == 6
    assert "visibility_m" in result.hourly[0].missing
    assert result.hourly[3].us_aqi == 3


def test_duplicate_discards_ambiguous_source():
    a = series(True)
    a.rows.append(a.rows[0])
    result = combine(REF, series(), a)
    assert result.air_quality.error_status == 502 and result.available_count == 168


def test_zone_conflict():
    result = combine(REF, series(), series(True, zone="UTC"))
    assert result.completeness == "partial"
    assert result.air_quality.timezone == "UTC" and result.timezone == "Asia/Kolkata"


@pytest.mark.parametrize("month,day,local_hours", [(3, 29, [0, 2]), (10, 25, [1, 1])])
def test_dst(month, day, local_hours):
    start = datetime(2026, month, day, tzinfo=UTC)
    zone = "Europe/London"
    result = combine(start, series(False, start, zone), series(True, start, zone))
    assert len({x.time_utc for x in result.hourly}) == 24
    assert [x.time_utc.astimezone(ZoneInfo(zone)).hour for x in result.hourly[:2]] == local_hours


class Fake:
    source = source_url = attribution = "fixture"

    def __init__(self, air=False, status=None, gate=None):
        self.air, self.status, self.gate = air, status, gate
        self.started = asyncio.Event()
        self.finished = asyncio.Event()

    async def fetch(self, point):
        self.started.set()
        try:
            if self.gate:
                await self.gate.wait()
            if self.status:
                raise ProviderError(self.status, "failure")
            return "Asia/Kolkata", series(self.air).rows
        finally:
            self.finished.set()


@pytest.mark.anyio
async def test_concurrent_and_reference_across_boundary():
    w, a = Fake(), Fake(True)
    w.gate, a.gate = a.started, w.started
    with patch("app.forecast_service.datetime") as ref, patch("app.weather.datetime") as wc, patch("app.air_quality.datetime") as ac:
        ref.now.return_value = wc.now.return_value = REF
        ac.now.return_value = START + timedelta(seconds=2)
        result = await aggregate(POINT, w, a, deadline=1)
    assert result.reference_utc == REF and result.hourly[0].time_utc == START
    assert result.air_quality.retrieved_at_utc > result.weather.retrieved_at_utc
    assert result.complete_hours == 24


@pytest.mark.anyio
async def test_deadline():
    a = Fake(True, gate=asyncio.Event())
    with patch("app.forecast_service.datetime") as clock:
        clock.now.return_value = REF
        result = await aggregate(POINT, Fake(), a, deadline=0.05)
    assert result.air_quality.error_status == 504 and a.finished.is_set()
    assert result.available_count == 168


@pytest.mark.anyio
async def test_cancellation():
    gate = asyncio.Event()
    w, a = Fake(gate=gate), Fake(True, gate=gate)
    task = asyncio.create_task(aggregate(POINT, w, a))
    await asyncio.wait_for(asyncio.gather(w.started.wait(), a.started.wait()), 1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert w.finished.is_set() and a.finished.is_set()


@pytest.mark.anyio
@pytest.mark.parametrize("weather,air,code,count", [
    (None, None, 200, 240), (None, 429, 200, 168), (504, None, 200, 72),
    (503, 504, 503, 0),
])
async def test_endpoint(weather, air, code, count):
    app = create_app()
    app.dependency_overrides[get_weather_provider] = lambda: Fake(status=weather)
    app.dependency_overrides[get_air_provider] = lambda: Fake(True, air)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        with patch("app.forecast_service.datetime") as clock:
            clock.now.return_value = REF
            response = await client.get("/api/v1/forecast", params=POINT.model_dump())
        assert response.status_code == code and response.headers["cache-control"] == "no-store"
        data = response.json()
        assert data["available_count"] == count
        assert data["weather"]["error_status"] == weather
        assert data["air_quality"]["error_status"] == air
        if not count:
            assert data["hourly"] == [] and data["completeness"] == "insufficient"


@pytest.mark.anyio
@pytest.mark.parametrize("params", [{}, {"latitude": 91, "longitude": 0}, {"latitude": 0, "longitude": "nan"}])
async def test_invalid(params):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app()), base_url="http://test") as client:
        assert (await client.get("/api/v1/forecast", params=params)).status_code == 422


def test_mixed_offsets_within_source():
    air = series(True)
    air.rows[2].time_utc += timedelta(minutes=15)
    result = combine(REF, series(), air)
    assert result.air_quality.error_status == 502
    assert result.available_count == 168 and result.completeness == "partial"
