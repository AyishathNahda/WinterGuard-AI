"""Synthetic planning requests through FastAPI, aggregation and the real RiskShield engine."""

from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import httpx
import pytest

from app.air_quality import AirHour
from app.air_quality_routes import get_air_provider
from app.main import create_app
from app.provider import ProviderError
from app.weather import Hour
from app.weather_routes import get_weather_provider

pytestmark = pytest.mark.anyio
PATH = "/api/v1/plans"
BODY = dict(latitude=12.97, longitude=77.59, activity="walking", duration_minutes=60,
            period="anytime", location_label="Synthetic example")
START = datetime(2026, 12, 19, 4, 30, tzinfo=UTC)
REF = START - timedelta(minutes=5)


@pytest.fixture
def anyio_backend():
    return "asyncio"


class Fixture:
    source_url = "https://example.org/"
    attribution = "Synthetic measurements"

    def __init__(self, air=False, zone="Asia/Kolkata", error=None, **changes):
        self.source = "Synthetic air" if air else "Synthetic weather"
        self.calls = []
        self.error = error
        self.zone = zone
        self.rows = []
        for i in range(24):
            time = START + timedelta(hours=i)
            if air:
                row = AirHour(time_utc=time, us_aqi={0: 100, 2: 40}.get(i, 180),
                              pm2_5_ug_m3=2, pm10_ug_m3=5)
            else:
                row = Hour(time_utc=time, apparent_temperature_c=-5 if i == 2 else 10,
                           temperature_c=11, wind_speed_kmh=20, relative_humidity_pct=50,
                           visibility_m=6000, weather_code=1,
                           precipitation_probability_pct=10 if i else 80)
            self.rows.append(row.model_copy(update=changes))

    async def fetch(self, point):
        self.calls.append(point.model_dump())
        if self.error:
            raise self.error
        return self.zone, self.rows


async def post(body=BODY, weather=None, air=None):
    weather = weather or Fixture()
    air = air or Fixture(True)
    app = create_app()
    app.dependency_overrides[get_air_provider] = lambda: air
    app.dependency_overrides[get_weather_provider] = lambda: weather
    with ExitStack() as stack:
        for module in ("forecast_service", "weather", "air_quality", "plan_routes"):
            stack.enter_context(patch(f"app.{module}.datetime")).now.return_value = REF
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as client:
            response = await client.post(PATH, json=body)
    assert response.headers["cache-control"] == "no-store"
    assert air.calls == weather.calls == ([] if response.status_code == 422 else [
        {"latitude": body["latitude"], "longitude": body["longitude"]}])
    return response


@pytest.mark.parametrize("minutes", [30, 60, 120])
async def test_supported(minutes):
    body = dict(BODY, duration_minutes=minutes, preferences=["wind", "air_quality", "wind"])
    del body["location_label"]
    response = await post(body, air=Fixture(True, us_aqi=40))
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "recommended" and data["location_label"] is None
    assert data["preferences"] == ["air_quality", "wind"]
    assert "latitude" not in data and "longitude" not in data
    assert data["reference_utc"] == data["weather"]["retrieved_at_utc"] == "2026-12-19T04:25:00Z"
    assert len(data["alternatives"]) == 2 and data["available_count"] == 240
    for w in [data["primary"], *data["alternatives"]]:
        assert len(w["evidence"]) == (2 if minutes == 120 else 1)
        assert isinstance(w["score"], float)
        assert w["start_local"].endswith("+05:30")
        assert datetime.fromisoformat(w["end_local"]) - datetime.fromisoformat(
            w["start_utc"]) == timedelta(minutes=minutes)
        assert "Air quality +" in w["preference_effect"] and w["factors"]
        for row in w["evidence"]:
            assert row["precipitation_probability_pct"] == 10
            assert row["us_aqi_category"] == "Good"
            assert sum(c["total"] for c in row["components"]) == pytest.approx(row["personalised"])
            assert all(isinstance(c["adjustment"], float) for c in row["components"])


async def test_reversal():
    plain = (await post()).json()
    adjusted = (await post(dict(BODY, preferences=["air_quality"]))).json()
    assert plain["primary"]["score"] == 17
    assert adjusted["primary"]["score"] == 21.6725
    assert adjusted["primary"]["start_local"] == "2026-12-19T12:00:00+05:30"
    assert adjusted["alternatives"][0]["score"] == 23.225
    assert adjusted["alternatives"][0]["start_utc"] == plain["primary"]["start_utc"]
    assert "lower window concern" in adjusted["alternatives"][0]["comparison"]


@pytest.mark.parametrize("change", [
    {"latitude": -91}, {"longitude": 181}, {"latitude": True}, {"longitude": "77"},
    {"activity": "run"}, {"period": "night"}, {"duration_minutes": 30.0},
    {"duration_minutes": "60"}, {"duration_minutes": 45}, {"preferences": "cold"},
    {"preferences": ["secret-value"]}, {"location_label": " "}, {"location_label": 1},
    {"location_label": "x"*101}, {"timezone": "UTC"}, {"preferences": [True]},
])
async def test_invalid(change):
    result = await post(dict(BODY, **change))
    assert result.status_code == 422
    assert "secret-value" not in result.text and "Synthetic example" not in result.text


async def test_missing_request():
    assert (await post({})).status_code == 422


@pytest.mark.parametrize("source,flag", [
    (Fixture(visibility_m=None), "visibility_unverified"),
    (Fixture(True, us_aqi=180), "aqi_all_profiles"),
])
async def test_safeguard(source, flag):
    result = await post(**({"air": source} if "air" in source.source else {"weather": source}))
    data = result.json()
    assert result.status_code == 200 and data["status"] == "no_clearly_favourable_window"
    assert data["primary"] is None and not data["alternatives"]
    assert data["exclusions"] == {"independent_safeguard": 23}
    assert flag in data["safeguard_flags"]


async def test_partial():
    air = Fixture(True, pm10_ug_m3=None)
    air.rows.pop(2)
    data = (await post(air=air)).json()
    assert data["completeness"] == "partial" and data["missing_counts"]["us_aqi"] == 1
    assert data["primary"]["evidence"][0]["missing"] == ["missing:start.pm10_ug_m3"]
    assert data["exclusions"]["insufficient_forecast_evidence"] == 1


async def test_missing_essential():
    data = (await post(weather=Fixture(apparent_temperature_c=None))).json()
    assert data["primary"] is None and data["reason"] == "insufficient_forecast_evidence"
    assert data["missing_counts"]["apparent_temperature_c"] == 24


async def test_conflict():
    data = (await post(air=Fixture(True, zone="Europe/London"))).json()
    assert data["timezone"] is None and data["primary"] is None
    assert "timezone" in data["explanation"]


@pytest.mark.parametrize("weather,air", [(502, None), (None, 504), (503, 502)])
async def test_unavailable(weather, air):
    result = await post(weather=Fixture(error=weather and ProviderError(weather, "secret-value")),
                        air=Fixture(True, error=air and ProviderError(air, "secret-value")))
    data = result.json()
    assert result.status_code == 503 and data["status"] == "provider_unavailable"
    assert data["primary"] is None and "secret-value" not in result.text
    assert data["weather"]["error_status"] == weather and data["air_quality"]["error_status"] == air
    assert sum(data["missing_counts"].values()) == 240 - data["available_count"]


@pytest.mark.parametrize("error,status", [(RuntimeError, 500), (TimeoutError, 504)])
async def test_unexpected(error, status):
    with patch("app.plan_routes.plan_activity", side_effect=error("secret-value")):
        result = await post()
    assert result.status_code == status and "secret-value" not in result.text


async def test_preflight():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app()),
                                 base_url="http://test") as client:
        for origin, status in [("http://localhost:5173", 200), ("https://example.org", 400)]:
            result = await client.options(PATH, headers={"Origin": origin,
                "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
            assert result.status_code == status


async def test_provider_exception():
    result = await post(weather=Fixture(error=RuntimeError("secret-value")))
    assert result.status_code == 500 and "secret-value" not in result.text


async def test_period_filter():
    data = (await post(dict(BODY, period="afternoon", activity="errands"))).json()
    assert data["primary"]["start_local"] == "2026-12-19T12:00:00+05:30"
    assert not data["alternatives"]
    assert "errands" in data["explanation"]
