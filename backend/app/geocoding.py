import httpx
from .provider import request_json, ProviderError

from .locations import LIMIT, Location

URL = "https://geocoding-api.open-meteo.com/v1/search"


def normalize(payload: object) -> list[Location]:
    if not isinstance(payload, dict) or payload.get("error"):
        raise ValueError
    # The provider omits results for an empty search result.
    if "results" not in payload and isinstance(payload.get("generationtime_ms"), (int, float)):
        return []
    rows = payload.get("results")
    if not isinstance(rows, list):
        raise ValueError
    locations = []
    for row in rows[:LIMIT]:
        if not isinstance(row, dict):
            raise ValueError
        locations.append(Location.model_validate({**row, "region": row.get("admin1")}))
    return locations


class OpenMeteo:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def search(self, name: str) -> list[Location]:
        params = {"name": name, "count": LIMIT, "language": "en", "format": "json"}
        try:
            return normalize(await request_json(self.client, URL, params))
        except ValueError:
            raise ProviderError(502, "Invalid location provider response.") from None
