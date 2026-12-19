import asyncio
from datetime import UTC, datetime

from . import air_quality, weather
from .environment import EnvironmentalForecast, Series, Source, combine
from .locations import Coordinates
from .provider import ProviderError


async def aggregate(
    point: Coordinates, weather_provider: weather.WeatherProvider,
    air_provider: air_quality.AirProvider, *, deadline: float = 8.0,
) -> EnvironmentalForecast:
    reference = datetime.now(UTC)
    providers = (weather_provider, air_provider)
    tasks = [
        asyncio.create_task(weather.retrieve(point, weather_provider)),
        asyncio.create_task(air_quality.retrieve(point, air_provider)),
    ]
    try:
        _, pending = await asyncio.wait(tasks, timeout=deadline)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        # Drain cancelled tasks before the route closes its HTTP clients.
        await asyncio.gather(*tasks, return_exceptions=True)

    series = []
    for task, provider in zip(tasks, providers):
        meta = Source(source=provider.source, source_url=provider.source_url,
                      attribution=getattr(provider, "attribution", provider.source))
        try:
            if task in pending:
                raise ProviderError(504, "Forecast deadline exceeded.")
            meta.timezone, rows, meta.retrieved_at_utc = task.result()
        except ProviderError as exc:
            meta.status, meta.error_status = "unavailable", exc.status
            rows = []
        series.append(Series(metadata=meta, rows=rows))
    return combine(reference, *series)
