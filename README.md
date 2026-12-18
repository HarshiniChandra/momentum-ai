# Momentum AI

**Never miss two days.** A habit app for busy people: one missed day gets a gentle way back,
not a broken-streak penalty. A 5-minute effort still counts.

A local, single-profile portfolio demo with synthetic data. Not medical or training advice.

![Today view with a comeback suggestion](docs/images/today-comeback.png)

## One real output

Produced by the app for the seeded week (Mon-Fri, 10-minute goal; logged 10, 5+5, -, 20, 10).
Full response: [examples/weekly-scenario-1.json](examples/weekly-scenario-1.json).

> You completed 4 of 5 planned days, 50 minutes in total. After a missed day you came back on
> Thursday. That return is the habit.

This is the **offline deterministic** reflection: a template over computed numbers, no AI model.

## Quickstart

Needs [uv](https://docs.astral.sh/uv/) (it fetches Python 3.12), Node 24 or newer, and Make.

```sh
make setup   # locked dependencies + Playwright Chromium
make demo    # http://localhost:5173  (API on :8000). Ctrl-C stops both.
```

| Command | Does |
|---|---|
| `make test` | pytest, Vitest, Playwright (ports 8765/5765, its own database) |
| `make check` | ruff, mypy, all tests, TypeScript, oxlint, build |
| `make reset-demo` | deletes `backend/momentum-demo.db` only |

Without Make: `cd backend && uv sync && uv run pytest`, `cd frontend && npm ci && npm test`,
`sh scripts/demo.sh`. On Linux, also run `npx playwright install-deps chromium` in `frontend/`.

The demo clock is frozen at Thursday 2026-12-10, 08:00 in Los Angeles, so it is repeatable.
Seeding never overwrites an existing profile. Use real time with `MOMENTUM_NOW= make demo`.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] -->|/api JSON| API[FastAPI routes]
  API --> D[domain: pure functions + injected clock]
  API --> R[(SQLite)]
  API --> P{ReflectionProvider}
  P --> O[Offline deterministic]
  P -.opt-in + server key.-> L[Claude API adapter]
  L -.numbers only.-> M[Model]
  L -->|invalid, slow or failed| O
```

Full walkthrough with flow charts: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Data flow.** A log carries a client `request_id`. The server stores the UTC instant plus the local
date and IANA zone computed at write time. Reads load rows and pass them to pure functions, so
status, completion and streaks are always computed and never stored.

## Contracts

```http
POST /api/entries
{"habit_id": 1, "minutes": 5, "request_id": "b1c9...", "distance_km": null, "journal": null}
```
Replaying a `request_id` returns the first entry. Bad input is 422; unknown IDs are 404.

```http
POST /api/reflection   {"week_start": "2026-11-30", "habit_id": 1}
-> {"text": "...", "mode": "offline-deterministic", "fallback_reason": null}
```

Also: `/api/profile`, `/api/habits`, `/api/today`, `/api/weekly`, `/api/calendar?month=YYYY-MM`,
`/api/rest-days/{date}`, `/api/export`, `/api/demo/reset`.

**Rules.** Status is completed, partial, planned rest, missed or upcoming. Today and future days are
never missed. Completion counts planned days that are over (plus today once completed). A missed day
ends a streak; a partial day neither adds to it nor ends it. A changed goal or schedule applies from
that day on; earlier days keep the rule they had. No comeback nudge appears on rest days.

## Enabling the live model (optional, costs money)

1. `export MOMENTUM_LLM_API_KEY=...` in the shell that runs `make demo`
   (optionally `MOMENTUM_LLM_MODEL`; default `claude-opus-5-5`). `.env` files are not auto-loaded.
2. In Settings, turn on the AI reflection opt-in.

Only weekly totals and per-day status and minutes are sent. No journal, name or habit name.
The request has a size limit, a 10-second timeout and a JSON schema, and numbers in the reply are
checked against your records. Any failure shows the offline text with the reason.

**Status: tested with stubs only. No live model call has been made.**

## Privacy and safety

No authentication: one local profile. The API binds to 127.0.0.1 and rejects other Host headers.
Do not expose it to a network. Export includes your journal; deletion requires typing DELETE.

## Limitations

- The UI logs at the current time only; there is no backdating form.
- Strength and meditation are logged as minutes; no sets, reps or weights.
- Habits can be added and edited but not deleted. A rest day applies to all habits.
- The reply check covers counts and minutes, not every claim a model could word.
- The comeback suggestion is rule-based and in-app. There are no notifications.
- CI runs `make setup` and `make check` on Ubuntu. Local Linux use is otherwise untried.

## Next

30-day challenges, richer analytics, backdated logging.
