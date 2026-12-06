"""Écran « prochain tram »."""
import time

from .. import config
from ..utils import theme as t
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import header


def tram_icon(c):
    x, y = 14, 14
    c.line([(x, y + 3), (x + 48, y + 3)], 1.5, t.DIM)
    c.line([(x + 16, y + 11), (x + 24, y + 3), (x + 32, y + 11)], 2, t.GREY)
    c.rect((x + 2, y + 10, x + 46, y + 30), 6, t.TEAL)
    for i in range(4):
        c.rect((x + 6 + i * 10, y + 14, x + 14 + i * 10, y + 21), 2, (200, 235, 255))
    c.dot(x + 12, y + 33, 3.5, t.WHITE)
    c.dot(x + 36, y + 33, 3.5, t.WHITE)


class TramScreen(Screen):
    refresh = config.TRAM_REFRESH

    def __init__(self, cfg):
        super().__init__(cfg)
        self.trams = []  # [(timestamp, headsign, live)]

    def update(self):
        from . import gtfs  # import tardif : requests/protobuf pas requis pour l'aperçu
        self.trams = gtfs.next_trams(3, self.cfg["frm"], self.cfg["to"])

    def demo(self):
        now = time.time()
        self.trams = [(now + 240, "", True), (now + 720, "", False)]
        self.updated = now

    def render(self, c):
        header(c, self.cfg["name"], "→  " + self.cfg["dest"], tram_icon)
        c.rect((12, 72, 468, 298), 14, t.CARD)
        c.rect((12, 72, 20, 298), 4, t.TEAL)

        now = time.time()
        upcoming = [x for x in self.trams if x[0] > now - 30]
        if not upcoming:
            msg = "Loading..." if self.updated is None else "No tram found"
            c.text(240, 185, msg, font(24), t.GREY, "mm")
            return

        ts, _, live = upcoming[0][:3]
        m = max(0, round((ts - now) / 60))
        c.text(36, 88, "NEXT TRAM", font(12, True), t.GREY)
        if m == 0:
            c.text(36, 250, "NOW", font(96, True), t.GREEN, "ls")
        else:
            big = font(128, True)
            c.text(36, 250, str(m), big, t.WHITE, "ls")
            c.text(36 + c.width(str(m), big) + 12, 250, "min", font(28), t.GREY, "ls")

        c.text(452, 88, "Departs", font(14), t.GREY, "ra")
        c.text(452, 106, time.strftime("%H:%M", time.localtime(ts)), font(34, True), t.WHITE, "ra")
        label, col = ("LIVE", t.GREEN) if live else ("TIMETABLE", t.ORANGE)
        w = c.width(label, font(12, True)) + 20
        c.rect((452 - w, 152, 452, 174), 11, col)
        c.text(452 - w / 2, 163, label, font(12, True), t.BG, "mm")
