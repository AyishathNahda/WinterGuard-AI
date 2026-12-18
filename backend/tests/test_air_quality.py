"""Synthetic air quality cases with a fixed clock and no network."""

from datetime import UTC, datetime
from unittest.mock import patch

import httpx
import pytest

from app.air_quality_provider import OpenMeteoAir
from app.air_quality_routes import get_air_provider
from app.main import create_app

pytestmark = pytest.mark.anyio
POINT = {"latitude": 12.97, "longitude": 77.59}
NOW = datetime(2026, 12, 31, 23, 45, tzinfo=UTC)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def sample():
    start = int(NOW.timestamp()) - 900
    return {
        "timezone": "Asia/Kolkata",
        "hourly_units": {"time": "unixtime", "us_aqi": "USAQI", "pm2_5": "μg/m³", "pm10": "μg/m³"},
        "hourly": {
            "time": [start + i * 3600 for i in range(27)],
            "us_aqi": list(range(27)), "pm2_5": [4.2] * 27, "pm10": [12.6] * 27,
        },
    }


async def fetch(payload, params=POINT):
    calls = []

    def handler(request):
        calls.append(request)
        if isinstance(payload, Exception):
            raise payload
        if isinstance(payload, httpx.Response):
            return payload
        return httpx.Response(200, json=payload)

    app = create_app()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as upstream:
        app.dependency_overrides[get_air_provider] = lambda: OpenMeteoAir(upstream)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as api:
            with patch("app.air_quality.datetime") as clock:
                clock.now.return_value = NOW
                result = await api.get("/api/v1/air-quality", params=params)
    return result, calls


async def test_direct_request(sample):
    result, calls = await fetch(sample)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    assert len(calls) == 1
    assert calls[0].url.host == "air-quality-api.open-meteo.com"
    assert calls[0].url.path == "/v1/air-quality"
    assert dict(calls[0].url.params) == {
        "latitude": "12.97", "longitude": "77.59", "timezone": "auto",
        "hourly": "us_aqi,pm2_5,pm10", "forecast_hours": "27", "timeformat": "unixtime",
    }
    body = result.json()
    assert body["timezone"] == "Asia/Kolkata" and body["source"] == "Open-Meteo"
    assert body["aqi_standard"] == "US AQI" and body["particulate_unit"] == "μg/m³"
    assert body["retrieved_at_utc"] == "2026-12-31T23:45:00Z"
    rows = body["hourly"]
    assert len(rows) == 24 and rows[-1]["time_utc"] == "2027-01-01T23:30:00Z"
    assert rows[0] == {
        "time_utc": "2027-01-01T00:30:00Z", "us_aqi": 1,
        "pm2_5_ug_m3": 4.2, "pm10_ug_m3": 12.6,
    }


@pytest.mark.parametrize("params", [
    {}, {"longitude": 10}, dict(POINT, latitude=91), dict(POINT, longitude=-181),
    dict(POINT, latitude="nan"), dict(POINT, longitude="inf"),
])
async def test_invalid_coordinates(sample, params):
    result, calls = await fetch(sample, params)
    assert result.status_code == 422 and not calls


async def test_missing_and_zero(sample):
    del sample["hourly"]["pm10"]
    del sample["hourly_units"]["pm10"]
    sample["hourly"]["us_aqi"][1] = None
    sample["hourly"]["pm2_5"][1:3] = [0, None]
    response, _ = await fetch(sample)
    first, second = response.json()["hourly"][:2]
    assert first["us_aqi"] is first["pm10_ug_m3"] is second["pm2_5_ug_m3"] is None
    assert first["pm2_5_ug_m3"] == 0


@pytest.mark.parametrize("key", ["time", "us_aqi", "pm2_5", "pm10"])
async def test_invalid_units(sample, key):
    sample["hourly_units"][key] = "European AQI"
    response, _ = await fetch(sample)
    assert response.status_code == 502


@pytest.mark.parametrize("key,value", [
    ("us_aqi", -1), ("pm2_5", -1.2), ("pm10", -2), ("us_aqi", True),
    ("pm10", "bad"), ("time", None), ("time", "yesterday"),
])
async def test_invalid_values(sample, key, value):
    sample["hourly"][key][1] = value
    response, _ = await fetch(sample)
    assert response.status_code == 502


@pytest.mark.parametrize("issue", [
    "gap", "duplicate", "length", "short", "zone", "time", "us_aqi", "pm2_5",
])
async def test_invalid_series(sample, issue):
    h = sample["hourly"]
    if issue == "gap":
        h["time"][4] += 60
    elif issue == "duplicate":
        h["time"][4] = h["time"][3]
    elif issue == "length":
        h["pm10"].pop()
    elif issue == "short":
        for values in h.values():
            del values[23:]
    elif issue == "zone":
        sample["timezone"] = "Invalid/Zone"
    else:
        del h[issue]
    response, _ = await fetch(sample)
    assert response.status_code == 502


@pytest.mark.parametrize("payload,status,count", [
    (httpx.ReadTimeout("timeout"), 504, 2), (httpx.ConnectError("offline"), 503, 2),
    (httpx.Response(429), 429, 1), (httpx.Response(503), 503, 2),
    (httpx.Response(400), 502, 1), (httpx.Response(200, content=b"bad"), 502, 1),
    ({}, 502, 1), ([], 502, 1),
])
async def test_failures(payload, status, count):
    result, calls = await fetch(payload)
    assert result.status_code == status and len(calls) == count
    assert "12.97" not in result.text and "77.59" not in result.text
