from collections.abc import Iterable
from datetime import date

from momentum.domain.models import Entry


def minutes_by_day(entries: Iterable[Entry], habit_id: int) -> dict[date, int]:
    totals: dict[date, int] = {}
    for e in entries:
        if e.habit_id == habit_id:
            totals[e.local_date] = totals.get(e.local_date, 0) + e.minutes
    return totals
