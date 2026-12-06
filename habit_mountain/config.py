"""Settings you are likely to tweak, plus where files live."""

from pathlib import Path

# Project root = the folder that contains main.py.
BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
DATA_DIR = BASE_DIR / "data"

MOUNTAIN_LOGO = str(ASSETS_DIR / "habit_mountain.png")
COMPLETION_SOUND = str(ASSETS_DIR / "winsound.wav")
HABITS_FILE = DATA_DIR / "habits.json"
COINS_FILE = DATA_DIR / "coins.json"
# The saved coin balance determines when the Trail Badge is earned.
TRAIL_BADGE_COINS = 20

# Labels shown at the top of the mountain card, by how high the climber is:
# (small gold caption, big title). Zone 0 = base camp, 1 = on the trail, 2 = summit.
ZONES = [
    ("BASE CAMP", "Habit Summit"),
    ("MOUNTAIN TRAIL", "Habit Path"),
    ("MOUNTAIN PEAK", "Habit Peak"),
]
BASE_CAMP_UNTIL = 0.05   # climber at or below this fraction of the trail is still at base camp
PEAK_FROM = 0.999        # climber at or above this fraction has reached the peak

# On the very first run (no habits.json yet), add the three sample habits?
# Set to False to start with an empty list, which is handy for testing.
SEED_SAMPLE_HABITS = True
