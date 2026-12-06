"""Tram screen: the next two departures."""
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
        from . import gtfs  # lazy import: requests/protobuf are not needed for the preview
        self.trams = gtfs.next_trams(2, self.cfg["frm"], self.cfg["to"])

    def demo(self):
        now = time.time()
        self.trams = [(now + 240, "", True), (now + 720, "", False)]
        self.updated = now

    def _card(self, c, y0, tram, first):
        c.rect((12, y0, 468, y0 + 108), 14, t.CARD)
        c.rect((12, y0, 20, y0 + 108), 4, t.TEAL if first else t.DIM)
        if tram is None:
            c.text(240, y0 + 54, "Pas d'autre tram", font(20), t.GREY, "mm")
            return
        ts, _, live = tram[:3]
        m = max(0, round((ts - time.time()) / 60))
        if m == 0:
            c.text(36, y0 + 38, "Maintenant", font(34, True), t.GREEN)
        else:
            big = font(68, True)
            c.text(36, y0 + 12, str(m), big, t.WHITE)
            c.text(36 + c.width(str(m), big) + 10, y0 + 78, "min", font(24), t.GREY, "ls")
        c.text(452, y0 + 18, "Départ", font(14), t.GREY, "ra")
        c.text(452, y0 + 34, time.strftime("%H:%M", time.localtime(ts)), font(34, True), t.WHITE, "ra")
        label, col = ("TEMPS RÉEL", t.GREEN) if live else ("HORAIRE", t.ORANGE)
        w = c.width(label, font(12, True)) + 20
        c.rect((452 - w, y0 + 76, 452, y0 + 98), 11, col)
        c.text(452 - w / 2, y0 + 87, label, font(12, True), t.BG, "mm")

    def render(self, c):
        header(c, self.cfg["name"], "→  " + self.cfg["dest"], tram_icon)
        now = time.time()
        upcoming = [x for x in self.trams if x[0] > now - 30][:2]
        if not upcoming:
            c.rect((12, 72, 468, 298), 14, t.CARD)
            msg = "Chargement..." if self.updated is None else "Aucun tram trouvé"
            c.text(240, 185, msg, font(24), t.GREY, "mm")
            return
        self._card(c, 72, upcoming[0], True)
        self._card(c, 190, upcoming[1] if len(upcoming) > 1 else None, False)
