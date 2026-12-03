"""Reading and writing habits.json and coins.json. Never imports anything from ui/."""

import json
from datetime import date
from typing import Optional

from . import config
from .models import Habit
from .theme import GOLD, TEAL, color


class HabitRepository:
    """Local JSON-backed habit data layer."""

    HABITS_FILE = config.HABITS_FILE

    def __init__(self) -> None:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.coins = self.load_coins()
        self.habits = self.load_habits()
        self._next_id = max((habit.habit_id for habit in self.habits), default=0) + 1
        self._reset_expired_completions()

    @property
    def completed_today(self) -> int:
        self._reset_expired_completions()
        return sum(habit.completed for habit in self.habits)

    def _reset_expired_completions(self) -> None:
        """Re-enable habits when their next check-in date arrives."""
        today = date.today()
        changed = False

        for habit in self.habits:
            if not habit.completed:
                continue

            # Uses the date shown on the card to decide when to re-enable the habit.
            next_check_in = habit.next_check_in_on
            if next_check_in is None:
                habit.completed_on = today
                changed = True
            elif today >= next_check_in:
                habit.completed = False
                habit.completed_on = None
                changed = True

        if changed:
            self.save_habits()

    def toggle(self, habit_id: int) -> None:
        # The original right-side button updates the streak/reward and marks
        # the habit complete for its current schedule period.
        self._reset_expired_completions()
        for habit in self.habits:
            if habit.habit_id != habit_id:
                continue
            if habit.completed:
                return
            self.coins += habit.reward
            self.save_coins(self.coins)
            habit.completed = True
            habit.completed_on = date.today()
            habit.streak += 1
            self.save_habits()
            return

    def add(self, name: str, cadence: str, interval_days: Optional[int]) -> None:
        self.habits.append(
            Habit(
                self._next_id,
                name.strip(),
                cadence,
                interval_days=interval_days if cadence == "Custom" else None,
                accent=TEAL,
            )
        )
        self._next_id += 1
        self.save_habits()

    def delete(self, habit_id: int) -> None:
        """Remove a habit for good. Coins already earned from it are kept."""
        self.habits = [habit for habit in self.habits if habit.habit_id != habit_id]
        self.save_habits()

    def save_habits(self) -> None:
        data = [
            {
                "habit_id": habit.habit_id,
                "name": habit.name,
                "cadence": habit.cadence,
                "interval_days": habit.interval_days,
                "reward": habit.reward,
                "streak": habit.streak,
                "completed": habit.completed,
                "completed_on": habit.completed_on.isoformat() if habit.completed_on else None,
                "accent": list(habit.accent),
            }
            for habit in self.habits
        ]
        self.HABITS_FILE.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def load_habits(self) -> list[Habit]:
        try:
            text = self.HABITS_FILE.read_text(encoding="utf-8")
            if not text.strip():  # an emptied file means "no habits", not an error
                return []
            data = json.loads(text)
            habits = [
                Habit(
                    habit_id=int(item["habit_id"]),
                    name=str(item["name"]),
                    cadence=str(item["cadence"]),
                    interval_days=item.get("interval_days"),
                    reward=int(item.get("reward", 10)),
                    streak=int(item.get("streak", 0)),
                    completed=bool(item.get("completed", False)),
                    completed_on=date.fromisoformat(item["completed_on"]) if item.get("completed_on") else None,
                    accent=tuple(item.get("accent", TEAL)),
                )
                for item in data
            ]
            return habits
        except FileNotFoundError:
            if not config.SEED_SAMPLE_HABITS:
                self.habits = []
                self.save_habits()
                return []
            habits = [
                Habit(1, "Drink water", "Daily", reward=12, streak=4, completed=True, completed_on=date.today(), accent=color("#59C6DE")),
                Habit(2, "Read 20 pages", "Daily", reward=15, streak=3, accent=GOLD),
                Habit(3, "Morning run", "Weekly", reward=25, streak=8, accent=color("#CB7FEC")),
            ]
            self.habits = habits
            self.save_habits()
            return habits


    def save_coins(self, amount, filename=config.COINS_FILE):
        with open(filename, "w") as f:
            json.dump({"coins": amount}, f)


    def load_coins(self, filename=config.COINS_FILE):
        try:
            with open(filename, "r") as f:
                text = f.read()
            if not text.strip():  # an emptied file means "no coins yet", not an error
                return 0
            return json.loads(text).get("coins", 0)
        except FileNotFoundError:
            return 0
