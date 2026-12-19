import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Annotated, Protocol

from pydantic import BaseModel, Field, StringConstraints

from .provider import ProviderError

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
    feature_code: str | None = None
    city_alternative: bool = False


class LocationResults(BaseModel):
    results: list[Location]


class Geocoder(Protocol):
    async def search(self, name: str, country: str | None = None) -> list[Location]: ...


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if c.isalnum())


COUNTRIES = json.loads(Path(__file__).with_name("countries.json").read_text(encoding="utf8"))
NAMES = {fold(name): code for code, (_, name) in COUNTRIES.items()}
CODES = {alias: code for code, (long_code, _) in COUNTRIES.items() for alias in (code, long_code)}
CODES["UK"] = "GB"


def city_index() -> dict[str, list[Location]]:
    index: dict[str, list[Location]] = {}
    data = json.loads(Path(__file__).with_name("city_names.json").read_text(encoding="utf8"))
    for uid, name, code, lat, lon, zone, aliases in data:
        if code not in COUNTRIES:
            continue
        city = Location(id=uid, name=name, country_code=code, country=COUNTRIES[code][1],
                        latitude=lat, longitude=lon, timezone=zone)
        for key in {fold(a) for a in [name, *aliases]}:
            if len(key) >= 2:
                index.setdefault(key, []).append(city)
    return index


CITIES = city_index()


def split_country(query: str) -> tuple[str, str | None]:
    # Keep compound place names intact. Short ISO codes require a comma.
    head, comma, tail = query.rpartition(", ")
    if comma:
        code = NAMES.get(fold(tail)) or CODES.get(tail.upper())
        return (head, code) if code else (query, None)
    words = query.split()
    for index in range(1, len(words)):
        suffix = " ".join(words[index:])
        if len(suffix) > 3 and (code := NAMES.get(fold(suffix))):
            return " ".join(words[:index]), code
    return query, None


def near(point: Location, city: Location) -> bool:
    if not city.country_code or point.country_code != city.country_code:
        return False
    dy = point.latitude - city.latitude
    dx = abs(point.longitude - city.longitude)
    return math.hypot(dy, min(dx, 360 - dx) * math.cos(math.radians(city.latitude))) * 111.2 <= 35


async def find_locations(query: str, provider: Geocoder) -> LocationResults:
    text = unicodedata.normalize("NFKC", query).translate(str.maketrans("،，’–—", ",,'--"))
    text = ", ".join(" ".join(s.split()) for s in text.split(",") if s.strip())
    if not any(c.isalpha() for c in text) or any(c.isdigit() for c in text):
        raise ProviderError(422, "Enter a place name without a street number or postal code.")
    name, country = split_country(text)
    cache: dict[str, list[Location]] = {}

    async def lookup(term: str) -> list[Location]:
        if len(term) < 2:
            return []
        if term not in cache:
            rows = await provider.search(term, country) if country else await provider.search(term)
            cache[term] = [r for r in rows if not country or r.country_code == country]
        return cache[term]

    # Preserve the existing alias contract. Other transliterations use provider alternate names.
    matches = {}
    terms = ["Bengaluru", name] if name.casefold() == "bangalore" else [name]
    for term in terms:
        for row in await lookup(term):
            matches.setdefault(row.id, row)
    # Supplement script/diacritic variants when the provider has no exact spelling.
    if "," not in name and not any(fold(row.name) == fold(name) for row in matches.values()):
        for city in CITIES.get(fold(name), []):
            if not country or city.country_code == country:
                matches.setdefault(city.id, city)
    if matches:
        ordered = sorted(matches.values(), key=lambda r: fold(r.name) != fold(name.split(",")[0])
                         and r not in CITIES.get(fold(name), []))
        return LocationResults(results=ordered[:LIMIT])

    # A failed neighbourhood query can resolve a city anchor. Never label the
    # anchor as the requested neighbourhood or assume every namesake is nearby.
    area, _, anchor = name.rpartition(", ")
    if not area and len(name.split()) >= 3:
        parts = name.split()
        for i in range(1, len(parts)):
            suffix = " ".join(parts[i:])
            if fold(suffix) in CITIES:
                area, anchor = " ".join(parts[:i]), suffix
                break
    if area and len(anchor) >= 3:
        local = [r for r in CITIES.get(fold(anchor), []) if not country or r.country_code == country]
        cities = local if len(local) == 1 else [
            r for r in await lookup(anchor)
            if fold(r.name) == fold(anchor) and r.feature_code not in ("PPLX", "PPLL")
        ]
        major = [r for r in cities if r.feature_code in ("PPLA", "PPLC")]
        cities = major or cities
        if cities:
            if len({city.country_code for city in cities}) == 1:
                country = cities[0].country_code
            candidates = await lookup(area)
            # A doubled vowel can represent a transliterated glottal stop. A
            # short prefix is only a lookup aid. Verify the full name and proximity.
            repeated = re.search(r"([aeiou])\1", area.casefold())
            if not candidates and repeated and repeated.start() >= 3 and len(cache) < 3:
                candidates = await lookup(area[:repeated.start() + 1])
            def spelling(value: str) -> str:
                return re.sub(r"([aeiou])\1", r"\1", fold(value))
            districts = [r for r in candidates if spelling(r.name) == spelling(area)
                         and any(near(r, city) for city in cities) and fold(r.name) != fold(anchor)]
            if districts:
                return LocationResults(results=districts[:LIMIT])
            return LocationResults(results=[r.model_copy(update={"city_alternative": True}) for r in cities[:3]])
    # One bounded retry for diacritics, punctuation and common transliteration endings.
    plain = "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c))
    plain = " ".join(re.sub(r"[-.'’]", " ", plain).split())
    if plain == name:
        plain = re.sub(r"iyah?$", "ia", plain, flags=re.I)
    if plain != name and "," not in name and len(cache) < 3:
        return LocationResults(results=(await lookup(plain))[:LIMIT])
    return LocationResults(results=[])
