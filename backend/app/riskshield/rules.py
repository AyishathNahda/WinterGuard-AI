"""Versioned product policy. Change VERSION whenever a scoring rule changes."""

from decimal import Decimal
from enum import StrEnum
from types import MappingProxyType

VERSION = "riskshield-v1-experimental"


class Preference(StrEnum):
    AIR = "air_quality"
    COLD = "cold"
    WIND = "wind"
    WEATHER = "precipitation"


WEIGHTS = MappingProxyType({
    Preference.AIR: Decimal("0.30"), Preference.COLD: Decimal("0.30"),
    Preference.WIND: Decimal("0.20"), Preference.WEATHER: Decimal("0.20"),
})
GAIN = Decimal("0.5")
AQI_DIVISOR = 2
COLD_START_C = 10
COLD_SLOPE = Decimal("2.5")
WIND_START_KMH = 20
WIND_SLOPE = Decimal("2.5")
VISIBILITY_RANGE_M = 5000

# AirNow category upper boundaries, separate from product eligibility.
AQI_BANDS = (
    (50, "Good"), (100, "Moderate"), (150, "Unhealthy for Sensitive Groups"),
    (200, "Unhealthy"), (300, "Very Unhealthy"),
)
AQI_SENSITIVE_MAX = 100
AQI_BLOCK = 151
COLD_BLOCK_C = -20
WIND_BLOCK_KMH = 50
VISIBILITY_MIN_M = 500

INSTANT_CODES = MappingProxyType({0: 0, 1: 0, 2: 0, 3: 0, 45: 40, 48: 75})
PRECIP_CODES = MappingProxyType({
    51: 30, 53: 30, 55: 30, 61: 40, 80: 40, 63: 60, 81: 60,
    65: 85, 82: 85, 71: 45, 77: 45, 85: 45, 73: 65, 75: 90, 86: 90,
    56: 100, 57: 100, 66: 100, 67: 100, 95: 100, 96: 100, 97: 100, 99: 100,
})
SEVERE_CODES = frozenset({48, 56, 57, 65, 66, 67, 75, 82, 86, 95, 96, 97, 99})
