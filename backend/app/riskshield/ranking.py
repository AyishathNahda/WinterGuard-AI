"""Activity comparisons over already scored UTC intervals. No I/O or implicit clock."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from enum import StrEnum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..environment import STEP, EnvironmentalForecast
from .engine import score_forecast
from .models import IntervalScore, ScoreReport
from .rules import Preference


class Activity(StrEnum):
    WALKING = "walking"
    EXERCISE = "outdoor_exercise"
    ERRANDS = "errands"
    COMMUTING = "commuting"
    OTHER = "other"


class Period(StrEnum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    ANYTIME = "anytime"


class Reason(StrEnum):
    EVIDENCE = "insufficient_forecast_evidence"
    SAFEGUARD = "independent_safeguard"
    CONCERN = "elevated_environmental_concern"
    PERIOD = "no_valid_window_in_period"


PERIODS = {Period.MORNING: (6, 12), Period.AFTERNOON: (12, 17), Period.EVENING: (17, 22)}
MEAN_WEIGHT = Decimal("0.70")
PEAK_WEIGHT = Decimal("0.30")
SCORE_LIMIT = 50
PEAK_LIMIT = 65


@dataclass(frozen=True)
class Window:
    start_utc: datetime
    end_utc: datetime
    score: Decimal
    mean: Decimal
    peak: Decimal
    missing_count: int
    baseline_mean: Decimal
    intervals: tuple[IntervalScore, ...]
    overlaps_previous: bool = False

    def sort_key(self):
        return self.score, self.peak, self.missing_count, self.baseline_mean, self.start_utc


@dataclass(frozen=True)
class Plan:
    activity: Activity
    duration_minutes: int
    period: Period
    timezone: str | None
    reference_utc: datetime
    primary: Window | None
    alternatives: tuple[Window, ...]
    reason: Reason | None
    exclusions: dict[Reason, int]
    limitations: tuple[str, ...]
    safeguard_flags: tuple[str, ...]

    @property
    def status(self) -> str:
        return "recommended" if self.primary else "no_clearly_favourable_window"


def _fits(start: datetime, minutes: int, zone: ZoneInfo, period: Period) -> bool:
    if period == Period.ANYTIME:
        return True
    lower, upper = PERIODS[period]
    # Provider boundaries have minute resolution. Walk elapsed minutes in UTC
    # so repeated or skipped wall-clock times never change the requested duration.
    date = start.astimezone(zone).date()
    for offset in range(minutes):
        local = (start + timedelta(minutes=offset)).astimezone(zone)
        if local.date() != date or not lower <= local.hour < upper:
            return False
    return True


def _evaluate(rows: tuple[IntervalScore, ...], end: datetime) -> Window | Reason:
    if any(row.status == "insufficient_data" or row.personalised is None
           or row.baseline is None for row in rows):
        return Reason.EVIDENCE
    if not all(row.passes_safeguards for row in rows):
        return Reason.SAFEGUARD

    # Keep all digits from the 3B engine (60 digits), including threshold comparisons.
    with localcontext() as ctx:
        ctx.prec = 70
        scores = [row.personalised for row in rows if row.personalised is not None]
        peak = max(scores)
        mean = sum(scores, Decimal(0)) / len(rows)
        baseline = sum((r.baseline for r in rows if r.baseline is not None), Decimal(0)) / len(rows)
        score = MEAN_WEIGHT * mean + PEAK_WEIGHT * peak
    if score >= SCORE_LIMIT or peak >= PEAK_LIMIT:
        return Reason.CONCERN
    missing = sum(len(row.limitations) for row in rows)
    return Window(rows[0].start_utc, end, score, mean, peak, missing, baseline, rows)


def _select(eligible: list[Window]) -> list[Window]:
    selected: list[Window] = []
    deferred: list[Window] = []
    for candidate in sorted(eligible, key=Window.sort_key):
        if any(candidate.start_utc < other.end_utc and other.start_utc < candidate.end_utc
               for other in selected):
            deferred.append(replace(candidate, overlaps_previous=True))
        else:
            selected.append(candidate)
            if len(selected) == 3:
                break
    return selected + deferred[:3 - len(selected)]


def rank_intervals(
    report: ScoreReport, *, timezone: str | None, activity: Activity | str,
    duration_minutes: int, period: Period | str, reference: datetime,
) -> Plan:
    activity, period = Activity(activity), Period(period)
    if type(duration_minutes) is not int or duration_minutes not in (30, 60, 120):
        raise ValueError("Duration must be 30, 60 or 120 minutes")
    if reference.utcoffset() is None:
        raise ValueError("An aware reference time is required")
    now = reference.astimezone(UTC)
    counts: Counter[Reason] = Counter()
    flags: set[str] = set()
    eligible = []
    notes = list(report.limitations)
    try:
        zone = ZoneInfo(timezone) if timezone else None
    except (ValueError, ZoneInfoNotFoundError):
        zone = None
    rows = {row.start_utc: row for row in report.intervals}
    if zone is None or not rows or len(rows) != len(report.intervals):
        counts[Reason.EVIDENCE] += 1
        notes.append("Missing timezone or missing/ambiguous forecast boundaries.")
    else:
        span = timedelta(minutes=duration_minutes)
        last = max(row.end_utc for row in rows.values())
        truncated = False
        outside_period = False
        for start, first in rows.items():
            end = start + span
            if start < now:
                continue
            if not _fits(start, duration_minutes, zone, period):
                outside_period |= end <= last
                continue
            # The trailing boundary cannot support another full activity.
            if end > last:
                truncated = True
                continue
            required = (first,)
            if duration_minutes == 120:
                following = rows.get(start + STEP)
                if following is None:
                    counts[Reason.EVIDENCE] += 1
                    continue
                required += (following,)
            flags.update(flag for row in required for flag in row.safeguards)
            if any(row.end_utc != row.start_utc + STEP for row in required):
                counts[Reason.EVIDENCE] += 1
                continue
            result = _evaluate(required, end)
            if isinstance(result, Reason):
                counts[result] += 1
            else:
                eligible.append(result)
        if truncated and not outside_period and not counts and not eligible:
            counts[Reason.EVIDENCE] += 1
            notes.append("Insufficient remaining forecast duration.")
    selected = _select(eligible)
    reason = None
    if not selected:
        # Greatest number of rejected candidates wins. Enum order resolves ties.
        reason = max(Reason, key=lambda key: counts[key]) if counts else Reason.PERIOD
    return Plan(activity, duration_minutes, period, timezone, now,
                selected[0] if selected else None, tuple(selected[1:]),
                reason, dict(counts), tuple(notes), tuple(sorted(flags)))


def plan_activity(
    forecast: EnvironmentalForecast, *, activity: Activity | str, duration_minutes: int,
    period: Period | str, reference: datetime, preferences: Iterable[Preference | str] = (),
) -> Plan:
    return rank_intervals(
        score_forecast(forecast, preferences), timezone=forecast.timezone,
        activity=activity, duration_minutes=duration_minutes, period=period, reference=reference,
    )
