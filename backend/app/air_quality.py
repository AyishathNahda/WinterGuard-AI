from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from .locations import Coordinates
from .provider import ProviderError


class AirHour(BaseModel):
    model_config = ConfigDict(strict=True, allow_inf_nan=False)
    time_utc: AwareDatetime
    us_aqi: float | None = Field(ge=0)
    pm2_5_ug_m3: float | None = Field(ge=0)
    pm10_ug_m3: float | None = Field(ge=0)


class AirForecast(BaseModel):
    source: str
    source_url: str
    attribution: str
    retrieved_at_utc: AwareDatetime
    timezone: str
    kind: Literal["hourly_forecast"] = "hourly_forecast"
    aqi_standard: Literal["US AQI"] = "US AQI"
    particulate_unit: Literal["μg/m³"] = "μg/m³"
    hourly: list[AirHour] = Field(min_length=24, max_length=24)


class AirProvider(Protocol):
    source: str
    source_url: str
    attribution: str

    async def fetch(self, point: Coordinates) -> tuple[str, list[AirHour]]: ...


async def retrieve(point: Coordinates, provider: AirProvider) -> tuple[str, list[AirHour], datetime]:
    """Validate the source before applying a standalone or shared time window."""
    try:
        zone, rows = await provider.fetch(point)
        retrieved = datetime.now(UTC)
        ZoneInfo(zone)
        return zone, rows, retrieved
    except (ValueError, ZoneInfoNotFoundError, OverflowError, OSError):
        raise ProviderError(502, "Invalid forecast source data.") from None


async def forecast(point: Coordinates, provider: AirProvider) -> AirForecast:
    try:
        zone, rows, retrieved = await retrieve(point, provider)
        hour = timedelta(hours=1)
        if any(b.time_utc - a.time_utc != hour for a, b in zip(rows, rows[1:])):
            raise ValueError
        future = [row for row in rows if row.time_utc >= retrieved][:24]
        if not future or future[0].time_utc - retrieved >= hour:
            raise ValueError
        return AirForecast(
            source=provider.source, source_url=provider.source_url,
            attribution=provider.attribution, retrieved_at_utc=retrieved,
            timezone=zone, hourly=future,
        )
    except (ValueError, ZoneInfoNotFoundError, OverflowError, OSError):
        raise ProviderError(502, "Invalid or incomplete air quality forecast.") from None
