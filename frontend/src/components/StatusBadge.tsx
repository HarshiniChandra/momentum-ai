import type { Status } from "../api";

export const STATUS: Record<Status, { label: string; mark: string }> = {
  completed: { label: "Completed", mark: "✓" },
  partial: { label: "Partial", mark: "◐" },
  planned_rest: { label: "Rest day", mark: "☾" },
  missed: { label: "Missed", mark: "○" },
  upcoming: { label: "Upcoming", mark: "·" },
};

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className={`badge ${status}`}>
      <span aria-hidden="true">{STATUS[status].mark} </span>
      {STATUS[status].label}
    </span>
  );
}
