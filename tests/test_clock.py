import datetime as dt

from src.clock import saint
from src.clock.screen import ClockScreen
from src.utils.dates import long_date
from tests.helpers import cfg, render


def test_saint_is_fetched_once_a_day_and_clock_survives_offline(monkeypatch):
    calls = []
    monkeypatch.setattr(saint, "get_saint", lambda: calls.append(1) or "Saint Nicolas de Myre")
    screen = ClockScreen(cfg("clock"))
    screen.update()
    screen.update()  # same day: no second request
    assert screen.saint == "Saint Nicolas de Myre"
    assert len(calls) == 1
    render(screen)

    def offline():
        raise OSError("no network")

    monkeypatch.setattr(saint, "get_saint", offline)
    fresh = ClockScreen(cfg("clock"))
    fresh.update()  # must not raise
    assert fresh.saint is None
    render(fresh)


def test_french_long_date():
    assert long_date(dt.date(2026, 12, 1)) == "Mardi 1er décembre 2026"
    assert long_date(dt.date(2026, 8, 15)) == "Samedi 15 août 2026"
