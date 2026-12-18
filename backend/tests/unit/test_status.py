from datetime import UTC, date, datetime

from momentum.domain.aggregate import minutes_by_day
from momentum.domain.models import Entry, Habit, Status
from momentum.domain.status import day_status

WALK = Habit(
    id=1, name="Walk", kind="walking", weekly_days=frozenset({0, 1, 2, 3, 4}), min_minutes=10
)
MON, SAT = date(2027, 3, 1), date(2027, 3, 6)
TODAY = date(2027, 3, 4)  # Thursday


def entry(day: date, minutes: int, habit_id: int = 1) -> Entry:
    return Entry(
        id=0,
        habit_id=habit_id,
        minutes=minutes,
        distance_km=None,
        started_at_utc=datetime(day.year, day.month, day.day, 18, tzinfo=UTC),
        local_date=day,
        tz="America/Los_Angeles",
        journal=None,
        request_id="r",
    )


def test_two_sessions_5_plus_5_complete_10_target() -> None:
    total = minutes_by_day([entry(MON, 5), entry(MON, 5), entry(MON, 9, habit_id=2)], 1)[MON]
    assert total == 10
    assert day_status(WALK, MON, total, TODAY, frozenset()) is Status.COMPLETED


def test_below_threshold_is_partial() -> None:
    assert day_status(WALK, MON, 5, TODAY, frozenset()) is Status.PARTIAL


def test_future_day_is_upcoming_never_missed() -> None:
    assert day_status(WALK, date(2027, 3, 5), 0, TODAY, frozenset()) is Status.UPCOMING


def test_unscheduled_day_is_planned_rest() -> None:
    assert day_status(WALK, SAT, 0, date(2027, 3, 8), frozenset()) is Status.PLANNED_REST


def test_chosen_rest_day_is_planned_rest() -> None:
    assert day_status(WALK, MON, 0, TODAY, frozenset({MON})) is Status.PLANNED_REST


def test_today_without_entry_is_upcoming_not_missed() -> None:
    assert day_status(WALK, TODAY, 0, TODAY, frozenset()) is Status.UPCOMING


def test_past_scheduled_day_without_entry_is_missed() -> None:
    assert day_status(WALK, MON, 0, TODAY, frozenset()) is Status.MISSED
