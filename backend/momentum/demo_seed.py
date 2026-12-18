"""Original synthetic data: one finished week, then Monday and Tuesday of the next."""

import os
from datetime import UTC, date, datetime
from pathlib import Path

from momentum.domain.models import Habit
from momentum.store.repo import NewEntry, Profile, Repo

TZ = "America/Los_Angeles"
DEMO_NOW = datetime(2026, 12, 10, 16, 0, tzinfo=UTC)  # Thursday 08:00 in Los Angeles
ENTRIES = [  # (day, minutes, part of day)
    (date(2026, 11, 30), 10, "a"),
    (date(2026, 12, 1), 5, "a"),
    (date(2026, 12, 1), 5, "b"),
    (date(2026, 12, 3), 20, "a"),
    (date(2026, 12, 4), 10, "a"),
    (date(2026, 12, 7), 10, "a"),
    (date(2026, 12, 8), 5, "a"),
    (date(2026, 12, 8), 5, "b"),
]


def seed(repo: Repo) -> None:
    """Safe to run repeatedly; never touches a profile the user already set up."""
    if repo.profile() is not None:
        return
    repo.save_profile(Profile("Sam", TZ))
    habit = repo.save_habit(
        Habit(0, "Walk", "walking", frozenset(range(5)), 10, start_date=ENTRIES[0][0])
    )
    for day, minutes, part in ENTRIES:
        hour = 17 if part == "a" else 21
        at = datetime(day.year, day.month, day.day, hour, tzinfo=UTC)
        repo.add_entry(NewEntry(habit.id, minutes, None, None, at, TZ), f"demo-{day}-{part}")


if __name__ == "__main__":
    seed(Repo(Path(os.environ.get("MOMENTUM_DB", "momentum-demo.db"))))
