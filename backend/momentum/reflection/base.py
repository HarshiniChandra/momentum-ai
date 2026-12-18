from dataclasses import dataclass
from typing import Literal, Protocol

from momentum.domain.models import WeeklySummary

Mode = Literal["offline-deterministic", "live"]


@dataclass(frozen=True)
class Reflection:
    text: str
    mode: Mode
    fallback_reason: str | None = None


class ReflectionProvider(Protocol):
    def reflect(self, summary: WeeklySummary) -> Reflection: ...
