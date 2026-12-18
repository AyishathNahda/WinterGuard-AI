"""Fixed synthetic forecast, no network or system clock dependency."""

from datetime import UTC, datetime
from unittest.mock import patch

import httpx
import pytest

from app.main import create_app
from app.weather_provider import OpenMeteoWeather
from app.weather_routes import get_weather_provider

pytestmark = pytest.mark.anyio
NOW = datetime(2026, 12, 31, 23, 45, tzinfo=UTC)
START = int(NOW.timestamp()) - 900
POINT = {"latitude": 12.97, "longitude": 77.59}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def sample():
    return {
        "timezone": "Asia/Kolkata",
        "hourly_units": {
            "time": "unixtime", "temperature_2m": "°C", "apparent_temperature": "°C",
            "relative_humidity_2m": "%", "wind_speed_10m": "km/h",
            "precipitation_probability": "%", "visibility": "m", "weather_code": "wmo code",
        },
        "hourly": {
            "time": [START + i * 3600 for i in range(27)],
            "temperature_2m": list(range(27)), "apparent_temperature": [-4.5] * 27,
            "relative_humidity_2m": [78] * 27, "wind_speed_10m": [12] * 27,
            "precipitation_probability": [0] * 27, "visibility": [500] * 27,
            "weather_code": [3] * 27,
        },
    }


async def fetch(data, params=POINT):
    calls = []

    def handler(request):
        calls.append(request)
        if isinstance(data, Exception):
            raise data
        if isinstance(data, httpx.Response):
            return data
        return httpx.Response(200, json=data)

    app = create_app()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        app.dependency_overrides[get_weather_provider] = lambda: OpenMeteoWeather(client)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as api:
            with patch("app.weather.datetime") as clock:
                clock.now.return_value = NOW
                response = await api.get("/api/v1/weather", params=params)
    return response, calls


async def test_direct_forecast(sample):
    response, calls = await fetch(sample)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    params = calls[0].url.params
    assert params["latitude"] == "12.97" and params["longitude"] == "77.59"
    assert params["timeformat"] == "unixtime" and params["timezone"] == "auto"
    assert params["temperature_unit"] == "celsius" and params["wind_speed_unit"] == "kmh"
    assert set(params["hourly"].split(",")) == set(sample["hourly"]) - {"time"}
    body = response.json()
    assert body["timezone"] == "Asia/Kolkata" and body["source"] == "Open-Meteo"
    assert body["retrieved_at_utc"] == "2026-12-31T23:45:00Z"
    rows = body["hourly"]
    assert len(rows) == 24 and rows[-1]["time_utc"] == "2027-01-01T23:30:00Z"
    assert rows[0] == {
        "time_utc": "2027-01-01T00:30:00Z", "temperature_c": 1,
        "apparent_temperature_c": -4.5, "relative_humidity_pct": 78,
        "precipitation_probability_pct": 0, "wind_speed_kmh": 12,
        "visibility_m": 500, "weather_code": 3,
    }


@pytest.mark.parametrize("params", [
    {}, {"latitude": 10}, dict(POINT, latitude=-91), dict(POINT, longitude=181),
    dict(POINT, latitude="nan"), dict(POINT, longitude="inf"), dict(POINT, latitude="abc"),
])
async def test_bad_coordinates(sample, params):
    response, calls = await fetch(sample, params)
    assert response.status_code == 422 and not calls


async def test_missing(sample):
    for key in ("visibility", "weather_code"):
        del sample["hourly"][key]
        del sample["hourly_units"][key]
    sample["hourly"]["temperature_2m"][1] = None
    response, _ = await fetch(sample)
    row = response.json()["hourly"][0]
    assert row["temperature_c"] is row["visibility_m"] is row["weather_code"] is None
    assert row["precipitation_probability_pct"] == 0


@pytest.mark.parametrize("key", ["temperature_2m", "relative_humidity_2m", "wind_speed_10m", "time"])
async def test_units(sample, key):
    sample["hourly_units"][key] = "wrong"
    response, _ = await fetch(sample)
    assert response.status_code == 502


@pytest.mark.parametrize("issue", ["length", "missing", "gap", "duplicate", "badtime", "zone", "humidity", "wind", "old", "future"])
async def test_invalid_forecast(sample, issue):
    h = sample["hourly"]
    if issue == "length":
        h["visibility"].pop()
    elif issue == "missing":
        del h["temperature_2m"]
    elif issue == "gap":
        h["time"][5] += 60
    elif issue == "duplicate":
        h["time"][2] = h["time"][1]
    elif issue == "badtime":
        h["time"][1] = "yesterday"
    elif issue == "zone":
        sample["timezone"] = "Nonexistent/Zone"
    elif issue == "humidity":
        h["relative_humidity_2m"][3] = 101
    elif issue == "wind":
        h["wind_speed_10m"][2] = -1
    else:
        h["time"] = [t + (-86400 if issue == "old" else 86400) for t in h["time"]]
    response, _ = await fetch(sample)
    assert response.status_code == 502


@pytest.mark.parametrize("failure,status,attempts", [
    (httpx.ReadTimeout("timeout"), 504, 2), (httpx.ConnectError("offline"), 503, 2),
    (httpx.Response(503), 503, 2), (httpx.Response(429), 429, 1),
    (httpx.Response(400), 502, 1), (httpx.Response(200, content=b"bad"), 502, 1),
    ([], 502, 1), ({}, 502, 1),
])
async def test_failures(failure, status, attempts):
    response, calls = await fetch(failure)
    assert response.status_code == status and len(calls) == attempts
    assert "12.97" not in response.text
