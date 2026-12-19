from ..environment import EnvironmentalHour
from . import rules as r
from .rules import Preference


def evaluate(start: EnvironmentalHour, end: EnvironmentalHour, selected: frozenset[Preference]
             ) -> tuple[list[str], list[str], list[str]]:
    """Collect every known exclusion before deciding whether scoring is possible."""
    blocked, essential, context = [], [], []
    for key in ("us_aqi", "apparent_temperature_c", "wind_speed_kmh"):
        if getattr(start, key) is None:
            essential.append(f"missing:start.{key}")
    if end.precipitation_probability_pct is None:
        essential.append("missing:end.precipitation_probability_pct")
    for key in ("temperature_c", "relative_humidity_pct", "pm2_5_ug_m3", "pm10_ug_m3"):
        if getattr(start, key) is None:
            context.append(f"missing:start.{key}")

    if start.us_aqi is not None:
        if start.us_aqi >= r.AQI_BLOCK:
            blocked.append("aqi_all_profiles")
        if Preference.AIR in selected and start.us_aqi > r.AQI_SENSITIVE_MAX:
            blocked.append("aqi_preference")
    if start.apparent_temperature_c is not None and start.apparent_temperature_c <= r.COLD_BLOCK_C:
        blocked.append("extreme_cold")
    if start.wind_speed_kmh is not None and start.wind_speed_kmh >= r.WIND_BLOCK_KMH:
        blocked.append("strong_wind")
    if start.visibility_m is None:
        context.append("missing:start.visibility_m")
        blocked.append("visibility_unverified")
    elif start.visibility_m < r.VISIBILITY_MIN_M:
        blocked.append("low_visibility")
    for boundary, code in (("start", start.weather_code), ("end", end.weather_code)):
        if code is None:
            essential.append(f"missing:{boundary}.weather_code")
        elif code not in r.INSTANT_CODES and code not in r.PRECIP_CODES:
            essential.append(f"unsupported:{boundary}.weather_code={code}")
        elif code in r.SEVERE_CODES:
            blocked.append(f"severe_weather:{boundary}={code}")
    return blocked, essential, context
