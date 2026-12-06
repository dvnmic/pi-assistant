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

        # Today: current temperature, label, high/low and rain chance
        kind, label = api.describe(wx["code"])
        c.rect((12, 72, 468, 188), 14, t.CARD)
        icons.draw(c, kind, 64, 128, 38)
        c.text(116, 78, f"{wx['temp']}°", font(68, True), t.WHITE)
        c.text(118, 158, label, font(16), t.GREY)
        c.text(452, 90, f"{today['max']}° / {today['min']}°", font(24), t.WHITE, "ra")
        rain_col = icons.RAIN if today["rain"] >= 40 else t.GREY
        c.text(452, 128, f"Pluie {today['rain']}%", font(20), rain_col, "ra")

        # Tomorrow
        kind, label = api.describe(tomorrow["code"])
        c.rect((12, 198, 468, 298), 14, t.CARD)
        c.text(28, 210, "DEMAIN", font(12, True), t.TEAL)
        icons.draw(c, kind, 64, 262, 28)
        c.text(112, 232, label, font(22, True), t.WHITE)
        c.text(112, 262, f"{tomorrow['max']}° / {tomorrow['min']}°", font(20), t.GREY)
        rain_col = icons.RAIN if tomorrow["rain"] >= 40 else t.GREY
        c.text(452, 262, f"Pluie {tomorrow['rain']}%", font(20), rain_col, "ra")
