"""Big clock screen: time, date and saint of the day."""
import datetime as dt
import time

from .. import config
from ..utils import theme as t
from ..utils.dates import long_date
from ..utils.screen import Screen
from ..utils.theme import font


class ClockScreen(Screen):
    refresh = config.CLOCK_REFRESH

    def __init__(self, cfg):
        super().__init__(cfg)
        self.saint = None
        self.saint_date = None  # day the saint was fetched for

    def update(self):
        from . import saint  # lazy import
        today = dt.date.today()
        if self.saint_date == today:
            return
        try:
            self.saint, self.saint_date = saint.get_saint(), today
        except Exception:
            pass  # the clock must work offline: keep the previous saint (or none)

    def status_text(self):
        return ""

    def demo(self):
        self.saint, self.saint_date = "Saint Nicolas de Myre", dt.date.today()
        self.updated = time.time()

    def render(self, c):
        c.rect((12, 12, 468, 298), 14, t.CARD)
        c.text(240, 96, time.strftime("%H:%M"), font(120, True), t.WHITE, "mm")
        c.text(240, 182, long_date(dt.date.today()), font(26), t.GREY, "mm")
        c.line([(120, 214), (360, 214)], 1.5, t.DIM)
        # Hide a saint fetched on a previous day (e.g. while offline overnight)
        if self.saint and self.saint_date == dt.date.today():
            c.text(240, 238, "SAINT DU JOUR", font(12, True), t.GREY, "mm")
            c.text(240, 266, c.fit(self.saint, font(24, True), 420), font(24, True), t.TEAL, "mm")
