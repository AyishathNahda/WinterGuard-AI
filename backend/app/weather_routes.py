import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from .locations import Coordinates
from .provider import ProviderError
from .weather import Forecast, WeatherProvider, forecast
from .weather_provider import OpenMeteoWeather

weather_router = APIRouter(prefix="/api/v1", tags=["Weather"])


def strip_query(record: logging.LogRecord) -> bool:
    if isinstance(record.args, tuple) and len(record.args) == 5:
        host, method, target, protocol, code = record.args
        record.args = (host, method, str(target).partition("?")[0], protocol, code)
    return True


def protect_logs() -> None:
    logging.getLogger("uvicorn.access").addFilter(strip_query)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


async def get_weather_provider() -> AsyncIterator[WeatherProvider]:
    async with httpx.AsyncClient() as client:
        yield OpenMeteoWeather(client)


@weather_router.get("/weather")
async def weather(
    latitude: Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)],
    longitude: Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)],
    provider: Annotated[WeatherProvider, Depends(get_weather_provider)],
    response: Response,
) -> Forecast:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with asyncio.timeout(8):
            return await forecast(Coordinates(latitude=latitude, longitude=longitude), provider)
    except TimeoutError:
        raise HTTPException(504, "Weather request timed out.") from None
    except ProviderError as exc:
        raise HTTPException(exc.status, str(exc)) from None
