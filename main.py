"""Habit Mountain - a small, local-first Kivy Android app."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Optional
from pathlib import Path

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Mesh, Rectangle, RoundedRectangle, ScissorPop, ScissorPush, Triangle
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
import json
import math


Window.clearcolor = (0.055, 0.094, 0.141, 1)


def color(hex_value: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    value = hex_value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) / 255 for index in (0, 2, 4)) + (alpha,)




INK = color("#0E1824")
INK_SOFT = color("#172536")
SNOW = color("#F7F5EF")
MIST = color("#A8B7C6")
TEAL = color("#55C6A9")
GOLD = color("#F1B45B")
SKY = color("#233A4B")
# Size of the "H A B I T   M O U N T A I N" title at the top of the screen.
TITLE_FONT_SIZE = sp(16)
# Labels shown at the top of the mountain card, by how high the climber is:
# (small gold caption, big title). Zone 0 = base camp, 1 = on the trail, 2 = summit.
ZONES = [
    ("BASE CAMP", "Habit Summit"),
    ("MOUNTAIN TRAIL", "Habit Path"),
    ("MOUNTAIN PEAK", "Habit Peak"),
]
BASE_CAMP_UNTIL = 0.05   # climber at or below this fraction of the trail is still at base camp
PEAK_FROM = 0.999        # climber at or above this fraction has reached the peak
# Colour of the frame around the mountain scene (darker = scene stands out more).
MOUNTAIN_FRAME = color("#0C1621")
# On the very first run (no habits.json yet), add the three sample habits?
# Set to False to start with an empty list, which is handy for testing.
SEED_SAMPLE_HABITS = True
MOUNTAIN_LOGO = str(Path(__file__).with_name("habit_mountain.png"))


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


class HabitRepository:
    """Local JSON-backed habit data layer."""

    HABITS_FILE = Path(__file__).with_name("habits.json")

    def __init__(self) -> None:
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
            if not SEED_SAMPLE_HABITS:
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


    def save_coins(self, amount, filename="coins.json"):
        with open(filename, "w") as f:
            json.dump({"coins": amount}, f)


    def load_coins(self, filename="coins.json"):
        try:
            with open(filename, "r") as f:
                text = f.read()
            if not text.strip():  # an emptied file means "no coins yet", not an error
                return 0
            return json.loads(text).get("coins", 0)
        except FileNotFoundError:
            return 0


class Card(BoxLayout):
    background = ListProperty(INK_SOFT)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._background_color = Color(*self.background)
            self._background = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)] * 4)
        self.bind(pos=self._sync_background, size=self._sync_background, background=self._sync_background)

    def _sync_background(self, *_args):
        self._background.pos = self.pos
        self._background.size = self.size
        self._background_color.rgba = self.background


class RoundedButton(Button):
    fill = ListProperty(TEAL)
    pressed_fill = ListProperty(color("#3FA188"))

    def __init__(self, **kwargs):
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("color", INK)
        kwargs.setdefault("font_size", sp(14))
        super().__init__(**kwargs)
        with self.canvas.before:
            self._fill_color = Color(*self.fill)
            self._fill = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)] * 4)
        self.bind(pos=self._sync_fill, size=self._sync_fill, state=self._sync_fill, fill=self._sync_fill)

    def _sync_fill(self, *_args):
        self._fill.pos = self.pos
        self._fill.size = self.size
        self._fill_color.rgba = self.pressed_fill if self.state == "down" else self.fill


class DeleteButton(RoundedButton):
    """Round-cornered button with an X drawn on it (drawn, so it needs no font glyph)."""

    def __init__(self, **kwargs):
        kwargs.setdefault("fill", color("#2A3A4A"))
        kwargs.setdefault("pressed_fill", color("#7A3B3B"))
        super().__init__(**kwargs)
        with self.canvas.after:
            Color(*MIST)
            self._stroke_a = Line(points=[0, 0, 0, 0], width=dp(1.8), cap="round")
            self._stroke_b = Line(points=[0, 0, 0, 0], width=dp(1.8), cap="round")
        self.bind(pos=self._sync_icon, size=self._sync_icon)
        self._sync_icon()

    def _sync_icon(self, *_args):
        cx, cy, r = self.x + self.width / 2, self.y + self.height / 2, dp(6)
        self._stroke_a.points = [cx - r, cy - r, cx + r, cy + r]
        self._stroke_b.points = [cx - r, cy + r, cx + r, cy - r]


class CoinIcon(Widget):
    """A small gold coin drawn with shapes, so it never depends on a font having the glyph."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *_args):
        self.canvas.clear()
        diameter = min(self.width, self.height)
        cx, cy = self.x + self.width / 2, self.y + self.height / 2
        with self.canvas:
            Color(*GOLD)
            Ellipse(pos=(cx - diameter / 2, cy - diameter / 2), size=(diameter, diameter))
            Color(*color("#C98A2B"))
            Line(circle=(cx, cy, diameter * 0.32), width=dp(1.2))


class MountainPanel(Widget):
    """A camera that follows the climber up one tall mountain.

    `progress` (0-1) is the real value; `shown` eases toward it so each completed
    habit animates the climber further up the trail. At 1.0 the climber is on the summit.
    """
    progress = NumericProperty(0.0)
    shown = NumericProperty(0.0)

    WORLD_SCALE = 3.0     # the mountain is this many panel-heights tall
    CAMERA_FOCUS = 0.35   # how far up the panel the climber sits while the camera follows

    # (colour, parallax speed, ridge profile). A profile is (x fraction, height fraction of the world).
    LAYERS = [
        ("#263F4E", 0.35, [(0, .14), (.20, .24), (.38, .30), (.60, .22), (.80, .28), (1, .18)]),
        ("#1C3241", 0.65, [(0, .22), (.18, .34), (.35, .26), (.62, .42), (.85, .30), (1, .24)]),
        ("#122733", 1.00, [(0, .10), (.15, .25), (.30, .50), (.42, .68), (.55, .85), (.66, .66), (.80, .42), (.92, .22), (1, .14)]),
    ]
    # Switchbacks up the front ridge, base camp first, summit last (same coordinates as the profiles).
    TRAIL = [(.20, .06), (.55, .14), (.30, .24), (.62, .34), (.42, .46), (.60, .56), (.52, .68), (.55, .82)]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.redraw, size=self.redraw, shown=self.redraw)
        self.bind(progress=self._animate_to_progress)

    def _animate_to_progress(self, _instance, value):
        Animation.cancel_all(self, "shown")
        Animation(shown=min(1.0, max(0.0, value)), duration=0.9, t="out_cubic").start(self)

    @staticmethod
    def _walked(points, t):
        """The trail points up to fraction t of its length, ending exactly at the climber."""
        lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
        remaining = t * sum(lengths)
        walked = [points[0]]
        for (a, b), seg in zip(zip(points, points[1:]), lengths):
            if remaining >= seg:
                walked.append(b)
                remaining -= seg
            else:
                f = remaining / seg if seg else 0
                walked.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
                break
        return walked

    def redraw(self, *_args):
        self.canvas.clear()
        x, y, width, height = self.x, self.y, self.width, self.height
        if width <= 0 or height <= 0:
            return
        t = min(1.0, max(0.0, self.shown))
        world_h = height * self.WORLD_SCALE

        trail = [(x + width * fx, y + world_h * fy) for fx, fy in self.TRAIL]
        walked = self._walked(trail, t)
        # Camera follows the climber, but never scrolls past the bottom or the top of the mountain.
        camera = min(max(walked[-1][1] - y - height * self.CAMERA_FOCUS, 0), world_h - height)

        def flat(points):
            return [c for px, py in points for c in (px, py - camera)]

        sun = dp(44)
        with self.canvas:
            ScissorPush(x=int(x), y=int(y), width=int(width), height=int(height))
            Color(*SKY)
            Rectangle(pos=(x, y), size=(width, height))
            # The sun stays put in the sky, so it is hidden behind the mountain until you climb above it.
            Color(*color("#F1B45B", 0.18))
            Ellipse(pos=(x + width * 0.78 - sun / 2, y + height - sun - dp(10)), size=(sun, sun))

            for hex_color, parallax, profile in self.LAYERS:
                Color(*color(hex_color))
                self._ridge_mesh(x, y, width, world_h, camera * parallax, profile)

            Color(*color("#F1B45B", 0.28))
            Line(points=flat(trail), width=dp(1.6), dash_length=dp(6), dash_offset=dp(5))
            if len(walked) > 1:
                Color(*color("#F1B45B", 0.9))
                Line(points=flat(walked), width=dp(2.6), joint="round", cap="round")

            marker_x, marker_y = walked[-1][0], walked[-1][1] - camera
            if t >= 0.999:  # summit flag
                Color(*SNOW)
                Line(points=[marker_x, marker_y + dp(8), marker_x, marker_y + dp(34)], width=dp(1.6))
                Color(*GOLD)
                Triangle(points=[marker_x, marker_y + dp(34), marker_x, marker_y + dp(22), marker_x + dp(16), marker_y + dp(28)])
            Color(*TEAL)
            Ellipse(pos=(marker_x - dp(9), marker_y - dp(9)), size=(dp(18), dp(18)))
            Color(*SNOW)
            Ellipse(pos=(marker_x - dp(4), marker_y - dp(4)), size=(dp(8), dp(8)))
            ScissorPop()

    @staticmethod
    def _ridge_mesh(x, y, width, world_h, offset, profile):
        """Fill from the panel bottom up to a ridge line, as vertical strips."""
        vertices = []
        for fx, fy in profile:
            px = x + width * fx
            vertices.extend((px, y - dp(2), 0, 0))
            vertices.extend((px, y + world_h * fy - offset, 0, 0))
        return Mesh(vertices=vertices, indices=list(range(len(vertices) // 4)), mode="triangle_strip")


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
            status = f"Next check-in {next_check_in:%b} {next_check_in.day}, {next_check_in.year}"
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


class AddHabitPopup(Popup):
    def __init__(self, on_add: Callable[[str, str, Optional[int]], None], **kwargs):
        super().__init__(title="New habit", size_hint=(0.92, 0.66), separator_color=TEAL, **kwargs)
        self.on_add_callback = on_add
        content = BoxLayout(orientation="vertical", padding=dp(18), spacing=dp(12))
        content.add_widget(Label(text="Add a step to your trail.", color=MIST, font_size=sp(13), size_hint_y=None, height=dp(24)))
        self.name_input = TextInput(hint_text="Habit name", multiline=False, size_hint_y=None, height=dp(48), padding=(dp(12), dp(12)))
        content.add_widget(self.name_input)
        self.cadence_spinner = Spinner(text="Daily", values=("Daily", "Weekly", "Custom"), size_hint_y=None, height=dp(48))
        self.cadence_spinner.bind(text=self._cadence_changed)
        content.add_widget(self.cadence_spinner)
        self.interval_input = TextInput(hint_text="Repeat every (days)", input_filter="int", multiline=False, size_hint_y=None, height=dp(48), opacity=0, disabled=True)
        content.add_widget(self.interval_input)

        buttons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        cancel = RoundedButton(text="Cancel", fill=color("#2A3A4A"), color=SNOW)
        cancel.bind(on_release=self.dismiss)
        add = RoundedButton(text="Add to trail", fill=TEAL, color=INK)
        add.bind(on_release=self._submit)
        buttons.add_widget(cancel)
        buttons.add_widget(add)
        content.add_widget(buttons)
        self.content = content

    def _cadence_changed(self, _spinner, value):
        is_custom = value == "Custom"
        self.interval_input.opacity = 1 if is_custom else 0
        self.interval_input.disabled = not is_custom

    def _submit(self, *_args):
        name = self.name_input.text.strip()
        cadence = self.cadence_spinner.text
        interval = int(self.interval_input.text) if self.interval_input.text else 2
        if name and (cadence != "Custom" or interval > 0):
            self.on_add_callback(name, cadence, interval if cadence == "Custom" else None)
            self.dismiss()


class ConfirmDeletePopup(Popup):
    def __init__(self, habit_name: str, on_confirm: Callable[[], None], **kwargs):
        super().__init__(title="Delete habit?", size_hint=(0.92, 0.4), separator_color=color("#D05C5C"), **kwargs)
        self.on_confirm_callback = on_confirm
        content = BoxLayout(orientation="vertical", padding=dp(18), spacing=dp(12))
        message = Label(
            text=f'Remove "{habit_name}" from your trail?\nCoins you already earned are kept.',
            color=MIST, font_size=sp(14), halign="center", valign="middle",
        )
        message.bind(size=lambda lbl, size: setattr(lbl, "text_size", size))
        content.add_widget(message)

        buttons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        cancel = RoundedButton(text="Cancel", fill=color("#2A3A4A"), color=SNOW)
        cancel.bind(on_release=self.dismiss)
        confirm = RoundedButton(text="Delete", fill=color("#D05C5C"), pressed_fill=color("#A94545"), color=SNOW)
        confirm.bind(on_release=self._confirm)
        buttons.add_widget(cancel)
        buttons.add_widget(confirm)
        content.add_widget(buttons)
        self.content = content

    def _confirm(self, *_args):
        self.dismiss()
        self.on_confirm_callback()


class HabitMountainApp(App):
    title = "Habit Mountain"

    def build(self):
        self.repository = HabitRepository()
        self.root_layout = BoxLayout(orientation="vertical", padding=(dp(20), dp(10), dp(20), dp(12)), spacing=dp(12))
        self._build_header()
        self._build_mountain()

        # Restores the trail progress label two seconds after showing a reward.
        self._clear_feedback_event = Clock.create_trigger(
            self._clear_completion_feedback, 2.0
        )

        self._build_habit_list()
        self._build_add_button()
        self.refresh()
        # Check once per minute so completed habits can unlock automatically
        # while the app remains open overnight.
        Clock.schedule_interval(self._check_for_expired_completions, 60)
        return self.root_layout

    def _check_for_expired_completions(self, _dt):
        was_completed = [habit.completed for habit in self.repository.habits]
        self.repository._reset_expired_completions()
        is_completed = [habit.completed for habit in self.repository.habits]

        if was_completed != is_completed:
            self.refresh()

    def _build_header(self):
        # FloatLayout so the title is centred on the whole screen, not just the space
        # left over beside the coin counter.
        header = FloatLayout(size_hint_y=None, height=dp(70))
        header.add_widget(Label(text="H A B I T   M O U N T A I N", color=MIST, font_size=TITLE_FONT_SIZE, bold=True, size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
        self.coins_card = Card(orientation="horizontal", size_hint=(None, None), size=(dp(88), dp(40)), padding=(dp(10), 0), spacing=dp(5), background=INK_SOFT, pos_hint={"right": 1, "center_y": 0.5})
        self.coins_card.add_widget(CoinIcon(size_hint=(None, 1), width=dp(16)))
        self.coins_label = Label(text="0", color=SNOW, font_size=sp(15), bold=True)
        self.coins_card.add_widget(self.coins_label)
        header.add_widget(self.coins_card)
        self.root_layout.add_widget(header)

    @staticmethod
    def _left_label(text, height, **kwargs):
        label = Label(text=text, size_hint_y=None, height=height, halign="left", valign="middle", **kwargs)
        # Kivy only honours halign/valign once text_size is tied to the widget size.
        label.bind(size=lambda lbl, size: setattr(lbl, "text_size", size))
        return label

    def _build_mountain(self):
        mountain_card = Card(orientation="vertical", padding=(dp(12), 0, dp(12), 0), spacing=0, size_hint_y=None, height=dp(284), background=MOUNTAIN_FRAME)

        # Text sits in its own band above the scene so it never overlaps the art.
        # 66 dp band = the old 12 dp top inset + 54 dp, so the scene stays where it was. The two
        # text lines are 46 dp tall, so 10 dp above and below centres them in the dark frame.
        labels = BoxLayout(orientation="vertical", padding=(dp(6), dp(10), dp(6), dp(10)), size_hint_y=None, height=dp(66))
        self.zone_caption = self._left_label(ZONES[0][0], dp(16), color=GOLD, font_size=sp(11), bold=True)
        self.zone_title = self._left_label(ZONES[0][1], dp(30), color=SNOW, font_size=sp(22), bold=True)
        # Centre both lines in the middle of the card.
        self.zone_caption.halign = "center"
        self.zone_title.halign = "center"
        labels.add_widget(self.zone_caption)
        labels.add_widget(self.zone_title)
        mountain_card.add_widget(labels)

        self.mountain = MountainPanel()
        # `shown` is the animated climb position, so the labels change as the climber arrives.
        self.mountain.bind(shown=self._update_zone_labels)
        mountain_card.add_widget(self.mountain)

        progress_row = BoxLayout(size_hint_y=None, height=dp(46), padding=(dp(6), dp(10), dp(6), dp(10)))
        self.progress_label = self._left_label("Trail progress", dp(26), color=MIST, font_size=sp(12))
        progress_row.add_widget(self.progress_label)
        self.meters_label = Label(text="0 m climbed", color=TEAL, font_size=sp(12), bold=True, halign="right", valign="middle")
        self.meters_label.bind(size=lambda lbl, size: setattr(lbl, "text_size", size))
        progress_row.add_widget(self.meters_label)
        mountain_card.add_widget(progress_row)
        self.root_layout.add_widget(mountain_card)

    def _update_zone_labels(self, _instance, shown):
        if shown >= PEAK_FROM:
            zone = 2
        elif shown <= BASE_CAMP_UNTIL:
            zone = 0
        else:
            zone = 1
        caption, title = ZONES[zone]
        self.zone_caption.text = caption
        self.zone_title.text = title

    def _build_habit_list(self):
        heading = BoxLayout(size_hint_y=None, height=dp(34))
        heading.add_widget(Label(text="Today's climb", color=SNOW, font_size=sp(20), bold=True, halign="left"))
        self.complete_label = Label(text="0/0 complete", color=TEAL, font_size=sp(12), halign="right", valign="middle")
        heading.add_widget(self.complete_label)
        self.root_layout.add_widget(heading)

        self.scroll = ScrollView(do_scroll_x=False, bar_width=0)
        self.habit_list = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None)
        self.habit_list.bind(minimum_height=self.habit_list.setter("height"))
        self.scroll.add_widget(self.habit_list)
        self.root_layout.add_widget(self.scroll)

    def _build_add_button(self):
        # Same pattern as the habit cards: a plain button with the icon and text layered on top.
        # The overlay never takes touches, so taps still reach the button underneath.
        container = FloatLayout(size_hint_y=None, height=dp(52))
        add_button = RoundedButton(text="", fill=TEAL, color=INK, size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        add_button.bind(on_release=self._open_add_popup)
        container.add_widget(add_button)

        icon_size, gap = dp(24), dp(8)
        content = BoxLayout(orientation="horizontal", spacing=gap, size_hint=(None, None), size=(icon_size + gap, dp(52)), pos_hint={"center_x": 0.5, "center_y": 0.5})
        content.add_widget(Image(source=MOUNTAIN_LOGO, size_hint=(None, 1), width=icon_size, fit_mode="contain"))
        text = Label(text="Add Habit", color=INK, font_size=sp(15), size_hint_x=None, width=0)
        # Size the row to the text so icon + text stay centred together.
        text.bind(texture_size=lambda _lbl, size: (setattr(text, "width", size[0]), setattr(content, "width", icon_size + gap + size[0])))
        content.add_widget(text)
        container.add_widget(content)
        self.root_layout.add_widget(container)

    def _open_add_popup(self, *_args):
        AddHabitPopup(on_add=self._add_habit).open()

    def _add_habit(self, name: str, cadence: str, interval_days: Optional[int]):
        self.repository.add(name, cadence, interval_days)
        self.refresh()

    def _request_delete(self, habit_id: int):
        habit = next((h for h in self.repository.habits if h.habit_id == habit_id), None)
        if habit is None:
            return
        ConfirmDeletePopup(habit.name, on_confirm=lambda: self._delete_habit(habit_id)).open()

    def _delete_habit(self, habit_id: int):
        self.repository.delete(habit_id)
        self.refresh()  # recounts progress, resets the mountain, and rebuilds the list

    def _toggle_habit(self, habit_id: int):
        previous_coins = self.repository.coins
        self.repository.toggle(habit_id)
        self.refresh()

        # Uses the actual change in balance so repeat clicks show no new reward.
        coins_earned = self.repository.coins - previous_coins
        if coins_earned > 0:
            
            # Restarts the timer so the latest reward gets two full seconds.   
            self._clear_feedback_event.cancel()
            self.progress_label.text = f"+{coins_earned} coins"
            self._clear_feedback_event()

    def _clear_completion_feedback(self, _dt):
        self.progress_label.text = "Trail progress"

    def refresh(self):
        if not hasattr(self, "habit_list"):
            return
        completed = self.repository.completed_today
        total = len(self.repository.habits)
        progress = completed / total if total else 0
        self.coins_label.text = str(self.repository.coins)
        self.complete_label.text = f"{completed}/{total} complete"
        self.meters_label.text = f"{completed * 10} m climbed"
        self.mountain.progress = progress
        self.habit_list.clear_widgets()
        if not self.repository.habits:
            self.habit_list.add_widget(Label(text="No Habits Yet. Tap Add Habit to Start Your Climb.", color=MIST, font_size=sp(13), size_hint_y=None, height=dp(60)))
        for habit in self.repository.habits:
            
            # Gives the check-in status room below the schedule and streak.
            self.habit_list.add_widget(HabitCard(habit, self._toggle_habit, self._request_delete, size_hint_y=None, height=dp(84)))


if __name__ == "__main__":
    HabitMountainApp().run()