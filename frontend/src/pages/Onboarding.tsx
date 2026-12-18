import { useState, type FormEvent } from "react";
import { api } from "../api";
import { HabitForm } from "../components/HabitForm";

interface Props { hasProfile: boolean; onProfileSaved: () => void; onDone: () => void }

// The step comes from the server's data, never from a copy taken at mount.
export function Onboarding({ hasProfile, onProfileSaved, onDone }: Props) {
  const [name, setName] = useState("");
  const [tz, setTz] = useState(Intl.DateTimeFormat().resolvedOptions().timeZone);
  const [error, setError] = useState("");

  async function save(event: FormEvent) {
    event.preventDefault();
    try {
      await api("/profile", "PUT", { name, tz });
      onProfileSaved();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <>
      <h1>Never miss two days</h1>
      <p>Life gets busy. One missed day is fine. Momentum helps you come back.</p>
      <section className="card">
        {hasProfile ? <HabitForm onSaved={onDone} /> : (
          <form onSubmit={save}>
            <label>Your first name
              <input required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} />
            </label>
            <label>Time zone
              <input required value={tz} onChange={(e) => setTz(e.target.value)} />
            </label>
            <button className="primary">Continue</button>
            {error && <p role="alert">{error}</p>}
          </form>
        )}
      </section>
    </>
  );
}
