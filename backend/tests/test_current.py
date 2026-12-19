from datetime import UTC, datetime

import httpx
import pytest

from app.current_routes import CURRENT_PATH, get_client
from app.main import create_app

pytestmark = pytest.mark.anyio
POINT = {"latitude": 12.97123, "longitude": 77.59432}


@pytest.fixture
def anyio_backend():
    return "asyncio"


def payload(air):
    stamp = int(datetime.now(UTC).timestamp()) - (1800 if air else 300)
    data = {"us_aqi": (101, "USAQI")} if air else {
        "temperature_2m": (0, "°C"), "apparent_temperature": (-3, "°C"),
        "relative_humidity_2m": (50, "%"), "wind_speed_10m": (0, "km/h"),
        "visibility": (1500, "m")}
    return {"timezone": "Asia/Kolkata", "current": {"time": stamp, **{k: v for k, (v, _) in data.items()}},
            "current_units": {"time": "unixtime", **{k: u for k, (_, u) in data.items()}}}


async def post(weather, air, point=POINT):
    def handler(request):
        params = request.url.params
        assert params["latitude"] == "12.97" and params["longitude"] == "77.59"
        assert "current" in params and "hourly" not in params
        source = air if params["current"] == "us_aqi" else weather
        if isinstance(source, int):
            return httpx.Response(source)
        return httpx.Response(200, json=source)

    app = create_app()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as upstream:
        app.dependency_overrides[get_client] = lambda: upstream
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            result = await client.post(CURRENT_PATH, json=point)
    assert result.headers["cache-control"] == "no-store"
    assert "12.97123" not in result.text and "longitude" not in result.text
    return result


@pytest.mark.parametrize("aqi,category", [(0, "Good"), (100, "Moderate"),
                                          (101, "Unhealthy for Sensitive Groups"), (151, "Unhealthy")])
async def test_complete(aqi, category):
    air = payload(True)
    air["current"]["us_aqi"] = aqi
    result = await post(payload(False), air)
    data = result.json()
    assert result.status_code == 200 and data["status"] == "complete"
    assert data["weather"]["time_utc"] != data["air_quality"]["time_utc"]
    assert data["us_aqi_category"] == category
    assert data["wind_speed_kmh"] == data["temperature_c"] == 0
    assert data["visibility_m"] == 1500 and data["apparent_temperature_c"] == -3


@pytest.mark.parametrize("key,value", [("visibility", -1), ("visibility", None),
                                       ("relative_humidity_2m", 101), ("wind_speed_10m", "1"),
                                       ("temperature_2m", False)])
async def test_bad_field(key, value):
    weather = payload(False)
    weather["current"][key] = value
    data = (await post(weather, payload(True))).json()
    assert data["status"] == "partial" and data["us_aqi"] == 101
    assert data["apparent_temperature_c"] == -3


async def test_missing_and_unit_mismatch():
    w = payload(False)
    del w["current"]["visibility"]
    w["current_units"]["temperature_2m"] = "F"
    data = (await post(w, 429)).json()
    assert data["temperature_c"] is data["visibility_m"] is data["us_aqi_category"] is None
    assert data["air_quality"]["error_status"] == 429 and data["status"] == "partial"


@pytest.mark.parametrize("issue", ["hourly", "stale", "future", "timezone", "time_unit"])
async def test_reject_invalid_source(issue):
    w = payload(False)
    if issue == "hourly":
        w["hourly"] = w.pop("current")
    elif issue == "timezone":
        w["timezone"] = "Bad/Zone"
    elif issue == "time_unit":
        w["current_units"]["time"] = "iso8601"
    else:
        w["current"]["time"] += 7200 if issue == "future" else -7200
    data = (await post(w, payload(True))).json()
    assert data["weather"]["error_status"] == 502
    assert data["temperature_c"] is None and data["us_aqi"] == 101


async def test_outage():
    result = await post(429, 400)
    assert result.status_code == 503 and result.json()["status"] == "unavailable"


@pytest.mark.parametrize("bad", [{"latitude": 91}, {"longitude": "77"}, {"label": "private"}])
async def test_validation(bad):
    result = await post(None, None, POINT | bad)
    assert result.status_code == 422 and "private" not in result.text


async def test_cors():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app()), base_url="http://test") as c:
        for origin, code in [("http://127.0.0.1:5173", 200), ("https://example.org", 400)]:
            response = await c.options(CURRENT_PATH, headers={"origin": origin,
                "access-control-request-method": "POST", "access-control-request-headers": "content-type"})
            assert response.status_code == code
