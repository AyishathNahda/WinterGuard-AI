"""Exercise the isolated demo in-process. No external calls are permitted."""
import asyncio
import socket

import httpx
import pytest

from demo_entry import POINT, START, app, forecast_for

POINT_BODY = POINT.model_dump(include={"latitude", "longitude"})
WALK = dict(POINT_BODY, duration_minutes=60, activity="walking", period="anytime")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Network access in demo")
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    # Windows asyncio creates a loopback socket pair when its event loop starts.
    connect = socket.socket.connect

    def local_only(sock, address):
        if address[0] not in ("127.0.0.1", "::1"):
            forbidden()
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)


def request(path, body=None):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://localhost/api/v1/") as client:
            return await client.get(path) if body is None else await client.post(path, json=body)
    return asyncio.run(run())


@pytest.mark.parametrize("scenario", ["winter", "snow", "smog"])
def test_forecast(scenario):
    data = forecast_for(scenario)
    assert data == forecast_for(scenario)
    assert data.reference_utc == START and data.available_count == 240
    assert data.complete_hours == 24
    assert "synthetic" in data.weather.source
    current = request("current?scenario=" + scenario, POINT_BODY).json()
    assert current["us_aqi"] == data.hourly[0].us_aqi
    assert current["apparent_temperature_c"] == data.hourly[0].apparent_temperature_c
    if scenario == "winter":
        assert current["apparent_temperature_c"] < -10 and current["us_aqi"] > 100


@pytest.mark.parametrize("duration", [30, 60, 120])
def test_windows(duration):
    result = request("plans?scenario=winter", dict(WALK, duration_minutes=duration)).json()
    assert result["status"] == "recommended"
    assert len(result["primary"]["evidence"]) == (2 if duration == 120 else 1)
    assert len(result["alternatives"]) == 2


def test_air_preference():
    base = request("plans?scenario=winter", WALK).json()["primary"]
    chosen = request("plans?scenario=winter", dict(WALK, preferences=["air_quality"])).json()["primary"]
    assert "T13:00" in base["start_local"] and "T15:00" in chosen["start_local"]
    assert chosen["evidence"][0]["us_aqi"] < base["evidence"][0]["us_aqi"]
    assert chosen["score"] > chosen["baseline_mean"]


@pytest.mark.parametrize(("scenario", "flag"), [("snow", "low_visibility"), ("smog", "aqi_all_profiles")])
def test_safeguards(scenario, flag):
    result = request("plans?scenario=" + scenario, WALK).json()
    assert result["reason"] == "independent_safeguard" and flag in result["safeguard_flags"]
    assert result["primary"] is None and result["alternatives"] == []


def test_isolation():
    assert request("plans", WALK).status_code == 422
    assert request("plans?scenario=live", WALK).status_code == 422
    assert request("plans?scenario=winter", dict(WALK, latitude=0)).status_code == 422
    assert request("locations?query=London").json()["results"] == []
    assert request("locations?query=Toronto").json()["results"][0]["country"] == "Canada"
