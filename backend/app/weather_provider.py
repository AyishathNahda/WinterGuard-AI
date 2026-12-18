from datetime import UTC, datetime

import httpx

from .locations import Coordinates
from .provider import request_json
from .weather import Hour

# Provider field -> (internal field, required provider unit)
FIELDS = {
    "temperature_2m": ("temperature_c", "°C"),
    "apparent_temperature": ("apparent_temperature_c", "°C"),
    "relative_humidity_2m": ("relative_humidity_pct", "%"),
    "wind_speed_10m": ("wind_speed_kmh", "km/h"),
    "precipitation_probability": ("precipitation_probability_pct", "%"),
    "visibility": ("visibility_m", "m"),
    "weather_code": ("weather_code", "wmo code"),
}


def normalize(data: object) -> tuple[str, list[Hour]]:
    if not isinstance(data, dict) or not isinstance(data.get("timezone"), str):
        raise ValueError
    units, hourly = data.get("hourly_units"), data.get("hourly")
    if not isinstance(units, dict) or not isinstance(hourly, dict):
        raise ValueError
    times = hourly.get("time")
    if units.get("time") != "unixtime" or not isinstance(times, list):
        raise ValueError
    if not all(type(t) is int and t % 60 == 0 for t in times):
        raise ValueError
    columns = {}
    for key, (field, unit) in FIELDS.items():
        if key not in hourly and key in {"visibility", "weather_code"}:
            columns[field] = [None] * len(times)
            continue
        values = hourly.get(key)
        if units.get(key) != unit or not isinstance(values, list) or len(values) != len(times):
            raise ValueError
        columns[field] = values
    return data["timezone"], [
        Hour(time_utc=datetime.fromtimestamp(t, UTC),
             **{field: values[i] for field, values in columns.items()})
        for i, t in enumerate(times)
    ]


class OpenMeteoWeather:
    source = "Open-Meteo"
    source_url = "https://open-meteo.com/en/docs"

    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def fetch(self, point: Coordinates) -> tuple[str, list[Hour]]:
        params = {
            **point.model_dump(), "hourly": ",".join(FIELDS), "forecast_hours": 27,
            "timezone": "auto", "timeformat": "unixtime",
            "temperature_unit": "celsius", "wind_speed_unit": "kmh",
        }
        return normalize(await request_json(self.client, "https://api.open-meteo.com/v1/forecast", params))
