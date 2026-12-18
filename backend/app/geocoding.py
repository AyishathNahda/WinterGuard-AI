import asyncio

import httpx
from pydantic import ValidationError

from .locations import LIMIT, Location, SearchError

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
        for attempt in range(2):
            try:
                response = await self.client.get(URL, params=params, timeout=3.0)
                if response.status_code == 429:
                    raise SearchError(429, "Location search rate limited. Try again later.")
                if response.status_code >= 500:
                    failure = SearchError(503, "Location provider unavailable.")
                elif response.status_code != 200:
                    raise SearchError(502, "Location provider rejected the request.")
                else:
                    return normalize(response.json())
            except httpx.TimeoutException:
                failure = SearchError(504, "Location search timed out.")
            except httpx.RequestError:
                failure = SearchError(503, "Cannot reach location provider.")
            except (ValidationError, ValueError):
                raise SearchError(502, "Invalid location provider response.") from None
            if not attempt:
                await asyncio.sleep(0.2)
        raise failure
