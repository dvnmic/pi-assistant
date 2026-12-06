"""Dashboard settings. Edit here, not in the code.

A tap on the screen goes to the next entry of SCREENS (then wraps around).
"""

SCREENS = [
    {"type": "tram", "name": "Les Aubes", "dest": "Corum", "frm": "les aubes", "to": "corum"},
    {"type": "weather", "name": "Montpellier", "lat": 43.6108, "lon": 3.8767},
    {"type": "live", "name": "Live YouTube"},
]

TRAM_REFRESH = 30      # seconds
WEATHER_REFRESH = 900  # seconds
LIVE_REFRESH = 2       # seconds (webcam presence / stream process check)

VIDEO_DEV = "/dev/video0"  # webcam used by the live stream

# Touch calibration. Check with: python -m src --touch-test
# If taps land in the wrong place, toggle these (swap first, then invert).
TOUCH = {"swap_xy": False, "invert_x": False, "invert_y": False}
