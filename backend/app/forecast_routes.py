from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from .air_quality import AirProvider
from .air_quality_routes import get_air_provider
from .environment import EnvironmentalForecast
from .forecast_service import aggregate
from .locations import Coordinates
from .weather import WeatherProvider
from .weather_routes import get_weather_provider

forecast_router = APIRouter(prefix="/api/v1", tags=["Environmental forecast"])


@forecast_router.get("/forecast", responses={503: {"model": EnvironmentalForecast}})
async def forecast(
    latitude: Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)],
    longitude: Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)],
    weather: Annotated[WeatherProvider, Depends(get_weather_provider)],
    air: Annotated[AirProvider, Depends(get_air_provider)],
    response: Response,
) -> EnvironmentalForecast:
    response.headers["Cache-Control"] = "no-store"
    result = await aggregate(Coordinates(latitude=latitude, longitude=longitude), weather, air)
    if not result.hourly:
        response.status_code = 503
    return result
