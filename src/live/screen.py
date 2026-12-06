"""Live screen: start/stop the YouTube stream with the webcam."""
import time

from .. import config
from ..utils import theme as t
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import button, header, hit
from .stream import Streamer, has_webcam

BUTTON = (40, 226, 440, 286)
TAP_MARGIN = 25  # extra pixels around the button that still count as a tap


def camera_icon(c, cx, cy, s, color, slash=False):
    c.rect((cx - s, cy - s * 0.6, cx + s * 0.55, cy + s * 0.6), s * 0.18, color)
    c.poly([(cx + s * 0.65, cy - s * 0.2), (cx + s, cy - s * 0.45),
            (cx + s, cy + s * 0.45), (cx + s * 0.65, cy + s * 0.2)], color)
    c.dot(cx - s * 0.2, cy, s * 0.28, t.CARD)
    if slash:
        c.line([(cx - s * 1.1, cy + s * 0.8), (cx + s * 1.1, cy - s * 0.8)], 5, t.RED)


class LiveScreen(Screen):
    refresh = config.LIVE_REFRESH

    def __init__(self, cfg):
        super().__init__(cfg)
        self.streamer = Streamer()
        self.cam = has_webcam()

    @property
    def ticks(self):
        return self.streamer.running  # redraw every second for the timer

    def status_text(self):
        return ""

    def update(self):
        self.streamer.poll()
        self.cam = has_webcam()

    @property
    def button(self):
        """Box of the active button, derived from state (not from the last render)."""
        return BUTTON if (self.streamer.running or self.cam) else None

    def on_tap(self, x, y):
        if not hit(self.button, x, y, TAP_MARGIN):
            return False
        if self.streamer.running:
            self.streamer.stop()
        elif self.cam:
            self.streamer.start()
        return True

    def demo(self):
        self.cam = True
        self.updated = time.time()

    def render(self, c):
        s = self.streamer
        running = s.running
        if running:
            subtitle = "En direct"
        elif self.cam:
            subtitle = "Webcam prête"
        else:
            subtitle = "Aucune webcam"
        header(c, self.cfg["name"], subtitle,
               lambda c: camera_icon(c, 36, 31, 17, t.RED if running else t.TEAL))
        c.rect((12, 72, 468, 298), 14, t.CARD)

        if running:
            e = int(s.elapsed())
            c.dot(190, 108, 8, t.RED)
            c.text(208, 108, "EN DIRECT", font(28, True), t.RED, "lm")
            c.text(240, 170, f"{e // 3600:02d}:{e % 3600 // 60:02d}:{e % 60:02d}",
                   font(56, True), t.WHITE, "mm")
            button(c, BUTTON, "ARRÊTER LE LIVE", t.RED, t.WHITE)
        elif not self.cam:
            camera_icon(c, 240, 130, 38, t.DIM, slash=True)
            c.text(240, 205, "Aucune webcam détectée", font(24, True), t.WHITE, "mm")
            c.text(240, 240, "Branche une webcam USB pour lancer le live", font(14), t.GREY, "mm")
        else:
            c.text(240, 108, "Lancer le live YouTube ?", font(28, True), t.WHITE, "mm")
            if s.last_error:
                c.text(240, 150, "Le live s'est arrêté :", font(14), t.ORANGE, "mm")
                c.text(240, 172, s.last_error[:52], font(12), t.GREY, "mm")
            else:
                c.text(240, 150, "Webcam détectée", font(16), t.GREEN, "mm")
            button(c, BUTTON, "LANCER LE LIVE", t.GREEN)
