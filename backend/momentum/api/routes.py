import calendar as cal
from dataclasses import asdict, replace
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Request, Response

from momentum.api.schemas import (
    EntryEdit,
    EntryIn,
    HabitIn,
    ProfileIn,
    ReflectionIn,
    ResetIn,
    RestIn,
)
from momentum.domain.aggregate import minutes_by_day
from momentum.domain.clock import FixedClock
from momentum.domain.comeback import comeback
from momentum.domain.models import Habit, WeeklySummary
from momentum.domain.status import day_status
from momentum.domain.streaks import streak
from momentum.domain.weekly import weekly_summary
from momentum.reflection.offline import OfflineProvider
from momentum.store.repo import NewEntry, Profile, Repo, local_date_for

router = APIRouter()


def _repo(request: Request) -> Repo:
    repo: Repo = request.app.state.repo
    return repo


def _tz(repo: Repo) -> str:
    profile = repo.profile()
    return profile.tz if profile else "UTC"


def _today(request: Request) -> date:
    return local_date_for(request.app.state.clock.now(), _tz(_repo(request)))


def _habit(repo: Repo, habit_id: int | None) -> Habit:
    for h in repo.habits():
        if habit_id in (None, h.id):
            return h
    raise KeyError(habit_id)


def _week(request: Request, habit_id: int | None, week_start: date | None) -> WeeklySummary:
    repo = _repo(request)
    today = _today(request)
    start = week_start or today
    start -= timedelta(days=start.weekday())
    return weekly_summary(_habit(repo, habit_id), repo.entries(), start, today, repo.rest_days())


@router.get("/profile")
def get_profile(request: Request) -> Any:
    return _repo(request).profile()


@router.put("/profile")
def put_profile(body: ProfileIn, request: Request) -> Any:
    profile = Profile(**body.model_dump())
    _repo(request).save_profile(profile)
    return profile


@router.get("/habits")
def get_habits(request: Request) -> Any:
    return _repo(request).habits()


@router.post("/habits", status_code=201)
def post_habit(body: HabitIn, request: Request) -> Any:
    habit = Habit(
        0,
        body.name,
        body.kind,
        frozenset(_weekdays(body)),
        body.min_minutes,
        start_date=_today(request),
    )
    return _repo(request).save_habit(habit)


@router.put("/habits/{habit_id}")
def put_habit(habit_id: int, body: HabitIn, request: Request) -> Any:
    habit = Habit(habit_id, body.name, body.kind, frozenset(_weekdays(body)), body.min_minutes)
    return _repo(request).save_habit(habit, _today(request))


def _weekdays(body: HabitIn) -> set[int]:
    if not body.weekly_days <= set(range(7)):
        raise ValueError("weekly_days must be 0 (Monday) to 6 (Sunday)")
    return body.weekly_days


@router.post("/entries", status_code=201)
def post_entry(body: EntryIn, request: Request) -> Any:
    repo = _repo(request)
    _habit(repo, body.habit_id)
    now: datetime = request.app.state.clock.now()
    at = body.started_at or now
    if at > now + timedelta(minutes=5):
        raise ValueError("Entries cannot be logged in the future")
    new = NewEntry(body.habit_id, body.minutes, body.distance_km, body.journal, at, _tz(repo))
    return repo.add_entry(new, body.request_id)


@router.put("/entries/{entry_id}")
def put_entry(entry_id: int, body: EntryEdit, request: Request) -> Any:
    repo = _repo(request)
    current = next((e for e in repo.entries() if e.id == entry_id), None)
    if current is None:
        raise KeyError(entry_id)
    # Fields the client did not send keep their stored value.
    sent = body.model_dump(exclude_unset=True)
    merged = replace(current, **sent)
    return repo.update_entry(
        entry_id, minutes=merged.minutes, distance_km=merged.distance_km, journal=merged.journal
    )


@router.delete("/entries/{entry_id}", status_code=204)
def delete_entry(entry_id: int, request: Request) -> None:
    _repo(request).delete_entry(entry_id)


@router.put("/rest-days/{day}", status_code=204)
def put_rest_day(day: date, body: RestIn, request: Request) -> None:
    _repo(request).set_rest_day(day, body.on)


@router.get("/today")
def get_today(request: Request) -> Any:
    repo, today = _repo(request), _today(request)
    entries, rest = repo.entries(), repo.rest_days()
    habits = []
    for h in repo.habits():
        minutes = minutes_by_day(entries, h.id).get(today, 0)
        habits.append(
            {
                "habit": h,
                "minutes": minutes,
                "status": day_status(h, today, minutes, today, rest),
                "streak": streak(h, entries, today, rest),
                "comeback": comeback(h, entries, today, rest),
                "entries": [e for e in entries if e.habit_id == h.id and e.local_date == today],
            }
        )
    return {
        "date": today,
        "resting": today in rest,
        "demo_clock": isinstance(request.app.state.clock, FixedClock),
        "habits": habits,
    }


@router.get("/weekly")
def get_weekly(
    request: Request, week_start: date | None = None, habit_id: int | None = None
) -> Any:
    summary = _week(request, habit_id, week_start)
    habit = _habit(_repo(request), habit_id)
    entries = _repo(request).entries(summary.days[0].day, summary.days[-1].day)
    return {
        "habit": habit,
        "summary": asdict(summary),
        "entries": [e for e in entries if e.habit_id == habit.id],
    }


@router.get("/calendar")
def get_calendar(request: Request, month: str, habit_id: int | None = None) -> Any:
    first = date.fromisoformat(f"{month}-01")
    repo, today = _repo(request), _today(request)
    habit, rest = _habit(repo, habit_id), repo.rest_days()
    totals = minutes_by_day(repo.entries(), habit.id)
    days, text = [], []
    for n in range(cal.monthrange(first.year, first.month)[1]):
        d = first + timedelta(days=n)
        minutes = totals.get(d, 0)
        status = day_status(habit, d, minutes, today, rest)
        days.append({"day": d, "minutes": minutes, "status": status})
        logged = f", {minutes} minutes" if minutes else ""
        text.append(f"{d:%A, %B} {d.day}: {status.replace('_', ' ')}{logged}")
    return {"habit": habit, "days": days, "text_equivalent": text}


@router.post("/reflection")
def post_reflection(body: ReflectionIn, request: Request) -> Any:
    summary = _week(request, body.habit_id, body.week_start)
    profile = _repo(request).profile()
    live = request.app.state.live
    if profile and profile.ai_opt_in:
        if live:
            return live.reflect(summary)
        return replace(
            OfflineProvider().reflect(summary),
            fallback_reason="No API key is configured on the server",
        )
    return OfflineProvider().reflect(summary)


@router.get("/export")
def get_export(request: Request, response: Response) -> Any:
    response.headers["content-disposition"] = "attachment; filename=momentum-export.json"
    return _repo(request).export_json()


@router.post("/demo/reset", status_code=204)
def post_reset(body: ResetIn, request: Request) -> None:
    _repo(request).reset_demo()
