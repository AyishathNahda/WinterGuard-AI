"""SAM Local verification. The real-provider journey requires explicit opt-in."""
import os

import httpx
import pytest

BASE = "http://127.0.0.1:3001"
POINT = {"latitude": 51.51, "longitude": -0.13}


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE, trust_env=False, timeout=30) as session:
        yield session


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-winterguard-mode"] == "live"
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["name"] == "WinterGuard AI"


@pytest.mark.parametrize("path", ["current", "plans"])
def test_origins_and_private_validation(client, path):
    url = "/api/v1/" + path
    headers = {"origin": "http://127.0.0.1:5173", "access-control-request-method": "POST"}
    allowed = client.options(url, headers=headers)
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == headers["origin"]
    headers["origin"] = "http://127.0.0.1:5174"
    denied = client.options(url, headers=headers)
    assert denied.status_code == 400 and "access-control-allow-origin" not in denied.headers
    invalid = client.post(url, json={"private-marker": "private-value"})
    assert invalid.status_code == 422 and "private-" not in invalid.text
    assert invalid.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("path", ["current", "plans"])
def test_replay_blocked_before_provider_access(client, path):
    response = client.post("/api/v1/" + path, params={"scenario": "winter"}, json=POINT)
    assert response.status_code == 400 and "demo server" in response.text


@pytest.mark.skipif(os.getenv("WG_TEST_LIVE") != "1", reason="Local provider smoke test is opt-in")
def test_public_city_journey(client):
    locations = client.get("/api/v1/locations", params={"query": "London"})
    locations.raise_for_status()
    city = next(c for c in locations.json()["results"] if c["country_code"] == "GB")
    point = {key: round(city[key], 2) for key in POINT}
    current = client.post("/api/v1/current", json=point)
    current.raise_for_status()
    assert current.json()["weather"]["timezone"] == "Europe/London"
    assert current.json()["status"] in ("complete", "partial")
    result = client.post("/api/v1/plans", json=dict(point, activity="walking",
                         duration_minutes=60, period="anytime", preferences=["air_quality"]))
    result.raise_for_status()
    for response in (locations, current, result):
        assert response.headers["x-winterguard-mode"] == "live"
        assert response.headers["cache-control"] == "no-store"
    plan = result.json()
    assert plan["preferences"] == ["air_quality"]
    assert plan["status"] in ("recommended", "no_clearly_favourable_window")
    assert "open-meteo" in plan["weather"]["source_url"]
    if plan["status"] == "recommended":
        assert 0 <= plan["primary"]["score"] < 50 and len(plan["alternatives"]) <= 2
    else:
        assert plan["primary"] is None and plan["alternatives"] == []
