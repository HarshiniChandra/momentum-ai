import { useState, type FormEvent } from "react";
import { api, type Habit } from "../api";

export function QuickLog({ habit, onSaved }: { habit: Habit; onSaved: () => void }) {
  const [minutes, setMinutes] = useState("5");
  const [distance, setDistance] = useState("");
  const [journal, setJournal] = useState("");
  // Kept until a save succeeds, so a retry can't create a duplicate.
  const [requestId, setRequestId] = useState(() => crypto.randomUUID());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/entries", "POST", {
        habit_id: habit.id, minutes: Number(minutes), request_id: requestId,
        distance_km: distance ? Number(distance) : null, journal: journal || null,
      });
      setRequestId(crypto.randomUUID());
      setJournal("");
      setDistance("");
      onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const distanceKind = habit.kind === "walking" || habit.kind === "running";
  return (
    <form onSubmit={save}>
      <div className="row">
        <label>Minutes
          <input type="number" min="1" max="1440" required value={minutes}
                 onChange={(e) => setMinutes(e.target.value)} />
        </label>
        <button className="primary" disabled={busy}>Log {habit.name}</button>
      </div>
      <details>
        <summary>Add distance or a private note</summary>
        {distanceKind && (
          <label>Distance (km)
            <input type="number" min="0" max="500" step="0.1" value={distance}
                   onChange={(e) => setDistance(e.target.value)} />
          </label>
        )}
        <label>Journal (stays on this device, never sent to AI)
          <textarea maxLength={2000} value={journal} onChange={(e) => setJournal(e.target.value)} />
        </label>
      </details>
      {error && <p role="alert">Not saved: {error}. Press the button to retry.</p>}
    </form>
  );
}
