import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def make_client(settings):
    return AsyncClient(transport=ASGITransport(app=create_app(settings)), base_url="http://test")


@pytest.fixture
async def client(monkeypatch):
    for key in ("WG_APP_NAME", "WG_VERSION", "WG_FRONTEND_PORT"):
        monkeypatch.delenv(key, raising=False)
    async with make_client(Settings(_env_file=None)) as test_client:
        yield test_client


async def test_health(client):
    result = (await client.get("/health"))
    assert result.status_code == 200
    assert result.json() == {"name": "WinterGuard AI", "version": "0.1.0", "status": "ok"}
    assert (await client.post("/health")).status_code == 405


async def test_docs(client):
    assert "SwaggerUIBundle" in (await client.get("/docs")).text
    assert "get" in (await client.get("/openapi.json")).json()["paths"]["/health"]


async def test_environment(monkeypatch):
    monkeypatch.setenv("WG_APP_NAME", "Local")
    monkeypatch.setenv("WG_VERSION", "1.2.3")
    monkeypatch.setenv("WG_FRONTEND_PORT", "5173")
    settings = Settings(_env_file=None)
    assert settings.origins == ["http://localhost:5173", "http://127.0.0.1:5173"]
    async with make_client(settings) as client:
        assert (await client.get("/health")).json() == {"name": "Local", "version": "1.2.3", "status": "ok"}


async def test_invalid_port(monkeypatch):
    monkeypatch.setenv("WG_FRONTEND_PORT", "9999")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1"])
async def test_allowed_origin(client, host):
    origin = f"http://{host}:5181"
    headers = (await client.get("/health", headers={"Origin": origin})).headers
    assert headers["access-control-allow-origin"] == origin
    assert "access-control-allow-credentials" not in headers


async def test_restricted_cors(client):
    response = (await client.get("/health", headers={"Origin": "https://example.org"}))
    assert "access-control-allow-origin" not in response.headers
    assert (await client.options("/health", headers={
        "Origin": "http://localhost:5181", "Access-Control-Request-Method": "POST",
    })).status_code == 400
