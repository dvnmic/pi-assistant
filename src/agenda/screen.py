"""Agenda screen: the next events of your Google Calendar."""
import datetime as dt
import time

from .. import config
from ..utils import theme as t
from ..utils.dates import short_day
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import header

ROWS = 4


def calendar_icon(c):
    c.rect((20, 16, 54, 48), 6, t.TEAL)
    c.rect((20, 16, 54, 26), 4, (0, 140, 128))
    c.rect((25, 10, 29, 20), 2, t.WHITE)
    c.rect((45, 10, 49, 20), 2, t.WHITE)
    for i in range(3):
        for j in range(2):
            c.rect((25 + i * 10, 31 + j * 9, 31 + i * 10, 36 + j * 9), 1, t.WHITE)


class AgendaScreen(Screen):
    refresh = config.AGENDA_REFRESH

    def __init__(self, cfg):
        super().__init__(cfg)
        self.events = []
        self.warnings = []  # calendars that failed while others worked
        self.configured = True

    def update(self):
        from . import events  # lazy import: icalendar is not needed for the preview
        urls = events.read_urls(config.CALENDAR_URL_FILE)
        self.configured = bool(urls)
        if urls:
            self.events, self.warnings = events.fetch_events(urls, config.AGENDA_DAYS)

    def status_text(self):
        return " ; ".join(self.warnings) if self.warnings else super().status_text()

    def demo(self):
        now = dt.datetime.now().astimezone()
        mk = lambda d, h, m, title, all_day=False, dur=1: {
            "start": (now + dt.timedelta(days=d)).replace(hour=h, minute=m, second=0, microsecond=0),
            "end": (now + dt.timedelta(days=d)).replace(hour=h, minute=m, second=0, microsecond=0)
                   + dt.timedelta(hours=dur),
            "all_day": all_day, "title": title}
        self.events = [
            mk(0, now.hour, 0, "Réunion d'équipe", dur=2),
            mk(0, 19, 30, "Dîner chez Marie et Thomas avec les enfants"),
            mk(1, 0, 0, "🎂 Anniversaire de Léa", all_day=True),
            mk(2, 9, 15, "Rendez-vous dentiste 🦷"),
        ]
        self.updated = time.time()

    def render(self, c):
        header(c, self.cfg["name"], "Google Calendar", calendar_icon)
        if not self.configured:
            c.rect((12, 72, 468, 298), 14, t.CARD)
            c.text(240, 150, "Agenda non configuré", font(24, True), t.WHITE, "mm")
            c.text(240, 190, "Mets l'adresse iCal secrète de ton agenda", font(14), t.GREY, "mm")
            c.text(240, 212, f"dans {config.CALENDAR_URL_FILE}", font(14), t.GREY, "mm")
            return

        now = dt.datetime.now().astimezone()
        upcoming = [e for e in self.events if e["end"] > now or e["start"] >= now][:ROWS]
        if not upcoming:
            c.rect((12, 72, 468, 298), 14, t.CARD)
            msg = "Chargement..." if self.updated is None else "Rien de prévu"
            c.text(240, 175, msg, font(24), t.GREY, "mm")
            if self.updated is not None:
                c.text(240, 208, f"dans les {config.AGENDA_DAYS} prochains jours", font(14), t.GREY, "mm")
            return

        today = now.date()
        for i, e in enumerate(upcoming):
            y0 = 70 + i * 57
            today_event = e["start"].date() <= today
            c.rect((12, y0, 468, y0 + 51), 12, t.CARD)
            c.rect((12, y0, 20, y0 + 51), 4, t.TEAL if today_event else t.DIM)
            ongoing = not e["all_day"] and e["start"] <= now < e["end"]
            when = "Journée" if e["all_day"] else ("En cours" if ongoing else e["start"].strftime("%H:%M"))
            day = "Aujourd'hui" if e["start"].date() <= today else short_day(e["start"].date(), today)
            c.text(30, y0 + 9, day, font(12, True), t.TEAL if today_event else t.GREY)
            c.text(30, y0 + 26, when, font(20, True), t.GREEN if ongoing else t.WHITE)
            title = c.fit(e["title"], font(20), 468 - 150 - 12)
            c.text(150, y0 + 26, title, font(20), t.WHITE, "lm")
