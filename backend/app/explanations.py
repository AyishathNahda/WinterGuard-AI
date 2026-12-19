"""Build deterministic evidence from ranked intervals without recalculating scores."""

from datetime import datetime
from decimal import localcontext
from zoneinfo import ZoneInfo

from .environment import EnvironmentalForecast, EnvironmentalHour
from .planning_models import Component, Evidence, PlanRequest, PlanResponse, Recommendation
from .riskshield.models import IntervalScore
from .riskshield.ranking import Plan, Reason, Window
from .riskshield.rules import AQI_BLOCK, AQI_SENSITIVE_MAX, VERSION, Preference

LABELS = {
    Preference.AIR: "Air quality", Preference.COLD: "Cold",
    Preference.WIND: "Wind", Preference.WEATHER: "Weather inconvenience",
}
REASONS = {
    Reason.EVIDENCE: "Forecast evidence was insufficient for the requested activity.",
    Reason.SAFEGUARD: "Environmental safeguards excluded the requested windows.",
    Reason.CONCERN: "The window score or peak hourly concern reached the planning limit.",
    Reason.PERIOD: "No remaining start fit the requested local period and duration.",
}


FLAGS = {
    "aqi_all_profiles": f"US AQI reached {AQI_BLOCK} or higher",
    "aqi_preference": f"US AQI exceeded {AQI_SENSITIVE_MAX} with air quality selected",
    "extreme_cold": "apparent temperature reached the cold limit",
    "strong_wind": "wind reached the wind limit",
    "low_visibility": "visibility was below the minimum",
    "visibility_unverified": "visibility could not be verified",
}


def evidence(row: IntervalScore, by_time: dict[datetime, EnvironmentalHour]) -> Evidence:
    start, end = by_time[row.start_utc], by_time[row.end_utc]
    return Evidence(
        start_utc=row.start_utc, end_utc=row.end_utc,
        temperature_c=start.temperature_c, apparent_temperature_c=start.apparent_temperature_c,
        relative_humidity_pct=start.relative_humidity_pct, wind_speed_kmh=start.wind_speed_kmh,
        visibility_m=start.visibility_m, start_weather_code=start.weather_code,
        end_weather_code=end.weather_code, precipitation_probability_pct=end.precipitation_probability_pct,
        us_aqi=start.us_aqi, us_aqi_category=row.aqi_category,
        pm2_5_ug_m3=start.pm2_5_ug_m3, pm10_ug_m3=start.pm10_ug_m3,
        completeness=row.status, missing=list(row.limitations), safeguards=list(row.safeguards),
        baseline=row.baseline, personalised=row.personalised,
        components=[Component(component=c.component, selected=c.selected, score=c.score,
                              baseline=c.baseline, adjustment=c.adjustment, total=c.total)
                    for c in row.contributions],
    )


def compare(primary: Window, other: Window) -> str:
    criteria = ("lower window concern", "lower peak concern", "more complete evidence",
                "lower mean baseline concern", "earlier UTC start")
    for label, a, b in zip(criteria, primary.sort_key(), other.sort_key()):
        if a != b:
            if label == "more complete evidence":
                return f"The primary has fewer missing observations ({a} versus {b})."
            if isinstance(a, datetime):
                return f"The primary starts earlier ({a.isoformat()} versus {b.isoformat()})."
            return f"The primary ranks first by {label} ({a:.3f} versus {b:.3f}, rounded)."
    return "Both windows have equal ranking values."


def describe(window: Window, primary: Window, zone: ZoneInfo,
             by_time: dict[datetime, EnvironmentalHour]) -> Recommendation:
    factors = []
    effects = []
    for row in window.intervals:
        strongest = max(row.contributions, key=lambda c: c.total)
        if strongest.total:
            factors.append(f"{row.start_utc.astimezone(zone).isoformat()} — "
                           f"{LABELS[strongest.component]} contributed {strongest.total:.2f} "
                           "points, the highest contribution for this hour.")
        else:
            factors.append("All modeled component contributions were zero for this hour.")
        for c in row.contributions:
            if c.selected:
                effects.append(f"{row.start_utc.astimezone(zone).strftime('%H:%M %z')} "
                               f"{LABELS[c.component]} +{c.adjustment:.2f}")
    comparison = ("First eligible window in score and tie-break order."
                  if window is primary else compare(primary, window))
    if window.overlaps_previous:
        comparison += " This overlaps an earlier selection."
    return Recommendation(
        start_utc=window.start_utc, end_utc=window.end_utc,
        start_local=window.start_utc.astimezone(zone), end_local=window.end_utc.astimezone(zone),
        score=window.score, mean=window.mean, peak=window.peak, baseline_mean=window.baseline_mean,
        overlaps_previous=window.overlaps_previous, factors=factors, comparison=comparison,
        preference_effect=("Hourly preference adjustments in points — " + ", ".join(effects)
                           if effects else "No preference adjustments applied."),
        evidence=[evidence(row, by_time) for row in window.intervals],
    )


def explain(request: PlanRequest, data: EnvironmentalForecast, plan: Plan) -> PlanResponse:
    by_time = {row.time_utc: row for row in data.hourly}
    notes = list(plan.limitations) + [
        "Experimental outdoor planning score. US AQI categories are separate. Check local advisories.",
        "Hourly forecasts use start measurements and precipitation probability at the ending boundary.",
    ]
    if request.duration_minutes == 30:
        notes.append("The 30-minute activity uses the full hourly forecast interval.")
    primary, alternatives = None, []
    status = plan.status
    zone_name = data.timezone
    reason = plan.reason
    if all(s.status == "available" for s in (data.weather, data.air_quality)) and (
        data.weather.timezone != data.air_quality.timezone
    ):
        zone_name = None
    if any(s.status == "unavailable" for s in (data.weather, data.air_quality)):
        status = "provider_unavailable"
        reason = Reason.EVIDENCE
        summary = "Both weather and air quality are required. Check provider status and retry later."
    elif zone_name is None:
        notes = [n for n in notes if not n.startswith("Timezones disagree.")]
        reason = Reason.EVIDENCE
        summary = "The forecast sources did not confirm a common local timezone."
    elif plan.primary:
        zone = ZoneInfo(zone_name)
        with localcontext() as ctx:
            ctx.prec = 70
            primary = describe(plan.primary, plan.primary, zone, by_time)
            alternatives = [describe(w, plan.primary, zone, by_time) for w in plan.alternatives]
        summary = (f"The selected {request.duration_minutes}-minute window for "
                   f"{request.activity.value.replace('_', ' ')} passed all safeguards and ranked first "
                   "by concern, peak, evidence, baseline and start time.")
    else:
        summary = REASONS[reason]
        for flag in plan.safeguard_flags:
            text = FLAGS.get(flag, flag.replace("_", " "))
            if flag.startswith("severe_weather:"):
                text = f"Severe weather was forecast at an interval boundary (code {flag.split('=')[-1]})"
            summary += f" {text[0].upper()}{text[1:]}."
    return PlanResponse(
        status=status, location_label=request.location_label, timezone=zone_name,
        forecast_reference_utc=data.reference_utc, reference_utc=plan.reference_utc,
        weather=data.weather, air_quality=data.air_quality, units=data.units, rules_version=VERSION,
        activity=plan.activity, duration_minutes=plan.duration_minutes, period=plan.period,
        preferences=request.preferences, primary=primary, alternatives=alternatives,
        completeness=data.completeness, available_count=data.available_count,
        expected_count=data.expected_count,
        missing_counts={key: 24 - sum(getattr(r, key) is not None for r in data.hourly) for key in data.units},
        safeguard_flags=list(plan.safeguard_flags), exclusions=plan.exclusions, reason=reason,
        explanation=summary, limitations=notes,
    )
