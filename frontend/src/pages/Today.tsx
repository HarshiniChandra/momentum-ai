import { api, useApi, type TodayData } from "../api";
import { EntryRow } from "../components/EntryRow";
import { Loading } from "../components/Loading";
import { ProgressRing } from "../components/ProgressRing";
import { QuickLog } from "../components/QuickLog";
import { StatusBadge } from "../components/StatusBadge";

export function Today() {
  const { data, error, reload } = useApi<TodayData>("/today");
  if (!data) return <Loading error={error} retry={reload} />;
  const toggleRest = () =>
    api(`/rest-days/${data.date}`, "PUT", { on: !data.resting }).then(reload);

  return (
    <>
      <h1>Today</h1>
      <p className="muted">{data.date}{data.demo_clock && " · demo clock, frozen"}</p>
      {data.habits.length === 0 && <p className="card">No habits yet. Add one in Settings.</p>}
      {data.habits.map(({ habit, minutes, status, streak, comeback, entries }) => (
        <section className="card" key={habit.id} aria-label={habit.name}>
          <div className="row spread">
            <div>
              <h2>{habit.name}</h2>
              <StatusBadge status={status} />
              <p className="muted">Goal: {habit.min_minutes} minutes · Streak: {streak}</p>
            </div>
            <ProgressRing value={minutes} target={habit.min_minutes} />
          </div>
          {comeback && (
            <aside className="comeback">
              <strong>Never miss two days</strong>
              <p>{comeback.message}</p>
            </aside>
          )}
          <QuickLog habit={habit} onSaved={reload} />
          {entries.length > 0 && (
            <ul>{entries.map((e) => <EntryRow key={e.id} entry={e} onChanged={reload} />)}</ul>
          )}
        </section>
      ))}
      {data.habits.length > 0 && (
        <button onClick={toggleRest}>
          {data.resting ? "Undo rest day" : "Make today a rest day"}
        </button>
      )}
    </>
  );
}
