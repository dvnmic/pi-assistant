"""Find a due time in a dictated French memo ("sortir le poulet à 17h") and remove it from the text.

Understood: "à 17h", "à 17h30", "17:30", "à 17 heures", "à midi", "demain à 8h", "demain 8h",
"dans 20 min", "dans 1h", "dans 1h30", "dans une heure", "dans une demi-heure",
"dans un quart d'heure". Without a time, the memo is a plain note (due = None).
A time already past today means tomorrow.
"""
import re
from datetime import datetime, timedelta

_NUM = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "dix": 10,
        "quinze": 15, "vingt": 20, "trente": 30}
_N = r"\d{1,3}|" + "|".join(_NUM)

# "dans 20 min", "dans 1h30", "dans une heure", "dans une demi-heure", "dans un quart d'heure"
_IN = re.compile(
    r"\bdans\s+(?:"
    r"(?P<half>une\s+demi-heure)|(?P<quarter>un\s+quart\s+d'heure)|"
    r"(?P<n>" + _N + r")\s*(?P<unit>minutes?|mins?|mn|heures?|h)(?:\s*(?P<min>\d{1,2})\b)?"
    r")(?![\w-])",
    re.IGNORECASE)

# "demain à 8h", "à 17h30", "17:30", "à 17 heures", "à midi"
_AT = re.compile(
    r"(?:\b(?P<tomorrow>demain)\s+)?(?:\b(?:à|a|vers)\s+)?"
    r"(?:(?P<noon>midi)\b|\b(?P<h>\d{1,2})\s*(?:h(?![^\W\d_])|heures?\b|:)\s*(?P<m>\d{2})?(?!\d))",
    re.IGNORECASE)


def _number(s):
    return int(s) if s.isdigit() else _NUM[s.lower()]


def _clean(text):
    text = re.sub(r"\s{2,}", " ", text).strip(" ,.;:-")
    return text[:1].upper() + text[1:]


def parse(text, now=None):
    """Return (text without the time words, due datetime or None)."""
    now = now or datetime.now()
    m = _IN.search(text)
    if m:
        if m["half"]:
            delta = timedelta(minutes=30)
        elif m["quarter"]:
            delta = timedelta(minutes=15)
        elif m["unit"].lower().startswith("h"):
            delta = timedelta(hours=_number(m["n"]), minutes=int(m["min"] or 0))
        else:
            delta = timedelta(minutes=_number(m["n"]))
        due = now.replace(second=0, microsecond=0) + delta
        return _clean(text[:m.start()] + " " + text[m.end():]), due

    for m in _AT.finditer(text):
        hour, minute = (12, 0) if m["noon"] else (int(m["h"]), int(m["m"] or 0))
        if hour > 23 or minute > 59:
            continue
        due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if m["tomorrow"]:
            due += timedelta(days=1)
        elif due <= now:
            due += timedelta(days=1)
        return _clean(text[:m.start()] + " " + text[m.end():]), due

    return _clean(text), None


def spoken(due, now=None):
    """French wording of a due time, for the bot's answer: "à 17h05", "demain à 8h00"."""
    now = now or datetime.now()
    at = f"à {due.hour}h{due.minute:02d}"
    if due.date() == now.date():
        return at
    if due.date() == now.date() + timedelta(days=1):
        return f"demain {at}"
    return f"le {due.day}/{due.month} {at}"
