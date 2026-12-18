"""Synthetic fixtures only. No outbound HTTP in this suite."""

import httpx
import pytest
from pydantic import ValidationError

from app.geocoding import OpenMeteo
from app.location_routes import get_geocoder
from app.locations import Coordinates
from app.main import create_app

pytestmark = pytest.mark.anyio
CITY = {"id": 7, "name": "Sample", "latitude": 10.2, "longitude": -5.1}


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def request(query, *responses):
    calls = []

    def handler(req):
        calls.append(req)
        item = responses[len(calls) - 1]
        if isinstance(item, Exception):
            raise item
        return item

    app = create_app()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as upstream:
        app.dependency_overrides[get_geocoder] = lambda: OpenMeteo(upstream)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            result = await client.get("/api/v1/locations", params={"query": query})
    return result, calls


def ok(rows):
    return httpx.Response(200, json={"results": rows})


async def test_search():
    row = dict(CITY, admin1="North", country="Example", country_code="GB", timezone="Europe/London")
    response, calls = await request("  São   A&B  ", ok([row, dict(CITY, id=8)]))
    assert response.status_code == 200
    assert dict(calls[0].url.params) == {
        "name": "São A&B", "language": "en", "format": "json", "count": "10"
    }
    first, second = response.json()["results"]
    assert first["region"] == "North" and first["timezone"] == "Europe/London"
    assert first["id"] != second["id"]
    assert all(second[k] is None for k in ("region", "country", "country_code", "timezone"))


async def test_alias_and_limit():
    rows = [dict(CITY, id=i) for i in range(1, 14)]
    response, calls = await request("Bangalore", ok([CITY]), ok(rows))
    assert [r.url.params["name"] for r in calls] == ["Bengaluru", "Bangalore"]
    assert len({x["id"] for x in response.json()["results"]}) == 10


@pytest.mark.parametrize("data", [{"results": []}, {"generationtime_ms": 1.1}])
async def test_no_matches(data):
    response, _ = await request("Sample", httpx.Response(200, json=data))
    assert response.status_code == 200 and response.json() == {"results": []}


@pytest.mark.parametrize("query", ["", "  ", " a ", "x" * 81, "123", "!!!"])
async def test_invalid_query(query):
    response, calls = await request(query)
    assert response.status_code == 422 and not calls


@pytest.mark.parametrize("bad", [
    {}, [], {"results": None}, {"results": [{}]}, {"results": [dict(CITY, latitude=91)]},
    {"results": [dict(CITY, longitude=-181)]}, {"results": [dict(CITY, latitude=True)]},
])
async def test_malformed(bad):
    response, _ = await request("Sample", httpx.Response(200, json=bad))
    assert response.status_code == 502


@pytest.mark.parametrize("failure,status,count", [
    (httpx.ReadTimeout("timeout"), 504, 2),
    (httpx.ConnectError("network"), 503, 2),
    (httpx.Response(503), 503, 2),
    (httpx.Response(400), 502, 1),
    (httpx.Response(429), 429, 1),
    (httpx.Response(200, content=b"invalid"), 502, 1),
])
async def test_errors(failure, status, count):
    response, calls = await request("Sample", failure, failure)
    assert response.status_code == status and len(calls) == count


async def test_retry_success():
    response, calls = await request("Sample", httpx.Response(502), ok([CITY]))
    assert response.status_code == 200 and len(calls) == 2


def test_coordinates_without_city():
    assert Coordinates(latitude=0, longitude=0).latitude == 0
    with pytest.raises(ValidationError):
        Coordinates(latitude=float("nan"), longitude=0)
