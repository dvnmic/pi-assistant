"""Read Google Calendar events from secret iCal (.ics) URLs. No OAuth, no API key."""
import datetime as dt
import os
import urllib.error
import urllib.request


def read_urls(path):
    """URLs from the file (one per line, '#' for comments); [] if the file is missing."""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            lines = [ln.strip().strip("'\"") for ln in f]
        urls = [ln for ln in lines if ln and not ln.startswith("#")]
        return [("https://" + u[len("webcal://"):]) if u.startswith("webcal://") else u for u in urls]
    except OSError:
        return []


def _local(value):
    """date/datetime from an ICS property -> (aware local datetime, is_all_day)."""
    if isinstance(value, dt.datetime):
        # Floating (naive) times are taken as local time
        return (value.astimezone() if value.tzinfo else value.astimezone()), False
    return dt.datetime.combine(value, dt.time.min).astimezone(), True


def parse_events(ics_bytes, now, end):
    """Events overlapping [now, end], recurring events expanded, as dicts sorted by start."""
    import icalendar
    import recurring_ical_events

    cal = icalendar.Calendar.from_ical(ics_bytes)
    out = []
    for ev in recurring_ical_events.of(cal).between(now, end):
        if str(ev.get("STATUS", "")).upper() == "CANCELLED":
            continue
        start, all_day = _local(ev["DTSTART"].dt)
        if "DTEND" in ev:
            stop, _ = _local(ev["DTEND"].dt)
        else:
            stop = start + (dt.timedelta(days=1) if all_day else dt.timedelta())
        if stop < now or (stop == now and stop != start):
            continue  # already finished
        out.append({"start": start, "end": stop, "all_day": all_day,
                    "title": str(ev.get("SUMMARY", "")).strip() or "(sans titre)"})
    out.sort(key=lambda e: (e["start"], e["title"]))
    return out


def fetch_events(urls, days):
    """Return (events, errors). A broken calendar does not hide the others; raises only
    when every calendar failed. Errors name the calendar by its line number, never its URL."""
    now = dt.datetime.now().astimezone()
    end = now + dt.timedelta(days=days)
    events, errors = [], []
    for n, url in enumerate(urls, 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                events += parse_events(r.read(), now, end)
        except urllib.error.HTTPError as e:
            errors.append(f"agenda {n}: lien refusé ({e.code})")
        except Exception as e:
            errors.append(f"agenda {n}: {type(e).__name__}")
    if errors and len(errors) == len(urls):
        raise RuntimeError(" ; ".join(errors))
    events.sort(key=lambda e: (e["start"], e["title"]))
    return events, errors
