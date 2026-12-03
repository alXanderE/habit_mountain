"""The mountain scene: a camera that follows the climber up the trail."""

import math

from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line, Mesh, Rectangle, ScissorPop, ScissorPush, Triangle
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget

from ..theme import GOLD, SKY, SNOW, TEAL, color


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
