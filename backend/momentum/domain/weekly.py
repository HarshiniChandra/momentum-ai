from collections.abc import Iterable
from datetime import date, timedelta

from momentum.domain.aggregate import minutes_by_day
from momentum.domain.models import DayResult, Entry, Habit, Status, WeeklySummary
from momentum.domain.status import day_status, is_scheduled


def weekly_summary(
    habit: Habit,
    entries: Iterable[Entry],
    week_start: date,
    today: date,
    rest_days: frozenset[date] = frozenset(),
) -> WeeklySummary:
    totals = minutes_by_day(entries, habit.id)
    days = []
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        minutes = totals.get(day, 0)
        status = day_status(habit, day, minutes, today, rest_days)
        days.append(DayResult(day, status, minutes, habit.rule_on(day)[1]))

    # Only days that have been decided count: today joins once it is completed.
    decided = [
        d
        for d in days
        if is_scheduled(habit, d.day, rest_days)
        and (d.day < today or (d.day == today and d.status is Status.COMPLETED))
    ]
    completed = sum(d.status is Status.COMPLETED for d in decided)
    return WeeklySummary(
        scheduled=len(decided),
        completed=completed,
        pct=completed / len(decided) if decided else None,
        total_minutes=sum(d.minutes for d in days),
        days=days,
        missed=[d.day for d in days if d.status is Status.MISSED],
        rest_days=sum(d.status is Status.PLANNED_REST for d in days),
    )
