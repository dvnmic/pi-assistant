"""Kitchen timer: +1/+5/+10 min buttons, start/pause, clear, alarm when done."""
import math
import time

from ..utils import theme as t
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import button, header, hit
from ..utils.alarm import Alarm

MAX_SECONDS = 99 * 60
ADD_BUTTONS = [((12, 182, 156, 230), "+1 min", 60),
               ((168, 182, 312, 230), "+5 min", 300),
               ((324, 182, 468, 230), "+10 min", 600)]
MAIN_BUTTON = (12, 240, 312, 296)
CLEAR_BUTTON = (324, 240, 468, 296)
STOP_BUTTON = (12, 182, 468, 296)  # replaces the others when the timer is finished
PAD = (50, 62, 104)  # neutral button color
TAP_MARGIN = 4       # extra pixels around a button that still count as a tap


def timer_icon(c):
    c.dot(36, 33, 17, t.TEAL)
    c.dot(36, 33, 13, t.CARD)
    c.line([(36, 33), (36, 24)], 2.5, t.WHITE)
    c.line([(36, 33), (43, 37)], 2.5, t.WHITE)
    c.rect((32, 12, 40, 16), 2, t.TEAL)


def fmt(seconds):
    h, m, s = seconds // 3600, seconds % 3600 // 60, seconds % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


class TimerScreen(Screen):
    refresh = 1  # the countdown is checked every second, even when another screen is shown

    def __init__(self, cfg):
        super().__init__(cfg)
        self.left = 0          # seconds left while idle/paused
        self.end = None        # timestamp the timer ends at while running
        self.paused = False    # True when stopped by the user with time left
        self.finished = False
        self.alarm = Alarm()

    # --- state ---
    @property
    def running(self):
        return self.end is not None

    def remaining(self):
        if self.running:
            return max(0, math.ceil(self.end - time.time()))
        return self.left

    @property
    def ticks(self):
        return self.running or self.finished

    @property
    def attention(self):
        return self.finished

    def status_text(self):
        return ""

    def update(self):
        if self.running and time.time() >= self.end:
            self.end, self.left, self.finished = None, 0, True
            self.alarm.start()

    # --- actions ---
    def _add(self, seconds):
        if self.running:
            self.end = min(self.end + seconds, time.time() + MAX_SECONDS)
        else:
            self.left = min(self.left + seconds, MAX_SECONDS)

    def _toggle(self):
        if self.running:  # pause
            self.left, self.end, self.paused = self.remaining(), None, True
        elif self.left > 0:  # start / resume
            self.end, self.paused = time.time() + self.left, False

    def _clear(self):
        self.left, self.end, self.paused, self.finished = 0, None, False, False
        self.alarm.stop()

    def on_tap(self, x, y):
        if self.finished:
            if hit(STOP_BUTTON, x, y, TAP_MARGIN):
                self._clear()
                return True
            return False
        for box, _, seconds in ADD_BUTTONS:
            if hit(box, x, y, TAP_MARGIN):
                self._add(seconds)
                return True
        if hit(MAIN_BUTTON, x, y, TAP_MARGIN):
            self._toggle()
            return True
        if hit(CLEAR_BUTTON, x, y, TAP_MARGIN):
            self._clear()
            return True
        return False

    def demo(self):
        self.left = 5 * 60
        self.updated = time.time()

    # --- drawing ---
    def render(self, c):
        header(c, self.cfg["name"], "Minuteur de cuisine", timer_icon)
        c.rect((12, 72, 468, 172), 14, t.CARD)

        if self.finished:
            blink = int(time.time()) % 2 == 0
            c.text(240, 122, "TERMINÉ !", font(56, True), t.RED if blink else t.WHITE, "mm")
            button(c, STOP_BUTTON, "ARRÊTER L'ALARME", t.RED, t.WHITE)
            return

        left = self.remaining()
        if self.running:
            color, note = t.WHITE, None
        elif self.paused:
            color, note = t.ORANGE, "EN PAUSE"
        elif left > 0:
            color, note = t.WHITE, None
        else:
            color, note = t.DIM, "Ajoute du temps"
        c.text(240, 112, fmt(left), font(72, True), color, "mm")
        if note:
            c.text(240, 156, note, font(14), t.GREY, "mm")

        for box, label, _ in ADD_BUTTONS:
            button(c, box, label, PAD, t.WHITE, 20)
        if self.running:
            button(c, MAIN_BUTTON, "PAUSE", t.ORANGE, t.BG, 22)
        elif left > 0:
            button(c, MAIN_BUTTON, "REPRENDRE" if self.paused else "DÉMARRER", t.GREEN, t.BG, 22)
        else:
            button(c, MAIN_BUTTON, "DÉMARRER", t.DIM, t.GREY, 22)
        button(c, CLEAR_BUTTON, "EFFACER", PAD, t.WHITE, 20)
