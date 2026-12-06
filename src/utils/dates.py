"""French date helpers (no dependency on the system locale)."""
import datetime as dt

DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
          "septembre", "octobre", "novembre", "décembre"]


def long_date(d):
    """date -> 'Samedi 6 décembre 2026'."""
    day = "1er" if d.day == 1 else str(d.day)
    return f"{DAYS[d.weekday()].capitalize()} {day} {MONTHS[d.month - 1]} {d.year}"


def short_day(d, today=None):
    """date -> 'Aujourd'hui' / 'Demain' / 'Lun 8'."""
    today = today or dt.date.today()
    if d == today:
        return "Aujourd'hui"
    if d == today + dt.timedelta(days=1):
        return "Demain"
    return f"{DAYS[d.weekday()][:3].capitalize()} {d.day}"
