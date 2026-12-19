"""No network. Check country handling and honest fallback with mock records."""

import pytest

from app.geocoding import normalize
from app.locations import Location, find_locations, split_country


@pytest.fixture
def anyio_backend():
    return "asyncio"


class Stub:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    async def search(self, name, country=None):
        self.calls.append((name, country))
        return self.rows.get(name, [])


def place(name, uid=1, country="GB", longitude=0):
    return Location(id=uid, name=name, country_code=country, latitude=51.5, longitude=longitude)


@pytest.mark.parametrize("query,expected", [
    ("London, Canada", ("London", "CA")), ("Sydney, AU", ("Sydney", "AU")),
    ("Cape Town South Africa", ("Cape Town", "ZA")), ("San José, USA", ("San José", "US")),
    ("Toronto, ON, Canada", ("Toronto, ON", "CA")), ("New York", ("New York", None)),
    ("Kreuzberg, Berlin", ("Kreuzberg, Berlin", None)), ("Paris, Texas, USA", ("Paris, Texas", "US")),
])
def test_split(query, expected):
    assert split_country(query) == expected


@pytest.mark.anyio
async def test_unicode_country_and_namesakes():
    stub = Stub({"London": [place("London"), place("London", 2, "CA")]})
    data = await find_locations(" London،   Canada ", stub)
    assert [r.id for r in data.results] == [2]
    assert stub.calls == [("London", "CA")]


@pytest.mark.anyio
@pytest.mark.parametrize("query,code", [("東京", "JP"), ("الدوحة", "QA"), ("الجيزة", "EG")])
async def test_script_names(query, code):
    assert code in {r.country_code for r in (await find_locations(query, Stub({}))).results}


@pytest.mark.anyio
async def test_nearby_district_only():
    stub = Stub({"Sampletown": [place("Sampletown")], "Oak": [
        place("Oak", 2, "US"), place("Oak", 3, longitude=20), place("Oak", 4, longitude=.01)]})
    rows = (await find_locations("Oak, Sampletown", stub)).results
    assert [r.id for r in rows] == [4]
    assert not rows[0].city_alternative
    assert len(stub.calls) == 3


@pytest.mark.anyio
async def test_city_alternative_preserves_identity():
    stub = Stub({"Sampletown": [place("Sampletown")], "Oak": [place("Oakridge", 2)]})
    rows = (await find_locations("Oak, Sampletown", stub)).results
    assert rows[0].city_alternative and rows[0].name == "Sampletown"
    assert rows[0].id == 1 and rows[0].longitude == 0


@pytest.mark.anyio
async def test_city_anchor_confines_search():
    stub = Stub({"Al Azizia": [place("Al Azizia", country="IQ")]})
    rows = (await find_locations("Al Azizia Doha", stub)).results
    assert len(rows) == 1 and rows[0].country_code == "QA"
    assert rows[0].city_alternative and rows[0].name == "Doha"
    assert stub.calls[-1] == ("Al Azizia", "QA")


@pytest.mark.anyio
async def test_bounded_prefix():
    stub = Stub({"Al Wa": [
        Location(id=3, name="Al Wa‘b", country_code="QA", latitude=25.27, longitude=51.49),
        Location(id=4, name="Al Wakrah", country_code="QA", latitude=25.17, longitude=51.60)]})
    rows = (await find_locations("Al Waab, Doha", stub)).results
    assert [r.id for r in rows] == [3] and len(stub.calls) == 3


def test_avoid_non_locality_features():
    rows = normalize({"results": [dict(place("Sample").model_dump(), feature_code=f)
                                  for f in ("AIRP", "MSQE", "ISLS", "PPLH", "PPLX")]})
    assert [r.feature_code for r in rows] == ["PPLX"]
