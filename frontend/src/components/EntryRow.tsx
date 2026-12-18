import { useState } from "react";
import { api, type Entry } from "../api";

export function EntryRow({ entry, onChanged }: { entry: Entry; onChanged: () => void }) {
  const [minutes, setMinutes] = useState(String(entry.minutes));
  const [distance, setDistance] = useState(entry.distance_km?.toString() ?? "");
  const [journal, setJournal] = useState(entry.journal ?? "");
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
        <button onClick={() => run(api(`/entries/${entry.id}`, "PUT", {
          minutes: Number(minutes),
          distance_km: distance ? Number(distance) : null,
          journal: journal || null,
        }))}>
          Save
        </button>
        <button onClick={() => confirming
          ? run(api(`/entries/${entry.id}`, "DELETE")) : setConfirming(true)}>
          {confirming ? "Confirm delete" : "Delete"}
        </button>
      </div>
      <details>
        <summary>Distance and note{entry.journal ? " (has a note)" : ""}</summary>
        <label>Distance (km)
          <input type="number" min="0" max="500" step="0.1" value={distance}
                 onChange={(e) => setDistance(e.target.value)} />
        </label>
        <label>Private note
          <textarea maxLength={2000} value={journal} onChange={(e) => setJournal(e.target.value)} />
        </label>
      </details>
      {error && <p role="alert">{error}</p>}
    </li>
  );
}
