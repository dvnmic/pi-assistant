import io
import json

from src.weather import api
from src.weather.screen import WeatherScreen, rain_label
from tests.helpers import cfg, render

SAMPLE = {
    "current": {"temperature_2m": 17.6, "weather_code": 2},
    "daily": {
        "weather_code": [2, 61],
        "temperature_2m_min": [10.6, 8.9],
        "temperature_2m_max": [21.8, 16.7],
        "precipitation_probability_max": [15, 80],
    },
}


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_screen_parses_today_and_tomorrow(monkeypatch):
    monkeypatch.setattr(api.urllib.request, "urlopen",
                        lambda url, timeout=0: _Response(json.dumps(SAMPLE).encode()))
    screen = WeatherScreen(cfg("weather"))
    screen.update()

    assert screen.wx["temp"] == 18
    assert screen.wx["today"] == {"code": 2, "min": 11, "max": 22, "rain": 15}
    assert screen.wx["tomorrow"]["max"] == 17
    assert api.describe(61) == ("rain", "Pluie")
    assert rain_label(5)[0] == "Pas de pluie"
    assert rain_label(80)[0] == "Risque élevé"
    render(screen)
