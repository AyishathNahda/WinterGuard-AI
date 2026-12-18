from typing import Annotated, Protocol

from pydantic import BaseModel, Field, StringConstraints

CityQuery = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
LIMIT = 10


class Coordinates(BaseModel):
    latitude: float = Field(strict=True, ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(strict=True, ge=-180, le=180, allow_inf_nan=False)


class Location(Coordinates):
    id: int = Field(strict=True, gt=0)
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    region: str | None = None
    country: str | None = None
    country_code: str | None = Field(None, pattern="^[A-Z]{2}$")
    timezone: str | None = None


class LocationResults(BaseModel):
    results: list[Location]


class SearchError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class Geocoder(Protocol):
    async def search(self, name: str) -> list[Location]: ...


async def find_locations(query: str, provider: Geocoder) -> LocationResults:
    name = " ".join(query.split())
    if not any(c.isalpha() for c in name) or any(c.isdigit() for c in name):
        raise SearchError(422, "Enter a city name, without a street number or postal code.")
    names = ["Bengaluru", name] if name.casefold() == "bangalore" else [name]
    matches: dict[int, Location] = {}
    for term in names:
        for location in await provider.search(term):
            matches.setdefault(location.id, location)
    return LocationResults(results=list(matches.values())[:LIMIT])
