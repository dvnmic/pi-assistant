"""Base class for a dashboard screen."""
import time


class Screen:
    refresh = 60  # seconds between two update() calls

    def __init__(self, cfg):
        self.cfg = cfg
        self.name = cfg["name"]
        self.error = None    # last error message (None when everything is fine)
        self.updated = None  # timestamp of the last successful update()

    @property
    def ticks(self):
        """True when the screen must be redrawn every second (e.g. a running timer)."""
        return False

    @property
    def attention(self):
        """True when the screen needs the user now (e.g. timer finished): the app jumps to it."""
        return False

    def update(self):
        """Fetch data (network...). Runs in a worker thread and may raise."""
        raise NotImplementedError

    def render(self, c):
        """Draw the screen on Canvas `c` (the footer is drawn by the app)."""
        raise NotImplementedError

    def on_tap(self, x, y):
        """Handle a tap at pixel (x, y). Return True if consumed (e.g. a button),
        False to let the app switch to the next screen."""
        return False

    def status_text(self):
        """Text shown at the bottom left of the footer."""
        if self.updated is None:
            return "chargement..."
        return f"mis à jour {time.strftime('%H:%M:%S', time.localtime(self.updated))}"

    def demo(self):
        """Fill the screen with fake data (PNG preview without network or Pi)."""
