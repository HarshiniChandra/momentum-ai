import { useState, type FormEvent } from "react";
import { api, type Habit } from "../api";

const KINDS = ["walking", "running", "strength", "mobility", "meditation", "custom"];
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function HabitForm({ habit, onSaved }: { habit?: Habit; onSaved: () => void }) {
  const [name, setName] = useState(habit?.name ?? "Walk");
  const [kind, setKind] = useState(habit?.kind ?? "walking");
  const [days, setDays] = useState<number[]>(habit?.weekly_days ?? [0, 1, 2, 3, 4]);
  const [minimum, setMinimum] = useState(String(habit?.min_minutes ?? 10));
  const [message, setMessage] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    try {
      await api(habit ? `/habits/${habit.id}` : "/habits", habit ? "PUT" : "POST",
                { name, kind, weekly_days: days, min_minutes: Number(minimum) });
      setMessage("Saved.");
      onSaved();
    } catch (e) {
      setMessage(`Not saved: ${(e as Error).message}`);
    }
  }

  return (
    <form onSubmit={save}>
      <label>Habit name
        <input required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>Type
        <select value={kind} onChange={(e) => setKind(e.target.value)}>
          {KINDS.map((k) => <option key={k}>{k}</option>)}
        </select>
      </label>
      <fieldset>
        <legend>Days you plan to do it (others are rest)</legend>
        {DAYS.map((label, i) => (
          <label key={label} className="check">
            <input type="checkbox" checked={days.includes(i)}
                   onChange={() => setDays(days.includes(i) ? days.filter((d) => d !== i) : [...days, i])} />
            {label}
          </label>
        ))}
      </fieldset>
      <label>Smallest version that counts (minutes)
        <input type="number" min="1" max="600" required value={minimum}
               onChange={(e) => setMinimum(e.target.value)} />
      </label>
      <button className="primary">{habit ? "Save habit" : "Add habit"}</button>
      {message && <p role="status">{message}</p>}
    </form>
  );
}
