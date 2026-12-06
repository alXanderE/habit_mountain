"""The Kivy App: builds the screen, wires the repository to the widgets."""

from typing import Optional

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from .config import BASE_CAMP_UNTIL, COMPLETION_SOUND, MOUNTAIN_LOGO, PEAK_FROM, TRAIL_BADGE_COINS, ZONES
from .repository import HabitRepository
from .theme import (
    GOLD, INK, INK_SOFT, MIST, MOUNTAIN_FRAME, SNOW, TEAL, TITLE_FONT_SIZE, WINDOW_BACKGROUND,
)
from .ui.common import Card, CoinIcon, RoundedButton
from .ui.habit_card import HabitCard
from .ui.mountain import MountainPanel
from .ui.popups import AddHabitPopup, ConfirmDeletePopup

Window.clearcolor = WINDOW_BACKGROUND


class HabitMountainApp(App):
    title = "Habit Mountain"

    def build(self):
        self.repository = HabitRepository()
        self.completion_sound = SoundLoader.load(COMPLETION_SOUND)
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
        mountain_card = Card(
            orientation="vertical", padding=(dp(12), 0), size_hint_y=None,
            height=dp(304), background=MOUNTAIN_FRAME,
        )

        # Put the badge at the upper left of the mountain card, above the centered zone caption and title.
        labels = BoxLayout(orientation="vertical", padding=(dp(6), dp(6), dp(6), dp(8)),
            size_hint_y=None, height=dp(82), )
        self.trail_badge_label = self._left_label("", dp(22), color=MIST, font_size=sp(12))
        labels.add_widget(self.trail_badge_label)

        self.zone_caption = self._left_label(ZONES[0][0], dp(16), color=GOLD, font_size=sp(11), bold=True)
        self.zone_title = self._left_label(ZONES[0][1], dp(30), color=SNOW, font_size=sp(22), )

        self.zone_caption.halign = "center"
        self.zone_title.halign = "center"
        labels.add_widget(self.zone_caption)
        labels.add_widget(self.zone_title)
        mountain_card.add_widget(labels)

        self.mountain = MountainPanel()
        self.mountain.bind(shown=self._update_zone_labels)
        mountain_card.add_widget(self.mountain)

        # Give the progress and meters labels equal widths so the checkpoint
        # stays centered when "Trail progress" changes to "+10 coins".
        row_height = dp(50)
        side_width = dp(74)
        progress_row = BoxLayout(size_hint_y=None, height=row_height, padding=(dp(6), 0), spacing=dp(6),)

        self.progress_label = self._left_label("Trail Progress", row_height, color=MIST, font_size=sp(11),
            size_hint_x=None, width=side_width, )
        self.checkpoint_label = self._left_label("", row_height, color=SNOW, font_size=sp(12), max_lines=3,)
        self.checkpoint_label.halign = "center"
        self.meters_label = self._left_label("0 m climbed", row_height, color=TEAL, font_size=sp(11), bold=True,
            size_hint_x=None, width=side_width, )
        self.meters_label.halign = "right"

        progress_row.add_widget(self.progress_label)
        progress_row.add_widget(self.checkpoint_label)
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
            if self.completion_sound is not None:
                self.completion_sound.stop()
                self.completion_sound.play()
            
            # Restarts the timer so the latest reward gets two full seconds.   
            self._clear_feedback_event.cancel()
            self.progress_label.text = f"+{coins_earned} coins"
            self._clear_feedback_event()

    def _clear_completion_feedback(self, _dt):
        self.progress_label.text = "Trail Progress"

    def refresh(self):
        if not hasattr(self, "habit_list"):
            return
        completed = self.repository.completed_today
        total = len(self.repository.habits)
        progress = completed / total if total else 0
        coins = self.repository.coins

        self.coins_label.text = str(coins)
        self.complete_label.text = f"{completed}/{total} complete"
        self.meters_label.text = f"{completed * 10} m climbed"
        self.mountain.progress = progress

        # If completed_today has already reopened any expired check-ins. Uses
        # the updated flags to find the first ready habit in display order.
        # An empty habit list and a fully checked-in trail get different messages.
        next_habit = next((habit for habit in self.repository.habits if not habit.completed),None, )
        if next_habit is not None:
            self.checkpoint_label.text = (f"Next checkpoint · {next_habit.name} ({next_habit.schedule_label})")
        elif total:
            self.checkpoint_label.text = "All checkpoints complete for now"
        else:
            self.checkpoint_label.text = "Add a habit to set your first checkpoint!"

        # Derives the badge from the saved balance so it appears correctly
        # after a restart. Shows progress toward the threshold until it is met.
        if coins >= TRAIL_BADGE_COINS:
            self.trail_badge_label.text = "Trail Badge Earned"
            self.trail_badge_label.color = GOLD
        else:
            self.trail_badge_label.text = f"Trail Badge · {coins}/{TRAIL_BADGE_COINS} coins"
            self.trail_badge_label.color = MIST

        self.habit_list.clear_widgets()
        if not self.repository.habits:
            self.habit_list.add_widget(Label(text="No Habits Yet. Tap Add Habit to Start Your Climb.", color=MIST, font_size=sp(13), size_hint_y=None, height=dp(60)))
        for habit in self.repository.habits:
            
            # Gives the check-in status room below the schedule and streak.
            self.habit_list.add_widget(HabitCard(habit, self._toggle_habit, self._request_delete, size_hint_y=None, height=dp(84)))
