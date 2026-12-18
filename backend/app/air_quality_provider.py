from datetime import UTC, datetime

import httpx

from .air_quality import AirHour
from .locations import Coordinates
from .provider import request_json

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
FIELDS = {"us_aqi": "USAQI", "pm2_5": "μg/m³", "pm10": "μg/m³"}


def normalize(data: object) -> tuple[str, list[AirHour]]:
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
    for key, unit in FIELDS.items():
        if key == "pm10" and key not in hourly:
            columns[key] = [None] * len(times)
            continue
        values = hourly.get(key)
        if units.get(key) != unit or not isinstance(values, list) or len(values) != len(times):
            raise ValueError
        columns[key] = values
    return data["timezone"], [
        AirHour(
            time_utc=datetime.fromtimestamp(t, UTC),
            us_aqi=columns["us_aqi"][i],
            pm2_5_ug_m3=columns["pm2_5"][i],
            pm10_ug_m3=columns["pm10"][i],
        )
        for i, t in enumerate(times)
    ]


class OpenMeteoAir:
    source = "Open-Meteo"
    source_url = "https://open-meteo.com/en/docs/air-quality-api"
    attribution = "Copernicus Atmosphere Monitoring Service (CAMS ENSEMBLE and CAMS Global) via Open-Meteo"

    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def fetch(self, point: Coordinates) -> tuple[str, list[AirHour]]:
        params = {
            **point.model_dump(), "hourly": ",".join(FIELDS), "forecast_hours": 27,
            "timezone": "auto", "timeformat": "unixtime",
        }
        return normalize(await request_json(self.client, URL, params))
