from momentum.domain.comeback import comeback

from .helpers import WALK, WEEK, day, entry


def test_thursday_morning_suggests_comeback_after_missed_wednesday() -> None:
    c = comeback(WALK, WEEK[:3], today=day(3))
    assert c is not None
    assert (c.missed_date, c.missed_count) == (day(2), 1)
    assert "5 minutes" in c.message


def test_no_comeback_after_completed_day() -> None:
    assert comeback(WALK, WEEK[:3], today=day(2)) is None


def test_no_comeback_once_today_has_minutes() -> None:
    assert comeback(WALK, [*WEEK[:3], entry(day(3), 5)], today=day(3)) is None


def test_two_misses_still_offers_a_way_back() -> None:
    c = comeback(WALK, [entry(day(0), 10)], today=day(3))
    assert c is not None and c.missed_count == 2


def test_no_comeback_without_history() -> None:
    from dataclasses import replace

    assert comeback(replace(WALK, start_date=day(3)), [], today=day(3)) is None


def test_no_nudge_on_a_chosen_rest_day() -> None:
    assert comeback(WALK, WEEK[:3], today=day(3), rest_days=frozenset({day(3)})) is None


def test_no_nudge_on_an_unscheduled_day() -> None:
    assert comeback(WALK, WEEK[:4], today=day(5)) is None  # Saturday
