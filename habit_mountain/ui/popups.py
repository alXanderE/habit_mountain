"""The "New habit" and "Delete habit?" popups."""

from typing import Callable, Optional

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from ..theme import INK, MIST, SNOW, TEAL, color
from .common import RoundedButton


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
