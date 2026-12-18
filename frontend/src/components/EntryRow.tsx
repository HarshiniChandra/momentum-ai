import { useState } from "react";
import { api, type Entry } from "../api";

export function EntryRow({ entry, onChanged }: { entry: Entry; onChanged: () => void }) {
  const [minutes, setMinutes] = useState(String(entry.minutes));
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const run = (work: Promise<unknown>) =>
    work.then(onChanged, (e: Error) => setError(e.message));

  return (
    <li>
      <div className="row">
        <label>Minutes for entry on {entry.local_date}
          <input type="number" min="1" max="1440" value={minutes}
                 onChange={(e) => setMinutes(e.target.value)} />
        </label>
        <button onClick={() => run(api(`/entries/${entry.id}`, "PUT", { minutes: Number(minutes) }))}>
          Save
        </button>
        <button onClick={() => confirming
          ? run(api(`/entries/${entry.id}`, "DELETE")) : setConfirming(true)}>
          {confirming ? "Confirm delete" : "Delete"}
        </button>
      </div>
      {entry.distance_km != null && <p>{entry.distance_km} km</p>}
      {entry.journal && <p className="journal">“{entry.journal}”</p>}
      {error && <p role="alert">{error}</p>}
    </li>
  );
}
