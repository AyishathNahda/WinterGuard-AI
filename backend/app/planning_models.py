from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator

from .environment import Coverage, Source
from .locations import Coordinates
from .riskshield.ranking import Activity, Period, Reason
from .riskshield.rules import Preference


class PlanRequest(Coordinates):
    model_config = ConfigDict(extra="forbid")
    location_label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None
    activity: Activity
    duration_minutes: Literal[30, 60, 120]
    period: Period
    preferences: list[Preference] = Field(default_factory=list)

    @field_validator("duration_minutes", mode="before")
    @classmethod
    def integer_duration(cls, value):
        if type(value) is not int:
            raise ValueError("Expected integer minutes")
        return value

    @field_validator("preferences")
    @classmethod
    def unique_preferences(cls, values: list[Preference]) -> list[Preference]:
        return sorted(set(values))


class Component(BaseModel):
    component: Preference
    selected: bool
    score: float
    baseline: float
    adjustment: float
    total: float


class Evidence(BaseModel):
    start_utc: AwareDatetime
    end_utc: AwareDatetime
    temperature_c: float | None
    apparent_temperature_c: float
    relative_humidity_pct: float | None
    wind_speed_kmh: float
    visibility_m: float
    start_weather_code: int
    end_weather_code: int
    precipitation_probability_pct: float
    us_aqi: float
    us_aqi_category: str
    pm2_5_ug_m3: float | None
    pm10_ug_m3: float | None
    completeness: Literal["complete", "partial"]
    missing: list[str]
    safeguards: list[str]
    baseline: float
    personalised: float
    components: list[Component]


class Recommendation(BaseModel):
    start_utc: AwareDatetime
    end_utc: AwareDatetime
    start_local: AwareDatetime
    end_local: AwareDatetime
    score: float
    mean: float
    peak: float
    baseline_mean: float
    overlaps_previous: bool
    evidence: list[Evidence]
    factors: list[str]
    preference_effect: str
    comparison: str


class PlanResponse(BaseModel):
    status: Literal["recommended", "no_clearly_favourable_window", "provider_unavailable"]
    location_label: str | None
    timezone: str | None
    forecast_reference_utc: AwareDatetime
    reference_utc: AwareDatetime
    weather: Source
    air_quality: Source
    units: dict[str, str]
    rules_version: str
    activity: Activity
    duration_minutes: Literal[30, 60, 120]
    period: Period
    preferences: list[Preference]
    primary: Recommendation | None
    alternatives: list[Recommendation] = Field(max_length=2)
    completeness: Coverage
    available_count: int
    expected_count: int
    missing_counts: dict[str, int]
    safeguard_flags: list[str]
    exclusions: dict[Reason, int]
    reason: Reason | None
    explanation: str
    limitations: list[str]
