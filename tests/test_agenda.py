import datetime as dt

from src.agenda import events
from src.agenda.screen import AgendaScreen
from tests.helpers import cfg, render


def _ics(now):
    utc = now.astimezone(dt.timezone.utc)
    z = lambda d: d.strftime("%Y%m%dT%H%M%SZ")
    day = lambda d: d.strftime("%Y%m%d")
    return f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//test//EN
BEGIN:VEVENT
UID:1
DTSTART:{z(utc + dt.timedelta(hours=2))}
DTEND:{z(utc + dt.timedelta(hours=3))}
SUMMARY:Dentiste
END:VEVENT
BEGIN:VEVENT
UID:2
DTSTART;VALUE=DATE:{day(now + dt.timedelta(days=1))}
DTEND;VALUE=DATE:{day(now + dt.timedelta(days=2))}
SUMMARY:Anniversaire
END:VEVENT
BEGIN:VEVENT
UID:3
DTSTART;TZID=Europe/Paris:{day(now - dt.timedelta(days=30))}T080000
DTEND;TZID=Europe/Paris:{day(now - dt.timedelta(days=30))}T090000
RRULE:FREQ=DAILY
SUMMARY:Tous les jours
END:VEVENT
BEGIN:VEVENT
UID:4
DTSTART:{z(utc - dt.timedelta(days=2))}
DTEND:{z(utc - dt.timedelta(days=2, hours=-1))}
SUMMARY:Passé
END:VEVENT
BEGIN:VEVENT
UID:5
DTSTART:{z(utc + dt.timedelta(hours=5))}
DTEND:{z(utc + dt.timedelta(hours=6))}
STATUS:CANCELLED
SUMMARY:Annulé
END:VEVENT
END:VCALENDAR
""".encode()


def test_ics_parsing_expands_recurring_and_skips_past_and_cancelled():
    now = dt.datetime.now().astimezone()
    evs = events.parse_events(_ics(now), now, now + dt.timedelta(days=3))
    titles = [e["title"] for e in evs]

    assert "Dentiste" in titles and "Anniversaire" in titles
    assert titles.count("Tous les jours") >= 2  # recurring event expanded
    assert "Passé" not in titles and "Annulé" not in titles
    assert next(e for e in evs if e["title"] == "Anniversaire")["all_day"]
    assert [e["start"] for e in evs] == sorted(e["start"] for e in evs)


def test_screen_without_calendar_file_shows_setup_message(monkeypatch):
    monkeypatch.setattr(events, "read_urls", lambda path: [])
    screen = AgendaScreen(cfg("agenda"))
    screen.update()
    assert screen.configured is False
    render(screen)


def test_one_broken_calendar_does_not_hide_the_others(monkeypatch):
    now = dt.datetime.now().astimezone()
    good = {"start": now + dt.timedelta(hours=1), "end": now + dt.timedelta(hours=2),
            "all_day": False, "title": "Réunion"}
    monkeypatch.setattr(events, "read_urls", lambda path: ["https://ok", "https://bad"])
    monkeypatch.setattr(events, "fetch_events",
                        lambda urls, days: ([good], ["agenda 2: lien refusé (401)"]))
    screen = AgendaScreen(cfg("agenda"))
    screen.update()

    assert screen.events == [good]
    assert "agenda 2" in screen.status_text()
    render(screen)
