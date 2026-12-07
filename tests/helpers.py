"""Shared helpers for the screen tests."""
from src import config
from src.utils.canvas import Canvas


def cfg(kind):
    """The config entry of a screen type, as listed in config.SCREENS."""
    return next(c for c in config.SCREENS if c["type"] == kind)


def render(screen):
    """Render a screen and check it produced a full-size frame (catches drawing crashes)."""
    c = Canvas()
    screen.render(c)
    img = c.result()
    assert img.size == (480, 320)
    return img
