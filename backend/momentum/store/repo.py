from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from momentum.domain.models import Entry, Habit, Rule
from momentum.store.db import SCHEMA, connect


@dataclass(frozen=True)
class Profile:
    name: str
    tz: str
    ai_opt_in: bool = False


@dataclass(frozen=True)
class NewEntry:
    habit_id: int
    minutes: int
    distance_km: float | None
    journal: str | None
    started_at_utc: datetime
    tz: str


def zone(tz: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Unknown time zone: {tz}") from exc


def local_date_for(instant_utc: datetime, tz: str) -> date:
    return instant_utc.astimezone(zone(tz)).date()


def _entry(row: Any) -> Entry:
    return Entry(
        id=row["id"],
        habit_id=row["habit_id"],
        minutes=row["minutes"],
        distance_km=row["distance_km"],
        started_at_utc=datetime.fromisoformat(row["started_at_utc"]),
        local_date=date.fromisoformat(row["local_date"]),
        tz=row["tz"],
        journal=row["journal"],
        request_id=row["request_id"],
    )


def _days(text: str) -> frozenset[int]:
    return frozenset(int(d) for d in text.split(",") if d)


def _habit(row: Any, rules: list[Any]) -> Habit:
    return Habit(
        id=row["id"],
        name=row["name"],
        kind=row["kind"],
        weekly_days=_days(row["weekly_days"]),
        min_minutes=row["min_minutes"],
        start_date=date.fromisoformat(row["start_date"]) if row["start_date"] else None,
        past_rules=tuple(
            Rule(date.fromisoformat(r["until"]), _days(r["weekly_days"]), r["min_minutes"])
            for r in rules
            if r["habit_id"] == row["id"]
        ),
    )


class Repo:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        with connect(self.path) as db:
            db.executescript(SCHEMA)

    def profile(self) -> Profile | None:
        with connect(self.path) as db:
            row = db.execute("SELECT * FROM profile").fetchone()
        return Profile(row["name"], row["tz"], bool(row["ai_opt_in"])) if row else None

    def save_profile(self, p: Profile) -> None:
        zone(p.tz)
        with connect(self.path) as db:
            db.execute(
                "INSERT OR REPLACE INTO profile VALUES (1, ?, ?, ?)",
                (p.name, p.tz, int(p.ai_opt_in)),
            )

    def habits(self) -> list[Habit]:
        with connect(self.path) as db:
            rules = db.execute("SELECT * FROM habit_rules ORDER BY until").fetchall()
            return [_habit(r, rules) for r in db.execute("SELECT * FROM habits ORDER BY id")]

    def save_habit(self, h: Habit, today: date | None = None) -> Habit:
        """id 0 creates; any other id updates from `today`, keeping earlier days' rules."""
        values = (h.name, h.kind, ",".join(map(str, sorted(h.weekly_days))), h.min_minutes)
        with connect(self.path) as db:
            if h.id:
                if today:  # OR IGNORE: the first edit of a day holds the true old rule
                    db.execute(
                        "INSERT OR IGNORE INTO habit_rules SELECT id, ?, weekly_days,"
                        " min_minutes FROM habits WHERE id=?",
                        (today.isoformat(), h.id),
                    )
                cur = db.execute(
                    "UPDATE habits SET name=?, kind=?, weekly_days=?, min_minutes=? WHERE id=?",
                    (*values, h.id),
                )
                if not cur.rowcount:
                    raise KeyError(h.id)
                habit_id = h.id
            else:
                start = h.start_date.isoformat() if h.start_date else None
                cur = db.execute(
                    "INSERT INTO habits (name, kind, weekly_days, min_minutes, start_date)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (*values, start),
                )
                habit_id = int(cur.lastrowid or 0)
        return next(x for x in self.habits() if x.id == habit_id)

    def add_entry(self, e: NewEntry, request_id: str) -> Entry:
        """Idempotent: replaying a request ID returns the original row."""
        if e.started_at_utc.tzinfo is None:
            raise ValueError("started_at_utc must include a time zone")
        day = local_date_for(e.started_at_utc, e.tz)
        with connect(self.path) as db:
            db.execute(
                "INSERT INTO entries (habit_id, minutes, distance_km, started_at_utc,"
                " local_date, tz, journal, request_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(request_id) DO NOTHING",
                (
                    e.habit_id,
                    e.minutes,
                    e.distance_km,
                    e.started_at_utc.astimezone(UTC).isoformat(),
                    day.isoformat(),
                    e.tz,
                    e.journal,
                    request_id,
                ),
            )
            row = db.execute("SELECT * FROM entries WHERE request_id=?", (request_id,)).fetchone()
        return _entry(row)

    def update_entry(
        self, entry_id: int, *, minutes: int, distance_km: float | None, journal: str | None
    ) -> Entry:
        with connect(self.path) as db:
            db.execute(
                "UPDATE entries SET minutes=?, distance_km=?, journal=? WHERE id=?",
                (minutes, distance_km, journal, entry_id),
            )
            row = db.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone()
        if row is None:
            raise KeyError(entry_id)
        return _entry(row)

    def delete_entry(self, entry_id: int) -> None:
        with connect(self.path) as db:
            if not db.execute("DELETE FROM entries WHERE id=?", (entry_id,)).rowcount:
                raise KeyError(entry_id)

    def entries(self, start: date = date.min, end: date = date.max) -> list[Entry]:
        with connect(self.path) as db:
            rows = db.execute(
                "SELECT * FROM entries WHERE local_date BETWEEN ? AND ? ORDER BY started_at_utc",
                (start.isoformat(), end.isoformat()),
            )
            return [_entry(r) for r in rows]

    def rest_days(self) -> frozenset[date]:
        with connect(self.path) as db:
            return frozenset(
                date.fromisoformat(r["day"]) for r in db.execute("SELECT day FROM rest_days")
            )

    def set_rest_day(self, day: date, on: bool) -> None:
        sql = (
            "INSERT OR IGNORE INTO rest_days VALUES (?)"
            if on
            else "DELETE FROM rest_days WHERE day=?"
        )
        with connect(self.path) as db:
            db.execute(sql, (day.isoformat(),))

    def export_json(self) -> dict[str, Any]:
        with connect(self.path) as db:
            return {
                table: [dict(r) for r in db.execute(f"SELECT * FROM {table}")]
                for table in ("profile", "habits", "habit_rules", "entries", "rest_days")
            }

    def reset_demo(self) -> None:
        if not self.path.name.endswith("demo.db"):
            raise PermissionError(f"Refusing to reset non-demo database: {self.path.name}")
        with connect(self.path) as db:
            for table in ("entries", "habit_rules", "habits", "rest_days", "profile"):
                db.execute(f"DELETE FROM {table}")
