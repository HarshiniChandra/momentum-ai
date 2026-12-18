import { useCallback, useEffect, useState } from "react";

export type Status = "partial" | "completed" | "planned_rest" | "missed" | "upcoming";
export interface Habit { id: number; name: string; kind: string; weekly_days: number[]; min_minutes: number }
export interface Entry {
  id: number; habit_id: number; minutes: number; distance_km: number | null;
  local_date: string; journal: string | null;
}
export interface Comeback { missed_date: string; missed_count: number; message: string }
export interface TodayData {
  date: string; resting: boolean; demo_clock: boolean;
  habits: { habit: Habit; minutes: number; status: Status; streak: number;
            comeback: Comeback | null; entries: Entry[] }[];
}
export interface Day { day: string; status: Status; minutes: number; target?: number }
export interface WeeklyData {
  habit: Habit; entries: Entry[];
  summary: { scheduled: number; completed: number; pct: number | null; total_minutes: number;
             rest_days: number; days: Day[] };
}
export interface CalendarData { habit: Habit; days: Day[]; text_equivalent: string[] }
export interface Profile { name: string; tz: string; ai_opt_in: boolean }
export interface Reflection { text: string; mode: string; fallback_reason: string | null }

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body === undefined ? undefined : { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const detail = await response.json().then((j) => j.detail, () => null);
    throw new Error(typeof detail === "string" ? detail : "Please check the values and try again.");
  }
  return (response.status === 204 ? null : await response.json()) as T;
}

export function useApi<T>(path: string) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<string>();
  const reload = useCallback(() => {
    setError(undefined);
    return api<T>(path).then(setData, (e: Error) => setError(e.message));
  }, [path]);
  useEffect(() => { setData(undefined); void reload(); }, [reload]);
  return { data, error, reload };
}
