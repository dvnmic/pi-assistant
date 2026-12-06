"""Écran météo."""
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
        self.wx = {"temp": 18, "code": 2, "min": 11, "max": 22, "rain": 20}
        self.updated = time.time()

    def render(self, c):
        kind, text = api.describe(self.wx["code"]) if self.wx else ("partly", "")
        header(c, self.cfg["name"], "Weather today", lambda c: icons.draw(c, "partly", 38, 31, 17))
        if not self.wx:
            c.rect((12, 72, 468, 298), 14, t.CARD)
            msg = "Loading..." if self.updated is None else "Weather unavailable"
            c.text(240, 185, msg, font(24), t.GREY, "mm")
            return

        wx = self.wx
        # carte principale : icône + température actuelle
        c.rect((12, 72, 468, 202), 14, t.CARD)
        icons.draw(c, kind, 92, 134, 52)
        c.text(172, 80, f"{wx['temp']}°", font(84, True), t.WHITE)
        c.text(172, 172, text, font(20), t.GREY)

        # trois cartes : max / min / pluie
        items = [
            ("HIGH", f"{wx['max']}°", t.WHITE),
            ("LOW", f"{wx['min']}°", t.WHITE),
            ("RAIN", f"{wx['rain']}%", icons.RAIN if wx["rain"] >= 40 else t.WHITE),
        ]
        for i, (label, value, col) in enumerate(items):
            x0 = 12 + i * 154
            c.rect((x0, 212, x0 + 148, 298), 14, t.CARD)
            c.text(x0 + 74, 226, label, font(12, True), t.GREY, "ma")
            c.text(x0 + 74, 268, value, font(34, True), col, "mm")
