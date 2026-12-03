"""Small reusable widgets: Card, RoundedButton, DeleteButton, CoinIcon."""

from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import ListProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.widget import Widget

from ..theme import GOLD, INK, INK_SOFT, MIST, TEAL, color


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
