import { useState } from "react";
import { api, useApi, type Reflection, type WeeklyData } from "../api";
import { HabitPicker } from "../components/HabitPicker";
import { EntryRow } from "../components/EntryRow";
import { Loading } from "../components/Loading";
import { StatusBadge } from "../components/StatusBadge";

function addDays(day: string, n: number): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

const weekday = (day: string) =>
  new Date(`${day}T00:00:00Z`).toLocaleDateString("en-US", { weekday: "long", timeZone: "UTC" });

export function Weekly() {
  const [start, setStart] = useState<string>();
  const [habitId, setHabitId] = useState<number>();
  const query = new URLSearchParams();
  if (start) query.set("week_start", start);
  if (habitId) query.set("habit_id", String(habitId));
  const { data, error, reload } = useApi<WeeklyData>(query.size ? `/weekly?${query}` : "/weekly");
  const [reflection, setReflection] = useState<Reflection>();
  const [reflectError, setReflectError] = useState("");
  if (!data) return <Loading error={error} retry={reload} />;

  const { summary, entries, habit } = data;
  const first = summary.days[0]!.day;
  const go = (n: number) => { setStart(addDays(first, n)); setReflection(undefined); };
  const reflect = () => {
    setReflectError("");
    api<Reflection>("/reflection", "POST", { week_start: first, habit_id: habit.id }).then(
      setReflection, (e: Error) => setReflectError(e.message));
  };

  return (
    <>
      <h1>Your week</h1>
      <HabitPicker value={habitId}
                   onPick={(id) => { setHabitId(id); setReflection(undefined); }} />
      <div className="row spread">
        <button onClick={() => go(-7)}>Previous week</button>
        <h2>{first}</h2>
        <button onClick={() => go(7)}>Next week</button>
      </div>
      <dl className="stats card">
        <div><dt>Planned days done</dt><dd>{summary.completed}/{summary.scheduled}</dd></div>
        <div><dt>Completion</dt><dd>{summary.pct === null ? "—" : `${Math.round(summary.pct * 100)}%`}</dd></div>
        <div><dt>Minutes</dt><dd>{summary.total_minutes}</dd></div>
        <div><dt>Rest days</dt><dd>{summary.rest_days}</dd></div>
      </dl>
      <section className="card">
        {summary.days.map((d) => (
          <details key={d.day}>
            <summary>
              <span className="day">{weekday(d.day)}</span>
              <span className="bar" aria-hidden="true">
                <span style={{ width: `${Math.min(100, (d.minutes / (d.target ?? habit.min_minutes)) * 100)}%` }} />
              </span>
              <span>{d.minutes} min </span>
              <StatusBadge status={d.status} />
            </summary>
            <ul>
              {entries.filter((e) => e.local_date === d.day).map((e) => (
                <EntryRow key={`${e.id}-${e.minutes}`} entry={e}
                          onChanged={() => { setReflection(undefined); void reload(); }} />
              ))}
            </ul>
            {d.minutes === 0 && <p className="muted">Nothing logged.</p>}
          </details>
        ))}
      </section>
      <section className="card">
        <h2>Weekly reflection</h2>
        <button className="primary" onClick={reflect}>Write my reflection</button>
        {reflection && (
          <div aria-live="polite">
            <p>{reflection.text}</p>
            <p className="muted">
              {reflection.mode === "live" ? "Written by a live AI model" : "Offline deterministic (no AI model used)"}
              {reflection.fallback_reason && ` · ${reflection.fallback_reason}`}
            </p>
          </div>
        )}
        {reflectError && <p role="alert">{reflectError}</p>}
      </section>
    </>
  );
}
