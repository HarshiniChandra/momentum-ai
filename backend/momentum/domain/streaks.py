from collections.abc import Iterable
from datetime import date

from momentum.domain.history import past_scheduled
from momentum.domain.models import Entry, Habit, Status


def streak(
    habit: Habit,
    entries: Iterable[Entry],
    today: date,
    rest_days: frozenset[date] = frozenset(),
) -> int:
    count = 0
    for _, status in past_scheduled(habit, entries, today, rest_days):
        if status is Status.MISSED:
            break
        count += status is Status.COMPLETED
    return count
