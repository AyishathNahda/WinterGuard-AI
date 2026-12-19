"""Transport-independent, exact-instant forecast alignment."""

from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from .air_quality import AirHour
from .weather import Hour

STEP = timedelta(hours=1)
UNITS = {
    "temperature_c": "°C", "apparent_temperature_c": "°C", "relative_humidity_pct": "%",
    "wind_speed_kmh": "km/h", "precipitation_probability_pct": "%",
    "visibility_m": "m", "weather_code": "WMO code", "us_aqi": "US AQI",
    "pm2_5_ug_m3": "μg/m³", "pm10_ug_m3": "μg/m³",
}
Coverage = Literal["complete", "partial", "insufficient"]


class Source(BaseModel):
    source: str
    source_url: str
    attribution: str
    status: Literal["available", "unavailable"] = "available"
    retrieved_at_utc: AwareDatetime | None = None
    timezone: str | None = None
    error_status: int | None = None
    matched_hours: int = 0


class EnvironmentalHour(Hour, AirHour):
    completeness: Coverage
    available_count: int
    missing: list[str]


class EnvironmentalForecast(BaseModel):
    kind: Literal["hourly_forecast"] = "hourly_forecast"
    reference_utc: AwareDatetime
    timezone: str | None
    weather: Source
    air_quality: Source
    units: dict[str, str]
    completeness: Coverage
    complete_hours: int
    available_count: int
    expected_count: int
    limitations: list[str]
    hourly: list[EnvironmentalHour]


class Series(BaseModel):
    metadata: Source
    rows: list[Hour | AirHour] = Field(default_factory=list)


def index(series: Series, reference: datetime) -> dict[datetime, Hour | AirHour]:
    if series.metadata.status == "unavailable":
        return {}
    result = {row.time_utc.astimezone(UTC): row for row in series.rows}
    anchor = min(result, default=reference)
    if (
        len(result) != len(series.rows)
        or any((t - anchor) % STEP for t in result)
        or not any(reference <= t < reference + 24 * STEP for t in result)
    ):
        series.metadata.status = "unavailable"
        series.metadata.error_status = 502
        return {}
    return result


def combine(reference: datetime, weather: Series, air: Series) -> EnvironmentalForecast:
    # Keep input metadata reusable when testing different reference times.
    weather = weather.model_copy(update={"metadata": weather.metadata.model_copy()})
    air = air.model_copy(update={"metadata": air.metadata.model_copy()})
    w, a = index(weather, reference), index(air, reference)
    notes = ["Outdoor model forecasts only. Missing measurements are unknown."]
    for label, series in (("Weather", weather), ("Air quality", air)):
        if series.metadata.status == "unavailable":
            notes.append(f"{label} unavailable (HTTP {series.metadata.error_status}).")
    zones = {s.metadata.timezone for s in (weather, air) if s.metadata.status == "available"}
    conflict = len(zones) > 1
    if conflict:
        notes.append("Timezones disagree. Weather timezone shown provisionally. Use UTC for comparison.")
    zone = weather.metadata.timezone if w else air.metadata.timezone if a else None
    hours = []
    if w or a:
        # Project the provider's cadence onto the reference without changing any observation.
        first = min(w or a)
        start = reference + (first - reference) % STEP
        for i in range(24):
            instant = start + i * STEP
            values = dict.fromkeys(UNITS)
            for source, mapping in ((weather, w), (air, a)):
                if instant in mapping:
                    source.metadata.matched_hours += 1
                    values.update(mapping[instant].model_dump(exclude={"time_utc"}))
            missing = [key for key, value in values.items() if value is None]
            count = len(UNITS) - len(missing)
            hours.append(EnvironmentalHour(
                time_utc=instant, **values, available_count=count, missing=missing,
                completeness="complete" if not missing else "partial" if count else "insufficient",
            ))
    total = sum(row.available_count for row in hours)
    complete = sum(row.completeness == "complete" for row in hours)
    if hours and (weather.metadata.matched_hours < 24 or air.metadata.matched_hours < 24):
        notes.append("Some timestamps lack an exact source match. No interpolation was used.")
    if total < 24 * len(UNITS):
        notes.append("Incomplete coverage. Do not infer low concern from missing data.")
    return EnvironmentalForecast(
        reference_utc=reference, timezone=zone, weather=weather.metadata, air_quality=air.metadata,
        units=UNITS, hourly=hours, complete_hours=complete, available_count=total,
        expected_count=24 * len(UNITS), limitations=notes,
        completeness="insufficient" if not total else "complete" if complete == 24 and not conflict else "partial",
    )
