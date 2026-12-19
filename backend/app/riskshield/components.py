from decimal import Decimal

from ..environment import EnvironmentalHour
from . import rules as r
from .rules import Preference


def clip(value: Decimal) -> Decimal:
    return min(Decimal(100), max(Decimal(0), value))


def aqi_category(aqi: float | None) -> str | None:
    if aqi is None:
        return None
    return next((name for limit, name in r.AQI_BANDS if aqi <= limit), "Hazardous")


def components(start: EnvironmentalHour, end: EnvironmentalHour) -> dict[Preference, Decimal]:
    """Called after the essential inputs and both codes have been checked."""
    def number(value: float | None) -> Decimal:
        if value is None:
            raise ValueError("Missing essential measurement")
        return Decimal(str(value))

    # Instantaneous fog/cloud belongs to the start. Precipitation belongs to the end.
    indicators = [number(end.precipitation_probability_pct)]
    if start.weather_code in r.INSTANT_CODES:
        indicators.append(Decimal(r.INSTANT_CODES[start.weather_code]))
    if end.weather_code in r.PRECIP_CODES:
        indicators.append(Decimal(r.PRECIP_CODES[end.weather_code]))
    if start.visibility_m is not None:
        indicators.append(100 * (1 - number(start.visibility_m) / r.VISIBILITY_RANGE_M))

    return {
        Preference.AIR: clip(number(start.us_aqi) / r.AQI_DIVISOR),
        Preference.COLD: clip((r.COLD_START_C - number(start.apparent_temperature_c)) * r.COLD_SLOPE),
        Preference.WIND: clip((number(start.wind_speed_kmh) - r.WIND_START_KMH) * r.WIND_SLOPE),
        Preference.WEATHER: clip(max(indicators)),
    }
