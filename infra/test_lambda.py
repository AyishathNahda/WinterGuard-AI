"""Run separately from the local app suite with the deployment adapter on PYTHONPATH."""
import asyncio
import json
import logging
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from app.config import Settings

ORIGIN = "https://main.dexample123.amplifyapp.com"


@pytest.fixture(scope="module")
def invoke():
    old_level = logging.root.manager.disable
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("WG_FRONTEND_ORIGIN", ORIGIN)
            from lambda_entry import handler
            yield lambda event: handler(event, None)
    finally:
        logging.disable(old_level)
        asyncio.set_event_loop(None)
        loop.close()


def event(path, method="GET", origin=ORIGIN):
    return {"version": "2.0", "rawPath": path, "rawQueryString": "",
            "headers": {"origin": origin, "content-type": "application/json",
                        "access-control-request-method": "POST"},
            "requestContext": {"http": {"method": method, "path": path, "sourceIp": "192.0.2.1"}}}


def test_health(invoke):
    reply = invoke(event("/health"))
    assert reply["statusCode"] == 200 and json.loads(reply["body"])["status"] == "ok"
    assert reply["headers"]["cache-control"] == "no-store"
    assert reply["headers"]["access-control-allow-origin"] == ORIGIN


@pytest.mark.parametrize("path", ["/api/v1/plans", "/api/v1/current"])
def test_production_preflight(invoke, path):
    assert invoke(event(path, "OPTIONS"))["statusCode"] == 200
    for other in ["http://localhost:5173", "https://other.dexample123.amplifyapp.com"]:
        reply = invoke(event(path, "OPTIONS", other))
        assert reply["statusCode"] == 400
        assert "access-control-allow-origin" not in reply["headers"]


def test_private_input(invoke, capsys, caplog):
    marker = "sensitive-test-input"
    reply = invoke(dict(event("/api/v1/plans", "POST"), body=json.dumps({"activity": marker})))
    assert reply["statusCode"] == 422
    assert invoke({"invalid": marker})["statusCode"] == 500
    assert marker not in str(capsys.readouterr()) + caplog.text


@pytest.mark.parametrize("origin", ["*", "http://localhost:5173", ORIGIN + "/", ORIGIN + "?key=1"])
def test_invalid_origin(origin):
    with pytest.raises(ValidationError):
        Settings(frontend_origin=origin)


def test_package():
    root = Path(__file__).resolve().parents[1]
    with ZipFile(root / ".aws-sam/lambda.zip") as bundle:
        for path in (root / "backend/app").rglob("*"):
            if path.suffix in (".py", ".json"):
                assert bundle.read(path.relative_to(root / "backend").as_posix()) == path.read_bytes()
        assert bundle.read("lambda_entry.py") == (root / "backend/lambda_entry.py").read_bytes()
        assert "mangum/adapter.py" in bundle.namelist()


def test_synthetic_recommendation(invoke, monkeypatch):
    from tests.test_plans import BODY, REF, Fixture, get_air_provider, get_weather_provider
    from lambda_entry import app

    monkeypatch.setitem(app.dependency_overrides, get_weather_provider, lambda: Fixture())
    monkeypatch.setitem(app.dependency_overrides, get_air_provider, lambda: Fixture(True, us_aqi=40))
    with ExitStack() as stack:
        for module in ("forecast_service", "weather", "air_quality", "plan_routes"):
            stack.enter_context(patch(f"app.{module}.datetime")).now.return_value = REF
        request = dict(event("/api/v1/plans", "POST"), body=json.dumps(BODY))
        response = invoke(request)
    assert response["statusCode"] == 200
    plan = json.loads(response["body"])
    assert plan["status"] == "recommended"
    assert len(plan["alternatives"]) == 2
    assert plan["primary"]["start_local"].endswith("+05:30")
    assert "latitude" not in plan and "longitude" not in plan
