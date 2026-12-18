from datetime import UTC, date, datetime, timedelta

from momentum.domain.models import Entry, Habit

WALK = Habit(
    id=1, name="Walk", kind="walking", weekly_days=frozenset({0, 1, 2, 3, 4}), min_minutes=10
)
MON = date(2027, 3, 1)


def day(offset: int) -> date:
    return MON + timedelta(days=offset)


def entry(on: date, minutes: int) -> Entry:
    return Entry(
        id=0,
        habit_id=1,
        minutes=minutes,
        distance_km=None,
        started_at_utc=datetime(on.year, on.month, on.day, 18, tzinfo=UTC),
        local_date=on,
        tz="America/Los_Angeles",
        journal=None,
        request_id="r",
    )


# Mon 10, Tue 5+5, Thu 20, Fri 10
WEEK = [entry(day(0), 10), entry(day(1), 5), entry(day(1), 5), entry(day(3), 20), entry(day(4), 10)]
