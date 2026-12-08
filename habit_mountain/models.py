"""Plain data classes (no UI, no file access)."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from .theme import TEAL


@dataclass
class Habit:
    habit_id: int
    name: str
    cadence: str
    interval_days: Optional[int] = None
    reward: int = 10
    streak: int = 0
    completed: bool = False
    completed_on: Optional[date] = None
    accent: tuple[float, float, float, float] = TEAL

    @property
    def schedule_label(self) -> str:
        if self.cadence == "Custom":
            return f"Every {self.interval_days or 1} days"
        return self.cadence

    # "1 daily streak", "1 weekly streak", "1 custom streak"
    @property
    def streak_label(self) -> str:
        return f"{self.streak} {self.cadence.lower()} streak"

    # Uses one date for both the habit card and the completion button's unlock.
    @property
    def next_check_in_on(self) -> Optional[date]:
        if not self.completed or self.completed_on is None:
            return None

        if self.cadence == "Weekly":
            days = 7
        elif self.cadence == "Custom":
            days = self.interval_days or 1
        else:
            days = 1

        return self.completed_on + timedelta(days=days)