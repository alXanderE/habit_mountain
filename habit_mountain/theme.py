"""Colours and other visual constants. Imports nothing from this project."""

from kivy.metrics import sp


def color(hex_value: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    value = hex_value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) / 255 for index in (0, 2, 4)) + (alpha,)


WINDOW_BACKGROUND = (0.055, 0.094, 0.141, 1)

INK = color("#0E1824")
INK_SOFT = color("#172536")
SNOW = color("#F7F5EF")
MIST = color("#A8B7C6")
TEAL = color("#55C6A9")
GOLD = color("#F1B45B")
SKY = color("#233A4B")

# Size of the "H A B I T   M O U N T A I N" title at the top of the screen.
TITLE_FONT_SIZE = sp(16)
# Colour of the frame around the mountain scene (darker = scene stands out more).
MOUNTAIN_FRAME = color("#0C1621")
