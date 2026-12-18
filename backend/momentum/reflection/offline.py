from momentum.domain.models import Status, WeeklySummary
from momentum.reflection.base import Reflection


class OfflineProvider:
    """Template text built from the numbers. No model, no network."""

    def reflect(self, summary: WeeklySummary) -> Reflection:
        parts = [self._headline(summary)]
        missed_before = False
        for d in summary.days:
            if d.status is Status.MISSED:
                missed_before = True
            elif missed_before and d.minutes:
                parts.append(
                    f"After a missed day you came back on {d.day:%A}. That return is the habit."
                )
                break
        partial = sum(d.status is Status.PARTIAL for d in summary.days)
        if partial:
            parts.append(f"Smaller efforts counted too: {partial} day(s) of partial activity.")
        return Reflection(" ".join(parts), "offline-deterministic")

    @staticmethod
    def _headline(s: WeeklySummary) -> str:
        if not s.scheduled:
            return f"No planned days to count yet. {s.total_minutes} minutes logged."
        return (
            f"You completed {s.completed} of {s.scheduled} planned days, "
            f"{s.total_minutes} minutes in total."
        )
