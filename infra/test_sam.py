"""Explicit integration suite. Start infra/start-demo.ps1 first."""
import httpx
import pytest

BASE = "http://127.0.0.1:3000"
POINT = dict(latitude=43.65, longitude=-79.38)


@pytest.mark.parametrize("path", ["/health", "/api/v1/locations?query=Toronto",
                                  "/api/v1/weather", "/api/v1/air-quality", "/api/v1/forecast"])
def test_read(path):
    params = dict(POINT, scenario="winter") if path.startswith(("/api/v1/w", "/api/v1/a", "/api/v1/f")) else {}
    result = httpx.get(BASE + path, params=params or None, timeout=25, trust_env=False)
    assert result.status_code == 200 and result.headers["x-winterguard-mode"] == "synthetic"
    assert "open-meteo" not in result.text.lower()


@pytest.mark.parametrize("scenario", ["winter", "snow", "smog"])
def test_journey(scenario):
    with httpx.Client(base_url=BASE, trust_env=False, timeout=25) as client:
        params = {"scenario": scenario}
        now = client.post("/api/v1/current", params=params, json=POINT)
        assert now.status_code == 200 and now.json()["status"] == "complete"
        body = dict(POINT, activity="walking", duration_minutes=60, period="anytime")
        results = []
        for preferences in ([], ["air_quality"]):
            reply = client.post("/api/v1/plans", params=params, json=dict(body, preferences=preferences))
            assert reply.status_code == 200 and reply.headers["cache-control"] == "no-store"
            results.append(reply.json())
        if scenario == "winter":
            assert [row["primary"]["start_local"][11:16] for row in results] == ["13:00", "15:00"]
            assert all(len(row["alternatives"]) == 2 for row in results)
        else:
            assert all(row["reason"] == "independent_safeguard" and not row["primary"] for row in results)
