import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EntryRow } from "./components/EntryRow";
import { StatusBadge } from "./components/StatusBadge";
import { Calendar } from "./pages/Calendar";
import { Onboarding } from "./pages/Onboarding";
import { Today } from "./pages/Today";
import { Weekly } from "./pages/Weekly";

const habit = { id: 1, name: "Walk", kind: "walking", weekly_days: [0, 1], min_minutes: 10 };
const todayBody = {
  date: "2026-12-10", resting: false, demo_clock: true,
  habits: [{
    habit, minutes: 0, status: "upcoming", streak: 0, entries: [],
    comeback: { missed_date: "2026-12-09", missed_count: 1, message: "One missed day is just one day." },
  }],
};
const ok = (body: unknown) => Promise.resolve(new Response(JSON.stringify(body)));

describe("Today", () => {
  it("shows the comeback suggestion", async () => {
    vi.stubGlobal("fetch", vi.fn(() => ok(todayBody)));
    render(<Today />);
    expect(screen.getByRole("status").textContent).toContain("Loading");
    expect(await screen.findByText("One missed day is just one day.")).toBeTruthy();
  });

  it("shows an empty state", async () => {
    vi.stubGlobal("fetch", vi.fn(() => ok({ ...todayBody, habits: [] })));
    render(<Today />);
    expect(await screen.findByText(/No habits yet/)).toBeTruthy();
  });

  it("offers retry after an error", async () => {
    const fetch = vi.fn()
      .mockRejectedValueOnce(new Error("offline"))
      .mockImplementation(() => ok(todayBody));
    vi.stubGlobal("fetch", fetch);
    render(<Today />);
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByText("One missed day is just one day.")).toBeTruthy();
  });

  it("reuses the request ID when a failed log is retried", async () => {
    const bodies: string[] = [];
    let fail = true;
    vi.stubGlobal("fetch", vi.fn((_url: string, init?: RequestInit) => {
      if (init?.method !== "POST") return ok(todayBody);
      bodies.push(String(init.body));
      if (fail) { fail = false; return Promise.reject(new Error("offline")); }
      return ok({});
    }));
    render(<Today />);
    const button = await screen.findByRole("button", { name: "Log Walk" });
    fireEvent.click(button);
    await screen.findByRole("alert");
    fireEvent.click(button);
    await vi.waitFor(() => expect(bodies).toHaveLength(2));
    expect(JSON.parse(bodies[0]!).request_id).toBe(JSON.parse(bodies[1]!).request_id);
  });
});

it("labels status in words, not color alone", () => {
  render(<StatusBadge status="planned_rest" />);
  expect(screen.getByText("Rest day")).toBeTruthy();
});

it("offers the calendar as a text list", async () => {
  vi.stubGlobal("fetch", vi.fn(() => ok({
    habit, days: [{ day: "2026-12-09", minutes: 0, status: "missed" }],
    text_equivalent: ["Wednesday, December 9: missed"],
  })));
  render(<Calendar month="2026-12" />);
  expect(await screen.findByText("Wednesday, December 9: missed")).toBeTruthy();
});

it("lets you pick which habit the week shows", async () => {
  const run = { ...habit, id: 2, name: "Run" };
  const urls: string[] = [];
  vi.stubGlobal("fetch", vi.fn((url: string) => {
    urls.push(url);
    if (url === "/api/habits") return ok([habit, run]);
    return ok({ habit, entries: [], summary: {
      scheduled: 0, completed: 0, pct: null, total_minutes: 0, rest_days: 0,
      days: [{ day: "2026-12-07", status: "upcoming", minutes: 0 }],
    } });
  }));
  render(<Weekly />);
  fireEvent.change(await screen.findByLabelText("Habit"), { target: { value: "2" } });
  await vi.waitFor(() => expect(urls).toContain("/api/weekly?habit_id=2"));
});

it("edits distance and note along with minutes", async () => {
  const bodies: unknown[] = [];
  vi.stubGlobal("fetch", vi.fn((_u: string, init?: RequestInit) => {
    bodies.push(JSON.parse(String(init?.body)));
    return ok({});
  }));
  const entry = { id: 3, habit_id: 1, minutes: 10, distance_km: null, journal: null, local_date: "2026-12-07" };
  render(<ul><EntryRow entry={entry} onChanged={() => {}} /></ul>);
  fireEvent.change(screen.getByLabelText("Distance (km)"), { target: { value: "1.5" } });
  fireEvent.change(screen.getByLabelText("Private note"), { target: { value: "nice" } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(bodies).toEqual([{ minutes: 10, distance_km: 1.5, journal: "nice" }]);
});

it("asks for the profile again if it disappears after onboarding mounted", () => {
  const view = render(<Onboarding hasProfile onDone={() => {}} onProfileSaved={() => {}} />);
  view.rerender(<Onboarding hasProfile={false} onDone={() => {}} onProfileSaved={() => {}} />);
  expect(screen.getByLabelText("Your first name")).toBeTruthy();
});
