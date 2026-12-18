from dataclasses import replace

from momentum.domain.models import Status
from momentum.domain.streaks import streak
from momentum.domain.weekly import weekly_summary

from .helpers import MON, WALK, WEEK, day, entry


def test_completed_week_scenario() -> None:
    s = weekly_summary(WALK, WEEK, MON, today=day(7))
    assert (s.completed, s.scheduled, s.pct, s.total_minutes) == (4, 5, 0.8, 50)
    assert s.missed == [day(2)]
    assert s.rest_days == 2


def test_changed_target_changes_counts() -> None:
    s = weekly_summary(replace(WALK, min_minutes=15), WEEK, MON, today=day(7))
    assert (s.completed, s.scheduled, s.total_minutes) == (1, 5, 50)
    assert s.days[0].status is Status.PARTIAL


def test_midweek_has_no_future_misses() -> None:
    s = weekly_summary(WALK, WEEK[:3], MON, today=day(3))
    assert s.missed == [day(2)]
    assert (s.completed, s.scheduled) == (2, 3)
    assert [d.status for d in s.days[3:5]] == [Status.UPCOMING, Status.UPCOMING]


def test_editing_tuesday_to_five_minutes_drops_below_threshold() -> None:
    s = weekly_summary(WALK, [WEEK[0], entry(day(1), 5)], MON, today=day(3))
    assert s.days[1].status is Status.PARTIAL
    assert s.completed == 1


def test_all_rest_week_has_no_percentage() -> None:
    s = weekly_summary(replace(WALK, weekly_days=frozenset()), [], MON, today=day(7))
    assert s.pct is None and s.scheduled == 0 and s.missed == []


def test_new_habit_has_no_misses_before_it_started() -> None:
    s = weekly_summary(replace(WALK, start_date=day(3)), [], MON, today=day(3))
    assert s.missed == []


def test_streak_skips_rest_days_and_open_today() -> None:
    assert streak(WALK, WEEK, today=day(7)) == 2  # Thu, Fri; Mon next is still open


def test_streak_partial_day_holds_without_adding() -> None:
    assert streak(WALK, [entry(day(0), 10), entry(day(1), 4), entry(day(2), 10)], day(3)) == 2
