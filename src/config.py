"""Dashboard settings. Edit here, not in the code.

Tap the right half of the screen for the next entry of SCREENS, the left half for the previous one
(buttons drawn on a screen take priority over this).
Add "hidden": True to an entry to remove that screen without deleting its settings.
"""

SCREENS = [
    {"type": "tram", "name": "Les Aubes", "dest": "Corum", "frm": "les aubes", "to": "corum"},
    {"type": "weather", "name": "Montpellier", "lat": 43.6108, "lon": 3.8767},
    {"type": "clock", "name": "Horloge"},
    {"type": "agenda", "name": "Agenda"},
    {"type": "memos", "name": "Mémos"},
    {"type": "timer", "name": "Minuteur", "hidden": True},
    {"type": "live", "name": "Live YouTube"},
    {"type": "system", "name": "Raspberry Pi", "hidden": True},
]

TRAM_REFRESH = 30      # seconds
WEATHER_REFRESH = 900  # seconds
CLOCK_REFRESH = 300    # seconds (saint of the day: fetched once per day, checked every 5 min)
AGENDA_REFRESH = 600   # seconds
LIVE_REFRESH = 2       # seconds (webcam presence / stream process check)
SYSTEM_REFRESH = 3     # seconds

# Memos sent from the phone to a Telegram bot (see README). Both files live outside the repo:
# the bot token is a secret, and the chat ids are the people allowed to add memos.
MEMO_TELEGRAM_TOKEN_FILE = "~/.tgtoken"
MEMO_TELEGRAM_CHATS_FILE = "~/.tg_chats"  # one chat id per line
MEMO_FILE = "~/.pi_home_memos.json"  # pending memos, survives reboots
MEMO_SNOOZE = 600                    # seconds added by the "+10 MIN" button
MEMO_QUIET_HOURS = (22, 7)           # no beep from 22:00 to 07:00 (the screen still switches)

VIDEO_DEV = "/dev/video0"  # webcam used by the live stream

# Google Calendar: file with the "secret address in iCal format" of each calendar (one URL per
# line). It is a secret, so it lives outside the repo.
CALENDAR_URL_FILE = "~/.gcal_url"
AGENDA_DAYS = 7  # how many days ahead to show

# Kitchen timer alarm: ALSA device for `aplay -D` (None = default output)
ALARM_DEVICE = None

# Touch calibration. Check with: python -m src --touch-test
# If taps land in the wrong place, run `python -m src --calibrate` (or toggle these flags).
TOUCH = {"swap_xy": False, "invert_x": False, "invert_y": False}
