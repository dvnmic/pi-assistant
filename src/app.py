"""Main loop: screens, update thread, touch handling, display."""
import os
import sys
import threading
import time

from . import config
from .live.screen import LiveScreen
from .tram.screen import TramScreen
from .utils import calibrate, framebuffer, touch
from .utils.canvas import Canvas
from .utils.widgets import footer
from .weather.screen import WeatherScreen

SCREEN_TYPES = {"tram": TramScreen, "weather": WeatherScreen, "live": LiveScreen}


class App:
    def __init__(self):
        self.screens = [SCREEN_TYPES[c["type"]](c) for c in config.SCREENS]
        self.idx = 0
        self.version = 0
        self.changed = threading.Event()

    @property
    def current(self):
        return self.screens[self.idx]

    def bump(self):
        self.version += 1
        self.changed.set()

    def draw(self):
        s = self.current
        c = Canvas()
        s.render(c)
        footer(c, s.error, s.status_text(), self.idx, len(self.screens))
        return c.result()

    # --- threads ---
    def updater(self):
        due = {id(s): 0.0 for s in self.screens}
        while True:
            for s in self.screens:
                if time.time() >= due[id(s)]:
                    try:
                        s.update()
                        s.error, s.updated = None, time.time()
                    except Exception as e:
                        s.error = str(e)
                    due[id(s)] = time.time() + s.refresh
                    if s is self.current:
                        self.bump()
            time.sleep(1)

    def on_tap(self, x, y):
        consumed = self.current.on_tap(x, y)  # a button may consume the tap
        print(f"tap ({x:.0f},{y:.0f}) on '{self.current.cfg['type']}' ->",
              "button" if consumed else "next screen", flush=True)
        if not consumed:
            self.idx = (self.idx + 1) % len(self.screens)
        self.bump()

    def run(self):
        threading.Thread(target=self.updater, daemon=True).start()
        threading.Thread(target=touch.watch, args=(self.on_tap,), daemon=True).start()
        last = None
        while True:
            self.changed.wait(1)
            self.changed.clear()
            clock = time.strftime("%H:%M:%S" if self.current.ticks else "%H:%M")
            key = (self.idx, self.version, clock)
            if key != last:
                last = key
                framebuffer.show(self.draw())


def preview(path):
    """Write one PNG per screen with demo data (no network, no Pi needed)."""
    app = App()
    root, ext = os.path.splitext(path)
    for i, s in enumerate(app.screens):
        s.demo()
        app.idx = i
        app.draw().save(f"{root}_{i}_{s.cfg['type']}{ext}")
    print("previews ->", f"{root}_*{ext}")


def touch_test():
    """Print raw and pixel coordinates of each tap, to check the touch mapping."""
    print("Tap the screen corners (Ctrl+C to quit). Expected: top-left ~(0,0), bottom-right ~(480,320).")
    for rx, ry, x_range, y_range in touch.events():
        x, y = touch.to_pixels(rx, ry, x_range, y_range)
        print(f"raw=({rx},{ry}) ranges=({x_range},{y_range}) -> pixel x={x:.0f} y={y:.0f}", flush=True)


def main():
    if "--png" in sys.argv:
        preview(sys.argv[sys.argv.index("--png") + 1])
    elif "--touch-test" in sys.argv:
        touch_test()
    elif "--calibrate" in sys.argv:
        sys.exit(calibrate.run())
    else:
        App().run()
