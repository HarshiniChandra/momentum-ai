from collections.abc import Iterable
from datetime import date

from momentum.domain.history import past_scheduled
from momentum.domain.models import Comeback, Entry, Habit, Status
from momentum.domain.status import is_scheduled


def comeback(
    habit: Habit,
    entries: Iterable[Entry],
    today: date,
    rest_days: frozenset[date] = frozenset(),
) -> Comeback | None:
    if not is_scheduled(habit, today, rest_days):
        return None  # rest means rest: no nudge
    entries = list(entries)
    if any(e.habit_id == habit.id and e.local_date == today and e.minutes for e in entries):
        return None  # already back

    # With no start date, don't treat the time before the first entry as misses.
    first = habit.start_date or min(
        (e.local_date for e in entries if e.habit_id == habit.id), default=today
    )
    missed: list[date] = []
    for day, status in past_scheduled(habit, entries, today, rest_days):
        if day == today:
            continue
        if status is not Status.MISSED or day < first:
            break
        missed.append(day)
    if not missed:
        return None

    lead = "One missed day is just one day." if len(missed) == 1 else "Welcome back. Today counts."
    return Comeback(
        missed_date=missed[0],
        missed_count=len(missed),
        message=f"{lead} Just 5 minutes is a real step back to {habit.name.lower()}.",
    )
