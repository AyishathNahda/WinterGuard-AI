from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from .rules import VERSION, Preference


@dataclass(frozen=True)
class Contribution:
    component: Preference
    selected: bool
    score: Decimal
    baseline: Decimal
    adjustment: Decimal

    @property
    def total(self) -> Decimal:
        return self.baseline + self.adjustment


@dataclass(frozen=True)
class IntervalScore:
    start_utc: datetime
    end_utc: datetime
    status: Literal["complete", "partial", "insufficient_data"]
    aqi_category: str | None
    safeguards: tuple[str, ...]
    limitations: tuple[str, ...]
    contributions: tuple[Contribution, ...] = ()
    baseline: Decimal | None = None
    selected_contribution: Decimal | None = None
    personalised: Decimal | None = None
    rules_version: str = VERSION

    @property
    def passes_safeguards(self) -> bool:
        return self.personalised is not None and not self.safeguards


@dataclass(frozen=True)
class ScoreReport:
    intervals: tuple[IntervalScore, ...]
    limitations: tuple[str, ...]
    rules_version: str = VERSION
