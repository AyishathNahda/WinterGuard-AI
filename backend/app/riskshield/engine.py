from collections.abc import Iterable
from datetime import UTC
from decimal import Decimal, localcontext

from ..environment import STEP, EnvironmentalForecast, EnvironmentalHour
from .components import aqi_category, components
from .models import Contribution, IntervalScore, ScoreReport
from .rules import GAIN, WEIGHTS, Preference
from .safeguards import evaluate


def score_interval(
    start: EnvironmentalHour,
    end: EnvironmentalHour,
    preferences: Iterable[Preference | str] = (),
    *,
    source_issues: tuple[str, ...] = (),
) -> IntervalScore:
    """Score one UTC interval. Use score_forecast for provider and timezone checks."""
    selected = frozenset(Preference(item) for item in preferences)
    # Revalidate mutable Pydantic records even if edited after forecast construction.
    start = EnvironmentalHour.model_validate(start.model_dump())
    end = EnvironmentalHour.model_validate(end.model_dump())
    t0, t1 = start.time_utc.astimezone(UTC), end.time_utc.astimezone(UTC)
    blocked, essential, context = evaluate(start, end, selected)
    if t1 - t0 != STEP:
        essential.append("noncontiguous_boundaries")
    essential.extend(source_issues)
    category = aqi_category(start.us_aqi)
    if essential:
        return IntervalScore(t0, t1, "insufficient_data", category, tuple(blocked),
                             tuple(essential + context))

    with localcontext() as ctx:
        ctx.prec = 60
        values = components(start, end)
        parts = {key: weight * values[key] for key, weight in WEIGHTS.items()}
        baseline = sum(parts.values(), Decimal(0))
        chosen = sum((parts[key] for key in WEIGHTS if key in selected), Decimal(0))
        factor = GAIN * (1 - baseline / 100)
        contributions = tuple(
            Contribution(key, key in selected, values[key], part,
                         part * factor if key in selected else Decimal(0))
            for key, part in parts.items()
        )
        # H = B + factor * D, distributed by component for an auditable total.
        personalised = sum((part.total for part in contributions), Decimal(0))
    return IntervalScore(
        t0, t1, "partial" if context else "complete", category, tuple(blocked),
        tuple(context), contributions, baseline, chosen, personalised,
    )


def score_forecast(
    forecast: EnvironmentalForecast, preferences: Iterable[Preference | str] = (),
) -> ScoreReport:
    selected = frozenset(Preference(item) for item in preferences)
    issues = []
    for key in ("weather", "air_quality"):
        source = getattr(forecast, key)
        if source.status != "available":
            issues.append(f"unavailable:{key}")
        elif not forecast.timezone or source.timezone != forecast.timezone:
            issues.append(f"unconfirmed_timezone:{key}")

    rows = sorted(forecast.hourly, key=lambda row: row.time_utc.astimezone(UTC))
    if len(rows) != 24:
        return ScoreReport((), tuple(issues + ["insufficient_data:expected_24_boundaries"]))
    times = [row.time_utc.astimezone(UTC) for row in rows]
    if len(set(times)) != len(times):
        issues.append("duplicate_timestamps")
    intervals = tuple(
        score_interval(start, end, selected, source_issues=tuple(issues))
        for start, end in zip(rows, rows[1:])
    )
    return ScoreReport(intervals, tuple(forecast.limitations + issues))
