"""One row in the habit list."""

from typing import Callable

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

from ..config import MOUNTAIN_LOGO
from ..models import Habit
from ..theme import MIST, SNOW, color
from .common import Card, DeleteButton, RoundedButton


class HabitCard(Card):
    def __init__(self, habit: Habit, on_toggle: Callable[[int], None], on_delete: Callable[[int], None], **kwargs):
        # Completed habits are rebuilt with reduced opacity after the button is
        # pressed, making the corresponding row look greyed out.
        super().__init__(
            orientation="horizontal",
            padding=(dp(14), dp(11)),
            spacing=dp(12),
            opacity=0.56 if habit.completed else 1.0,
            **kwargs,
        )

        # Let the habit text expand so the completion control stays at the
        # far right of the row.
        copy = BoxLayout(
            orientation="vertical",
            spacing=dp(1),
            size_hint_x=1,
        )
        copy.add_widget(Label(text=habit.name, color=SNOW, font_size=sp(16), bold=True, halign="center"))
        copy.add_widget(Label(text=f"{habit.schedule_label}  ·  {habit.streak} day streak", color=habit.accent, font_size=sp(12), halign="center"))
        
        # Shows whether the habit is ready or when its next check-in opens.
        next_check_in = habit.next_check_in_on
        status = "Ready to check in"
        if next_check_in is not None:
            status = f"Next Check-In: {next_check_in:%b} {next_check_in.day}, {next_check_in.year}"
        copy.add_widget(Label(text=status, color=MIST, font_size=sp(11)))

        # Delete button on the left, the same width as the completion button on the right,
        # so the habit text stays centred in the middle of the card.
        delete_container = FloatLayout(size_hint=(None, 1), width=dp(38))
        delete = DeleteButton(size_hint=(None, None), size=(dp(38), dp(38)), pos_hint={"center_x": 0.5, "center_y": 0.5})
        delete.bind(on_release=lambda *_: on_delete(habit.habit_id))
        delete_container.add_widget(delete)
        self.add_widget(delete_container)
        self.add_widget(copy)

        # Keep the completion button on the far right and centered vertically
        # within the habit row.
        check_container = FloatLayout(
            size_hint=(None, 1),
            width=dp(38),
        )
        check = RoundedButton(
            text="",
            fill=color("#56616B") if habit.completed else color("#2A3A4A"),
            color=MIST if habit.completed else SNOW,
            disabled=habit.completed,
            size_hint=(None, None),
            size=(dp(38), dp(38)),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        check.bind(on_release=lambda *_: on_toggle(habit.habit_id))
        check_container.add_widget(check)
        check_container.add_widget(Image(source=MOUNTAIN_LOGO, size_hint=(None, None), size=(dp(24), dp(24)), pos_hint={"center_x": 0.5, "center_y": 0.5}, fit_mode="contain"))
        self.add_widget(check_container)
