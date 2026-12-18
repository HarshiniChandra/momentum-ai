import { useState } from "react";
import { api, useApi, type Habit, type Profile } from "../api";
import { HabitForm } from "../components/HabitForm";
import { Loading } from "../components/Loading";

export function Settings({ onReset }: { onReset: () => void }) {
  const habits = useApi<Habit[]>("/habits");
  const profile = useApi<Profile>("/profile");
  const [confirm, setConfirm] = useState("");
  if (!habits.data || !profile.data) {
    return <Loading error={habits.error ?? profile.error}
                    retry={() => { void habits.reload(); void profile.reload(); }} />;
  }
  const setOptIn = (ai_opt_in: boolean) =>
    api("/profile", "PUT", { ...profile.data, ai_opt_in }).then(profile.reload);

  return (
    <>
      <h1>Settings</h1>
      {habits.data.map((h) => (
        <section className="card" key={h.id}><HabitForm habit={h} onSaved={habits.reload} /></section>
      ))}
      <details className="card">
        <summary>Add another habit</summary>
        <HabitForm onSaved={habits.reload} />
      </details>
      <section className="card">
        <h2>Privacy</h2>
        <label className="check">
          <input type="checkbox" checked={profile.data.ai_opt_in}
                 onChange={(e) => setOptIn(e.target.checked)} />
          Let an AI model write reflections. Only weekly totals are sent, never your journal.
        </label>
        <p><a href="/api/export">Export my data (JSON, includes journal)</a></p>
      </section>
      <section className="card">
        <h2>Delete demo data</h2>
        <label>Type DELETE to confirm
          <input value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        </label>
        <button disabled={confirm !== "DELETE"}
                onClick={() => api("/demo/reset", "POST", { confirm }).then(onReset)}>
          Delete everything
        </button>
      </section>
    </>
  );
}
