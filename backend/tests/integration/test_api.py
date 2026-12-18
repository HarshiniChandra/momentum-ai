import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from momentum.api.app import create_app
from momentum.demo_seed import DEMO_NOW, seed
from momentum.domain.clock import FixedClock
from momentum.reflection.live import LiveProvider
from momentum.store.repo import Repo

LAST_WEEK, THIS_WEEK = "2026-11-30", "2026-12-07"
PRIVATE = "journal-never-leaves"


def client(
    tmp_path: Path, now: datetime = DEMO_NOW, live: LiveProvider | None = None, seeded: bool = True
) -> TestClient:
    path = tmp_path / "demo.db"
    if seeded:
        seed(Repo(path))
    return TestClient(create_app(path, FixedClock(now), live), base_url="http://localhost")


def log(c: TestClient, rid: str, **extra: Any) -> Any:
    habit_id = c.get("/api/habits").json()[0]["id"]
    body = {"habit_id": habit_id, "minutes": 5, "request_id": rid} | extra
    return c.post("/api/entries", json=body)


def test_completed_week_scenario(tmp_path: Path) -> None:
    w = client(tmp_path).get(f"/api/weekly?week_start={LAST_WEEK}").json()["summary"]
    assert (w["completed"], w["scheduled"], w["pct"], w["total_minutes"]) == (4, 5, 0.8, 50)
    assert w["missed"] == ["2026-12-02"] and w["rest_days"] == 2


def test_thursday_morning_has_one_comeback_and_no_future_misses(tmp_path: Path) -> None:
    c = client(tmp_path)
    today = c.get("/api/today").json()
    assert today["date"] == "2026-12-10" and today["demo_clock"] is True
    assert [h["comeback"]["missed_date"] for h in today["habits"]] == ["2026-12-09"]
    week = c.get(f"/api/weekly?week_start={THIS_WEEK}").json()["summary"]
    assert week["missed"] == ["2026-12-09"]


def test_editing_tuesday_to_five_minutes_drops_below_threshold(tmp_path: Path) -> None:
    c = client(tmp_path)
    url = f"/api/weekly?week_start={THIS_WEEK}"
    first, second = [e for e in c.get(url).json()["entries"] if e["local_date"] == "2026-12-08"]
    assert c.delete(f"/api/entries/{second['id']}").status_code == 204
    assert c.put(f"/api/entries/{first['id']}", json={"minutes": 5}).status_code == 200
    assert c.get(url).json()["summary"]["days"][1]["status"] == "partial"


def test_double_submit_creates_one_entry(tmp_path: Path) -> None:
    c = client(tmp_path)
    assert log(c, "same-id").json() == log(c, "same-id").json()
    assert len(c.get("/api/today").json()["habits"][0]["entries"]) == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"minutes": -1},
        {"minutes": 2000},
        {"started_at": "2030-01-01T00:00:00Z"},
        {"started_at": "2026-12-09T10:00:00"},
        {"distance_km": -2},
    ],
)
def test_bad_entry_rejected(tmp_path: Path, bad: dict[str, Any]) -> None:
    assert log(client(tmp_path), "bad-one", **bad).status_code == 422


def test_bad_zone_and_unknown_habit(tmp_path: Path) -> None:
    c = client(tmp_path)
    assert c.put("/api/profile", json={"name": "A", "tz": "Mars/Base"}).status_code == 422
    assert log(c, "nohabit1", habit_id=999).status_code == 404


def test_empty_profile_renders_without_misses(tmp_path: Path) -> None:
    c = client(tmp_path, seeded=False)
    assert c.get("/api/today").json()["habits"] == []
    assert c.get("/api/profile").json() is None
    c.put("/api/profile", json={"name": "A", "tz": "America/Los_Angeles"})
    c.post(
        "/api/habits",
        json={"name": "Walk", "kind": "walking", "weekly_days": [0, 1, 2, 3, 4], "min_minutes": 10},
    )
    w = c.get("/api/weekly").json()["summary"]
    assert w["missed"] == [] and w["pct"] is None


def test_calendar_has_text_equivalent(tmp_path: Path) -> None:
    cal = client(tmp_path).get("/api/calendar?month=2026-12").json()
    assert len(cal["days"]) == 31
    assert "Wednesday, December 9: missed" in cal["text_equivalent"]


def test_journal_stays_out_of_model_request_and_in_export(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    def send(request: dict[str, Any]) -> str:
        sent.append(request)
        raise TimeoutError

    c = client(tmp_path, live=LiveProvider(send))
    log(c, "with-journal", journal=PRIVATE)
    body = {"week_start": THIS_WEEK}
    assert c.post("/api/reflection", json=body).json()["mode"] == "offline-deterministic"
    assert sent == []  # not opted in yet
    c.put("/api/profile", json={"name": "Sam", "tz": "America/Los_Angeles", "ai_opt_in": True})
    r = c.post("/api/reflection", json=body).json()
    assert r["fallback_reason"] and len(sent) == 1
    assert PRIVATE not in json.dumps(sent)
    assert PRIVATE in c.get("/api/export").text


def test_reset_needs_confirmation_then_empties(tmp_path: Path) -> None:
    c = client(tmp_path)
    assert c.post("/api/demo/reset", json={"confirm": "no"}).status_code == 422
    assert c.post("/api/demo/reset", json={"confirm": "DELETE"}).status_code == 204
    assert c.get("/api/today").json()["habits"] == []


def test_seed_twice_does_not_duplicate(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "demo.db")
    seed(repo)
    count = len(repo.entries())
    seed(repo)
    assert (len(repo.entries()), len(repo.habits())) == (count, 1)


def test_foreign_host_is_refused(tmp_path: Path) -> None:
    c = client(tmp_path, now=datetime(2026, 12, 10, 16, tzinfo=UTC))
    assert c.get("/api/export", headers={"host": "evil.example"}).status_code == 400


def test_editing_a_habit_leaves_past_days_as_they_were(tmp_path: Path) -> None:
    c = client(tmp_path)
    habit_id = c.get("/api/habits").json()[0]["id"]
    body = {
        "name": "Walk",
        "kind": "walking",
        "weekly_days": [0, 1, 2, 3, 4, 5, 6],
        "min_minutes": 20,
    }
    assert c.put(f"/api/habits/{habit_id}", json=body).status_code == 200
    # A second edit the same day must not replace the remembered old rule.
    c.put(f"/api/habits/{habit_id}", json=body | {"min_minutes": 30})

    last = c.get(f"/api/weekly?week_start={LAST_WEEK}").json()["summary"]
    assert (last["completed"], last["scheduled"]) == (4, 5)
    assert last["missed"] == ["2026-12-02"]
    this = c.get(f"/api/weekly?week_start={THIS_WEEK}").json()["summary"]
    assert [d["target"] for d in this["days"][:4]] == [10, 10, 10, 30]
    assert "habit_rules" in c.get("/api/export").json()
