"""Current model estimates. No hourly selection or interpolation."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from pydantic import AwareDatetime, BaseModel, ConfigDict, TypeAdapter, ValidationError

from .air_quality import AirHour
from .air_quality_provider import FIELDS as AIR_FIELDS, URL as AIR_URL, OpenMeteoAir
from .locations import Coordinates
from .provider import ProviderError, request_json
from .riskshield.components import aqi_category
from .weather import Hour
from .weather_provider import FIELDS, OpenMeteoWeather

WEATHER_FIELDS = {k: v for k, v in FIELDS.items() if k not in {"weather_code", "precipitation_probability"}}
AQI_FIELDS = {"us_aqi": ("us_aqi", AIR_FIELDS["us_aqi"])}
# Validate fields independently so a bad reading cannot erase valid neighbours.
VALIDATORS = {
    name: TypeAdapter(model.model_fields[name].rebuild_annotation(),
                      config=ConfigDict(strict=True, allow_inf_nan=False))
    for model, fields in ((Hour, WEATHER_FIELDS), (AirHour, AQI_FIELDS))
    for name, _ in fields.values()
}


class EstimateSource(BaseModel):
    attribution: str
    time_utc: AwareDatetime | None = None
    retrieved_at_utc: AwareDatetime | None = None
    timezone: str | None = None
    error_status: int | None = None


class CurrentConditions(BaseModel):
    kind: Literal["current_estimate"] = "current_estimate"
    status: Literal["complete", "partial", "unavailable"]
    weather: EstimateSource
    air_quality: EstimateSource
    temperature_c: float | None
    apparent_temperature_c: float | None
    relative_humidity_pct: float | None
    wind_speed_kmh: float | None
    visibility_m: float | None
    us_aqi: float | None
    us_aqi_category: str | None


def parse_current(data: object, fields: dict[str, tuple[str, str]], now: datetime):
    if not isinstance(data, dict) or not isinstance(data.get("timezone"), str):
        raise ValueError
    ZoneInfo(data["timezone"])
    units, row = data.get("current_units"), data.get("current")
    if not isinstance(units, dict) or not isinstance(row, dict):
        raise ValueError
    timestamp = row.get("time")
    if units.get("time") != "unixtime" or type(timestamp) is not int:
        raise ValueError
    instant = datetime.fromtimestamp(timestamp, UTC)
    if not timedelta(0) <= now - instant <= timedelta(minutes=65):
        raise ValueError
    values = {}
    for key, (name, unit) in fields.items():
        value = row.get(key) if units.get(key) == unit else None
        try:
            values[name] = VALIDATORS[name].validate_python(value)
        except ValidationError:
            values[name] = None
    return instant, data["timezone"], values


async def fetch_current(client: httpx.AsyncClient, point: Coordinates, *, air: bool):
    fields = AQI_FIELDS if air else WEATHER_FIELDS
    source = EstimateSource(attribution=OpenMeteoAir.attribution if air else OpenMeteoWeather.source)
    url = AIR_URL if air else "https://api.open-meteo.com/v1/forecast"
    params = {"latitude": round(point.latitude, 2), "longitude": round(point.longitude, 2),
              "current": ",".join(fields), "timezone": "auto", "timeformat": "unixtime"}
    if not air:
        params.update(temperature_unit="celsius", wind_speed_unit="kmh")
    try:
        async with asyncio.timeout(8):
            payload = await request_json(client, url, params)
        source.retrieved_at_utc = datetime.now(UTC)
        source.time_utc, source.timezone, values = parse_current(payload, fields, source.retrieved_at_utc)
        return source, values
    except ProviderError as error:
        source.error_status = error.status
    except TimeoutError:
        source.error_status = 504
    except (ValueError, ZoneInfoNotFoundError, OSError, OverflowError):
        source.error_status = 502
    return source, {name: None for name, _ in fields.values()}


async def current_conditions(client: httpx.AsyncClient, point: Coordinates) -> CurrentConditions:
    (weather, w), (air, a) = await asyncio.gather(
        fetch_current(client, point, air=False), fetch_current(client, point, air=True))
    values = w | a
    count = sum(v is not None for v in values.values())
    return CurrentConditions(status="complete" if count == len(values) else "partial" if count else "unavailable",
                             weather=weather, air_quality=air, **values,
                             us_aqi_category=aqi_category(a["us_aqi"]))
