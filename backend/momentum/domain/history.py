from collections.abc import Iterable, Iterator
from datetime import date, timedelta

from momentum.domain.aggregate import minutes_by_day
from momentum.domain.models import Entry, Habit, Status
from momentum.domain.status import day_status, is_scheduled

LOOKBACK_DAYS = 366


def past_scheduled(
    habit: Habit, entries: Iterable[Entry], today: date, rest_days: frozenset[date]
) -> Iterator[tuple[date, Status]]:
    """Scheduled days from today backwards, newest first."""
    totals = minutes_by_day(entries, habit.id)
    for back in range(LOOKBACK_DAYS):
        day = today - timedelta(days=back)
        if is_scheduled(habit, day, rest_days):
            yield day, day_status(habit, day, totals.get(day, 0), today, rest_days)
