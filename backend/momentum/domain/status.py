from datetime import date

from momentum.domain.models import Habit, Status


def is_scheduled(habit: Habit, day: date, rest_days: frozenset[date]) -> bool:
    started = habit.start_date is None or day >= habit.start_date
    return started and day.weekday() in habit.rule_on(day)[0] and day not in rest_days


def day_status(
    habit: Habit, day: date, minutes: int, today: date, rest_days: frozenset[date]
) -> Status:
    """Effort wins over schedule: logged minutes always count, even on a rest day."""
    if minutes >= habit.rule_on(day)[1]:
        return Status.COMPLETED
    if minutes > 0:
        return Status.PARTIAL
    if not is_scheduled(habit, day, rest_days):
        return Status.PLANNED_REST
    # Today is still open, so it is never "missed".
    return Status.MISSED if day < today else Status.UPCOMING
