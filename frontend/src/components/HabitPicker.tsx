import { useApi, type Habit } from "../api";

export function HabitPicker({ value, onPick }: { value?: number; onPick: (id: number) => void }) {
  const { data } = useApi<Habit[]>("/habits");
  if (!Array.isArray(data) || data.length < 2) return null;
  return (
    <label>Habit
      <select value={value ?? data[0]!.id} onChange={(e) => onPick(Number(e.target.value))}>
        {data.map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
      </select>
    </label>
  );
}
