from datetime import date

from momentum.domain.models import Habit, Status


def day_status(
    habit: Habit, day: date, minutes: int, today: date, rest_days: frozenset[date]
) -> Status:
    """Effort wins over schedule: logged minutes always count, even on a rest day."""
    if minutes >= habit.min_minutes:
        return Status.COMPLETED
    if minutes > 0:
        return Status.PARTIAL
    if day in rest_days or day.weekday() not in habit.weekly_days:
        return Status.PLANNED_REST
    # Today is still open, so it is never "missed".
    return Status.MISSED if day < today else Status.UPCOMING
