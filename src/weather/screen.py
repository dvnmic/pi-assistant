"""Weather screen: today (current temperature) and tomorrow."""
import time

from .. import config
from ..utils import theme as t
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import header
from . import api, icons


class WeatherScreen(Screen):
    refresh = config.WEATHER_REFRESH

    def __init__(self, cfg):
        super().__init__(cfg)
        self.wx = None

    def update(self):
        self.wx = api.get_weather(self.cfg["lat"], self.cfg["lon"])

    def demo(self):
        self.wx = {
            "temp": 18, "code": 2,
            "today": {"code": 2, "min": 11, "max": 22, "rain": 20},
            "tomorrow": {"code": 61, "min": 9, "max": 17, "rain": 70},
        }
        self.updated = time.time()

    def render(self, c):
        header(c, self.cfg["name"], "Météo", lambda c: icons.draw(c, "partly", 38, 31, 17))
        if not self.wx:
            c.rect((12, 72, 468, 298), 14, t.CARD)
            msg = "Chargement..." if self.updated is None else "Météo indisponible"
            c.text(240, 185, msg, font(24), t.GREY, "mm")
            return

        wx, today, tomorrow = self.wx, self.wx["today"], self.wx["tomorrow"]

        # Today: current temperature, label, min/max and rain chance
        kind, label = api.describe(wx["code"])
        c.rect((12, 72, 468, 188), 14, t.CARD)
        icons.draw(c, kind, 64, 128, 38)
        c.text(116, 78, f"{wx['temp']}°", font(68, True), t.WHITE)
        c.text(118, 158, label, font(16), t.GREY)
        self._min_max(c, 348, 420, 84, today, 34)
        self._rain(c, 452, 150, today["rain"], 18)

        # Tomorrow
        kind, label = api.describe(tomorrow["code"])
        c.rect((12, 198, 468, 298), 14, t.CARD)
        c.text(28, 210, "DEMAIN", font(12, True), t.TEAL)
        icons.draw(c, kind, 64, 262, 28)
        c.text(112, 232, label, font(22, True), t.WHITE)
        self._rain(c, 112, 264, tomorrow["rain"], 18, "la")
        self._min_max(c, 348, 420, 214, tomorrow, 30)

    @staticmethod
    def _min_max(c, x_min, x_max, y, day, size):
        """Two labelled columns: MIN (cold color) and MAX (hot color), centered on x."""
        for x, label, key, col in ((x_min, "MIN", "min", t.COLD), (x_max, "MAX", "max", t.HOT)):
            c.text(x, y, label, font(12, True), col, "ma")
            c.text(x, y + 16, f"{day[key]}°", font(size, True), col, "ma")

    @staticmethod
    def _rain(c, x, y, pct, size, anchor="ra"):
        """Rain chance as a keyword (not a percentage), preceded by a small drop icon."""
        text, col = rain_label(pct)
        f = font(size)
        gap = size * 0.9  # room taken by the drop icon
        x0 = x - c.width(text, f) - gap if anchor == "ra" else x  # left edge of icon + text
        cx, cy = x0 + 5, y + size * 0.62
        c.dot(cx, cy + 3, 4.5, col)
        c.poly([(cx, cy - 6), (cx - 4, cy + 1), (cx + 4, cy + 1)], col)
        c.text(x0 + gap, y, text, f, col)


def rain_label(pct):
    """Rain probability (%) -> (French keyword, color)."""
    if pct < 10:
        return "Pas de pluie", t.GREY
    if pct < 30:
        return "Risque très faible", t.GREY
    if pct < 50:
        return "Risque faible", t.GREY
    if pct < 70:
        return "Risque modéré", icons.RAIN
    if pct < 90:
        return "Risque élevé", icons.RAIN
    return "Pluie quasi certaine", icons.RAIN
