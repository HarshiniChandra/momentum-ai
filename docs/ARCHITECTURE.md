# Momentum AI architecture

How a tap on the screen becomes a saved entry, a status, a comeback nudge and a weekly reflection.

**Contents:** [System](#1-system-overview) · [Code map](#2-code-map) · [Data](#3-data-model) ·
[Start-up](#4-start-up-and-onboarding) · [Logging](#5-logging-an-activity) ·
[Day status](#6-how-a-day-gets-its-status) · [Comeback](#7-comeback-suggestion) ·
[Reflection](#8-weekly-reflection) · [Edits](#9-edits-deletes-and-history) ·
[Errors and safety](#10-errors-and-safety) · [Testing](#11-testing)

## 1. System overview

```mermaid
flowchart TB
  subgraph Browser
    UI["React + TypeScript pages"]
    Client["api.ts: fetch + useApi"]
  end
  subgraph Server["FastAPI process on 127.0.0.1"]
    Host["Trusted host check"]
    Routes["api/routes.py + schemas.py"]
    Domain["domain/: pure rules"]
    Repo["store/repo.py"]
    Reflect["reflection/: providers"]
    Clock["Clock: system or frozen"]
  end
  DB[("SQLite file")]
  Model["Claude API (optional)"]

  UI --> Client
  Client -->|"/api JSON, via Vite proxy"| Host
  Host --> Routes
  Routes --> Clock
  Routes --> Repo
  Repo --> DB
  Routes --> Domain
  Routes --> Reflect
  Reflect -.->|"opt-in: numbers only"| Model
```

The one rule that shapes the design: **the database stores what happened, and the domain code
decides what it means.** Status, completion, streaks and comebacks are computed on every read.

## 2. Code map

| Path | Job | Does I/O? |
|---|---|---|
| `frontend/src/pages/` | Today, Week, Calendar, Settings, Onboarding | via `api.ts` |
| `frontend/src/components/` | Quick log, entry editor, habit form, badges, ring | via `api.ts` |
| `backend/momentum/api/` | Validate input, call storage and rules, return JSON | HTTP |
| `backend/momentum/domain/` | Status, totals, weekly summary, streak, comeback | none |
| `backend/momentum/store/` | Tables, queries, time zones, idempotency, export, reset | SQLite |
| `backend/momentum/reflection/` | Offline text and the opt-in model adapter | network (live only) |
| `backend/momentum/demo_seed.py` | Synthetic demo data | SQLite |

`domain/` imports nothing from the other layers, so its tests need no server or database.

## 3. Data model

```mermaid
erDiagram
  habits ||--o{ entries : has
  habits ||--o{ habit_rules : remembers
  profile {
    int id "always 1"
    text name
    text tz "IANA zone"
    int ai_opt_in
  }
  habits {
    int id
    text name
    text kind
    text weekly_days "0 is Monday"
    int min_minutes
    text start_date
  }
  habit_rules {
    int habit_id
    text until "old rule applies before this day"
    text weekly_days
    int min_minutes
  }
  entries {
    int id
    int habit_id
    int minutes
    real distance_km
    text started_at_utc "the instant"
    text local_date "the day it counts for"
    text tz
    text journal "private"
    text request_id "unique"
  }
  rest_days {
    text day
  }
```

`profile` and `rest_days` are not linked to a habit: there is one user, and a rest day covers
every habit.

**Why store both a UTC time and a local date?** A walk at 23:59 in Los Angeles is already the next
day in UTC. The local date is fixed when the entry is written, so later travel or a daylight-saving
change never moves it to another day.

## 4. Start-up and onboarding

`make demo` seeds the database (only if there is no profile), starts the API, then starts the UI.

```mermaid
flowchart TD
  A["App opens"] --> B["GET /api/profile and /api/habits"]
  B -->|request fails| E["Error card with Try again"]
  E --> B
  B --> C{"Profile exists?"}
  C -->|no| P["Ask name and time zone, then PUT /api/profile"]
  P --> H["Choose activity, days and smallest version"]
  C -->|yes| D{"Any habits?"}
  D -->|no| H
  H -->|"POST /api/habits"| T["Today"]
  D -->|yes| T
```

A new habit's `start_date` is today, so nothing before it counts as missed.

## 5. Logging an activity

```mermaid
sequenceDiagram
  actor U as User
  participant F as QuickLog form
  participant A as API
  participant R as Repo
  participant D as SQLite

  Note over F: Creates a request_id and keeps it until a save succeeds
  U->>F: Tap "Log Walk"
  F->>A: POST /api/entries (minutes, request_id)
  A->>A: Validate ranges, habit exists, not in the future
  A->>R: add_entry(entry, request_id)
  R->>R: local_date = UTC instant in the user's zone
  R->>D: INSERT, do nothing if request_id exists
  R->>D: SELECT the row with that request_id
  R-->>A: The one stored entry
  A-->>F: 201 Created
  F->>A: GET /api/today
  A-->>F: New status, ring, streak, comeback

  Note over F,A: If the reply is lost, pressing again sends the same request_id
```

The time comes from the server's injected clock unless the request includes `started_at`.

## 6. How a day gets its status

`day_status` in `domain/status.py`. Several sessions on one day are added together first.

```mermaid
flowchart TD
  S["Total minutes for this habit on this day"] --> A{"At least the goal?"}
  A -->|yes| C["completed"]
  A -->|no| B{"More than 0?"}
  B -->|yes| P["partial"]
  B -->|no| R{"Scheduled day?"}
  R -->|no| PR["planned_rest"]
  R -->|yes| T{"Before today?"}
  T -->|yes| M["missed"]
  T -->|no| U["upcoming"]
```

"Scheduled" means all three: on or after the start date, on a chosen weekday, and not marked as
rest. The goal and weekdays used are the ones in force **on that day** (section 9).

Effort is checked before the schedule, so activity on a rest day still counts.

### Weekly numbers

`weekly_summary` in `domain/weekly.py` builds seven day results, then counts only days that are
**decided**: scheduled days before today, plus today once it is completed.

```mermaid
flowchart LR
  E["Entries"] --> T["Add minutes per day"]
  T --> S["Status for Mon to Sun"]
  S --> F["Keep decided days"]
  F --> N["completed / scheduled = percentage"]
  S --> M["Missed list, rest days, total minutes"]
```

With no decided days the percentage is empty (shown as a dash), never a division by zero.

**Streak** (`domain/streaks.py`) walks backwards over scheduled days: completed adds one, partial
neither adds nor ends it, missed ends it.

## 7. Comeback suggestion

`comeback` in `domain/comeback.py`. This is the "never miss two days" rule. It is a fixed rule, not
a model.

```mermaid
flowchart TD
  A["Open Today"] --> B{"Is today a scheduled day?"}
  B -->|no| N["No nudge: rest means rest"]
  B -->|yes| C{"Anything logged today?"}
  C -->|yes| N2["No nudge: already back"]
  C -->|no| D["Walk back over earlier scheduled days, counting misses in a row"]
  D --> E{"How many?"}
  E -->|0| N3["No nudge"]
  E -->|1| O["One missed day is just one day"]
  E -->|2 or more| W["Welcome back. Today counts"]
```

The walk stops at the first day that was not missed, or at the habit's start.

## 8. Weekly reflection

```mermaid
flowchart TD
  A["Write my reflection"] --> B["Server computes the weekly summary"]
  B --> C{"Opted in?"}
  C -->|no| O["Offline text from the numbers"]
  C -->|yes| D{"Server has an API key?"}
  D -->|no| O2["Offline text + reason"]
  D -->|yes| E["Build request: totals, weekday, status, minutes"]
  E --> F{"Within size limit?"}
  F -->|no| O2
  F -->|yes| G["Call model: 10 s timeout, no retries, JSON schema"]
  G -->|error or stopped early| O2
  G --> H{"Valid shape?"}
  H -->|no| O2
  H -->|yes| I{"Numbers match the records?"}
  I -->|no| O2
  I -->|yes| L["Show text, labeled as live AI"]
```

**What leaves the machine:** completed, scheduled, total minutes, and each day's weekday, status and
minutes. **What never leaves:** journal, your name, the habit name, distance.

The screen always says which kind of text you are reading. The live path has been tested with
stubs only.

## 9. Edits, deletes and history

```mermaid
flowchart TD
  A["Change an entry"] -->|"PUT or DELETE /api/entries/id"| B["Row updated or removed"]
  B --> C["Next read recalculates status, week and streak"]
  H["Change a habit's goal or days"] -->|"PUT /api/habits/id"| I["Save the old rule with until = today"]
  I --> J["Save the new rule on the habit"]
  J --> K["Earlier days use the old rule; today onward uses the new one"]
```

Without `habit_rules`, raising a goal from 10 to 20 minutes would turn last week's completed days
into partial ones. Only the first edit of a day records an old rule, so several edits in one day
keep the rule that was true before that day.

**Delete everything** needs the word `DELETE`, and the server refuses to reset any database whose
file name does not end in `demo.db`.

## 10. Errors and safety

| Situation | Result |
|---|---|
| Missing or out-of-range field, unknown time zone, future entry | 422 |
| Unknown habit or entry | 404 |
| Request from a non-local host name | 400 |
| Save fails in the browser | Message shown; the retry reuses the request ID |
| Page fails to load | Error card with "Try again" |

There is no login. This is a single-profile demo and must not be exposed to a network.

## 11. Testing

```mermaid
flowchart BT
  U["pytest unit: rules and reflection checks"] --> I["pytest integration: SQLite and HTTP API"]
  I --> V["Vitest: screens with a stubbed network"]
  V --> P["Playwright: real browser, API and database"]
```

A frozen clock makes "Thursday morning" the same on every run, which is how midnight,
daylight-saving and missed-day cases are tested. `make check` runs everything, locally and in CI.

For design trade-offs and scaling, see [interview.md](interview.md).
