from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from momentum.domain.models import Habit
from momentum.store.repo import NewEntry, Repo, local_date_for

LA = "America/Los_Angeles"


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    r = Repo(tmp_path / "demo.db")
    r.save_habit(Habit(0, "Walk", "walking", frozenset({0, 1}), 10))
    return r


def new(at: datetime, minutes: int = 10, tz: str = LA) -> NewEntry:
    return NewEntry(
        habit_id=1, minutes=minutes, distance_km=None, journal="private", started_at_utc=at, tz=tz
    )


def test_midnight_boundary_la() -> None:
    assert local_date_for(datetime(2027, 3, 14, 7, 59, tzinfo=UTC), LA) == date(2027, 3, 13)
    assert local_date_for(datetime(2027, 3, 14, 8, 1, tzinfo=UTC), LA) == date(2027, 3, 14)


def test_dst_spring_forward_day_has_correct_local_date() -> None:
    # After the clocks jump, LA is UTC-7, so midnight moves to 07:00Z.
    assert local_date_for(datetime(2027, 3, 15, 6, 59, tzinfo=UTC), LA) == date(2027, 3, 14)
    assert local_date_for(datetime(2027, 3, 15, 7, 1, tzinfo=UTC), LA) == date(2027, 3, 15)


def test_double_submit_same_request_id_creates_one_row(repo: Repo) -> None:
    at = datetime(2027, 3, 1, 18, tzinfo=UTC)
    first = repo.add_entry(new(at), "abc")
    second = repo.add_entry(new(at), "abc")
    assert first == second
    assert len(repo.entries()) == 1


def test_invalid_tz_rejected(repo: Repo) -> None:
    with pytest.raises(ValueError):
        repo.add_entry(new(datetime(2027, 3, 1, tzinfo=UTC), tz="Mars/Base"), "x")
    assert repo.entries() == []


def test_update_and_delete(repo: Repo) -> None:
    e = repo.add_entry(new(datetime(2027, 3, 1, 18, tzinfo=UTC)), "a")
    assert repo.update_entry(e.id, minutes=5, distance_km=1.5, journal=None).minutes == 5
    repo.delete_entry(e.id)
    assert repo.entries() == []
    with pytest.raises(KeyError):
        repo.delete_entry(e.id)


def test_rest_day_toggle_and_export(repo: Repo) -> None:
    repo.set_rest_day(date(2027, 3, 2), True)
    assert repo.rest_days() == frozenset({date(2027, 3, 2)})
    repo.add_entry(new(datetime(2027, 3, 1, 18, tzinfo=UTC)), "a")
    assert repo.export_json()["entries"][0]["journal"] == "private"
    repo.set_rest_day(date(2027, 3, 2), False)
    assert repo.rest_days() == frozenset()


def test_reset_clears_demo_data(repo: Repo) -> None:
    repo.reset_demo()
    assert repo.habits() == []


def test_reset_refuses_non_demo_path(tmp_path: Path) -> None:
    other = Repo(tmp_path / "real.db")
    other.save_habit(Habit(0, "Walk", "walking", frozenset(), 10))
    with pytest.raises(PermissionError):
        other.reset_demo()
    assert len(other.habits()) == 1
