from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class Status(StrEnum):
    PARTIAL = "partial"
    COMPLETED = "completed"
    PLANNED_REST = "planned_rest"
    MISSED = "missed"
    UPCOMING = "upcoming"


@dataclass(frozen=True)
class Rule:
    """A schedule that applied to every day before `until`."""

    until: date
    weekly_days: frozenset[int]
    min_minutes: int


@dataclass(frozen=True)
class Habit:
    id: int
    name: str
    kind: str
    weekly_days: frozenset[int]  # Monday=0
    min_minutes: int
    start_date: date | None = None  # days before this are never counted
    past_rules: tuple[Rule, ...] = ()  # oldest first

    def rule_on(self, day: date) -> tuple[frozenset[int], int]:
        """Edits apply from the day they are made, so history keeps its old rule."""
        for rule in self.past_rules:
            if day < rule.until:
                return rule.weekly_days, rule.min_minutes
        return self.weekly_days, self.min_minutes


@dataclass(frozen=True)
class Entry:
    id: int
    habit_id: int
    minutes: int
    distance_km: float | None
    started_at_utc: datetime
    local_date: date
    tz: str
    journal: str | None
    request_id: str


@dataclass(frozen=True)
class DayResult:
    day: date
    status: Status
    minutes: int
    target: int


@dataclass(frozen=True)
class WeeklySummary:
    scheduled: int
    completed: int
    pct: float | None
    total_minutes: int
    days: list[DayResult]
    missed: list[date]
    rest_days: int


@dataclass(frozen=True)
class Comeback:
    missed_date: date
    missed_count: int
    message: str
