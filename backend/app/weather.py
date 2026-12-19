from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from .locations import Coordinates
from .provider import ProviderError


class Hour(BaseModel):
    model_config = ConfigDict(strict=True, allow_inf_nan=False)
    time_utc: AwareDatetime
    temperature_c: float | None
    apparent_temperature_c: float | None
    relative_humidity_pct: float | None = Field(ge=0, le=100)
    wind_speed_kmh: float | None = Field(ge=0)
    precipitation_probability_pct: float | None = Field(ge=0, le=100)
    visibility_m: float | None = Field(ge=0)
    weather_code: int | None = Field(ge=0, le=99)


class Forecast(BaseModel):
    source: str
    source_url: str
    retrieved_at_utc: AwareDatetime
    timezone: str
    kind: Literal["hourly_forecast"] = "hourly_forecast"
    hourly: list[Hour] = Field(min_length=24, max_length=24)


class WeatherProvider(Protocol):
    async def fetch(self, point: Coordinates) -> tuple[str, list[Hour]]: ...
    source: str
    source_url: str


async def retrieve(point: Coordinates, provider: WeatherProvider) -> tuple[str, list[Hour], datetime]:
    """Validate the source before applying a standalone or shared time window."""
    try:
        zone, rows = await provider.fetch(point)
        retrieved = datetime.now(UTC)
        ZoneInfo(zone)
        return zone, rows, retrieved
    except (ValueError, ZoneInfoNotFoundError, OverflowError, OSError):
        raise ProviderError(502, "Invalid forecast source data.") from None


async def forecast(point: Coordinates, provider: WeatherProvider) -> Forecast:
    try:
        zone, rows, retrieved = await retrieve(point, provider)
        step = timedelta(hours=1)
        if any(b.time_utc - a.time_utc != step for a, b in zip(rows, rows[1:])):
            raise ValueError
        upcoming = [row for row in rows if row.time_utc >= retrieved][:24]
        if not upcoming or upcoming[0].time_utc - retrieved >= step:
            raise ValueError
        return Forecast(source=provider.source, source_url=provider.source_url,
                        retrieved_at_utc=retrieved, timezone=zone, hourly=upcoming)
    except (ValueError, ZoneInfoNotFoundError, OverflowError, OSError):
        raise ProviderError(502, "Invalid or incomplete weather forecast.") from None
