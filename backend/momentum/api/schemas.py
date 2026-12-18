from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

Kind = Literal["walking", "running", "strength", "mobility", "meditation", "custom"]


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    tz: str = Field(min_length=1, max_length=60)
    ai_opt_in: bool = False


class HabitIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    kind: Kind
    weekly_days: set[int] = Field(max_length=7)
    min_minutes: int = Field(ge=1, le=600)


class EntryEdit(BaseModel):
    minutes: int = Field(ge=1, le=1440)
    distance_km: float | None = Field(default=None, ge=0, le=500)
    journal: str | None = Field(default=None, max_length=2000)


class EntryIn(EntryEdit):
    habit_id: int
    request_id: str = Field(min_length=4, max_length=64)
    started_at: AwareDatetime | None = None


class RestIn(BaseModel):
    on: bool


class ReflectionIn(BaseModel):
    week_start: date | None = None
    habit_id: int | None = None


class ResetIn(BaseModel):
    confirm: Literal["DELETE"]
