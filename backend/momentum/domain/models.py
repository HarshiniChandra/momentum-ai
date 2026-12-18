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
class Habit:
    id: int
    name: str
    kind: str
    weekly_days: frozenset[int]  # Monday=0
    min_minutes: int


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
