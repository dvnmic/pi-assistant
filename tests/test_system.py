from src.system import stats
from src.system.screen import SystemScreen, level_color
from src.utils import theme as t
from tests.helpers import cfg, render


def test_screen_collects_stats_and_renders(monkeypatch):
    monkeypatch.setattr(stats, "cpu_temp", lambda: 52.0)
    monkeypatch.setattr(stats, "memory", lambda: (600, 1900))
    monkeypatch.setattr(stats, "disk", lambda: (6.0, 30.0))
    monkeypatch.setattr(stats, "uptime_seconds", lambda: 90061)
    monkeypatch.setattr(stats, "ip_address", lambda: "192.168.1.42")
    screen = SystemScreen(cfg("system"))
    screen.update()

    assert screen.data["temp"] == 52.0 and screen.data["ip"] == "192.168.1.42"
    render(screen)


def test_missing_values_render_as_placeholders(monkeypatch):
    for name in ("cpu_temp", "memory", "disk", "uptime_seconds", "ip_address"):
        monkeypatch.setattr(stats, name, lambda: None)
    screen = SystemScreen(cfg("system"))
    screen.update()
    render(screen)  # e.g. on Windows: no /proc, no /sys


def test_helpers():
    assert stats.format_uptime(90061) == "1 j 1 h"
    assert stats.format_uptime(3 * 3600 + 5 * 60) == "3 h 05"
    assert stats.format_uptime(42 * 60) == "42 min"
    assert level_color(10) == t.GREEN and level_color(80) == t.ORANGE and level_color(95) == t.RED
