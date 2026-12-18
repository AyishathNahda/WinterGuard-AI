import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from .provider import ProviderError
from .geocoding import OpenMeteo
from .locations import CityQuery, Geocoder, LocationResults, find_locations

router = APIRouter(prefix="/api/v1", tags=["Locations"])


async def get_geocoder() -> AsyncIterator[Geocoder]:
    async with httpx.AsyncClient() as client:
        yield OpenMeteo(client)


@router.get("/locations")
async def locations(
    query: Annotated[CityQuery, Query(description="City name, optionally followed by a region")],
    provider: Annotated[Geocoder, Depends(get_geocoder)],
) -> LocationResults:
    try:
        async with asyncio.timeout(8):
            return await find_locations(query, provider)
    except TimeoutError:
        raise HTTPException(504, "Location search timed out.") from None
    except ProviderError as exc:
        raise HTTPException(exc.status, str(exc)) from None
