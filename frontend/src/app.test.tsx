import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { StatusBadge } from "./components/StatusBadge";
import { Calendar } from "./pages/Calendar";
import { Today } from "./pages/Today";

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
