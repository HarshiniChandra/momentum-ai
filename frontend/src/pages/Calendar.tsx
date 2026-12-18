import { useState } from "react";
import { useApi, type CalendarData } from "../api";
import { HabitPicker } from "../components/HabitPicker";
import { Loading } from "../components/Loading";
import { STATUS } from "../components/StatusBadge";

function shift(month: string, by: number): string {
  const [y, m] = month.split("-").map(Number) as [number, number];
  return new Date(Date.UTC(y, m - 1 + by, 1)).toISOString().slice(0, 7);
}

export function Calendar({ month: initial }: { month: string }) {
  const [month, setMonth] = useState(initial);
  const [habitId, setHabitId] = useState<number>();
  const { data, error, reload } = useApi<CalendarData>(
    `/calendar?month=${month}${habitId ? `&habit_id=${habitId}` : ""}`);

  return (
    <>
      <h1>Calendar</h1>
      <HabitPicker value={habitId} onPick={setHabitId} />
      <div className="row spread">
        <button onClick={() => setMonth(shift(month, -1))} aria-label="Previous month">←</button>
        <h2>{new Date(`${month}-01T00:00:00Z`).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" })}</h2>
        <button onClick={() => setMonth(shift(month, 1))} aria-label="Next month">→</button>
      </div>
      {!data ? <Loading error={error} retry={reload} /> : (
        <section className="card">
          <p>{data.habit.name}</p>
          <div className="month" aria-hidden="true">
            {["M", "T", "W", "T", "F", "S", "S"].map((d, i) => <b key={i}>{d}</b>)}
            {data.days.map((d, i) => (
              <span key={d.day} className={`cell ${d.status}`}
                    style={i === 0 ? { gridColumnStart: ((new Date(d.day).getUTCDay() + 6) % 7) + 1 } : undefined}>
                {Number(d.day.slice(8))}
                <small>{STATUS[d.status].mark}</small>
              </span>
            ))}
          </div>
          <p className="muted">
            {Object.values(STATUS).map((s) => `${s.mark} ${s.label}`).join("   ")}
          </p>
          <details>
            <summary>Read as a list</summary>
            <ul>{data.text_equivalent.map((line) => <li key={line}>{line}</li>)}</ul>
          </details>
        </section>
      )}
    </>
  );
}
