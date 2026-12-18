import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from .air_quality import AirForecast, AirProvider, forecast
from .air_quality_provider import OpenMeteoAir
from .locations import Coordinates
from .provider import ProviderError

air_router = APIRouter(prefix="/api/v1", tags=["Air quality"])


async def get_air_provider() -> AsyncIterator[AirProvider]:
    async with httpx.AsyncClient() as client:
        yield OpenMeteoAir(client)


@air_router.get("/air-quality")
async def air_quality(
    latitude: Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)],
    longitude: Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)],
    provider: Annotated[AirProvider, Depends(get_air_provider)],
    response: Response,
) -> AirForecast:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with asyncio.timeout(8):
            return await forecast(Coordinates(latitude=latitude, longitude=longitude), provider)
    except TimeoutError:
        raise HTTPException(504, "Air quality request timed out.") from None
    except ProviderError as exc:
        raise HTTPException(exc.status, str(exc)) from None
