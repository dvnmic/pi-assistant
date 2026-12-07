"""Main loop: screens, update thread, touch handling, display."""
import os
import sys
import threading
import time

from . import config
from .agenda.screen import AgendaScreen
from .clock.screen import ClockScreen
from .live.screen import LiveScreen
from .memos.screen import MemosScreen
from .system.screen import SystemScreen
from .timer.screen import TimerScreen
from .tram.screen import TramScreen
from .utils import calibrate, framebuffer, theme, touch
from .utils.canvas import Canvas
from .utils.widgets import footer
from .weather.screen import WeatherScreen

SCREEN_TYPES = {
    "tram": TramScreen, "weather": WeatherScreen, "clock": ClockScreen, "agenda": AgendaScreen,
    "timer": TimerScreen, "memos": MemosScreen, "live": LiveScreen, "system": SystemScreen,
}


class App:
    def __init__(self, entries=None):
        entries = config.SCREENS if entries is None else entries
        # Hidden screens are not created at all: no update thread, no fetch, no attention jump.
        self.screens = [SCREEN_TYPES[c["type"]](c) for c in entries if not c.get("hidden")]
        if not self.screens:
            raise SystemExit("config.SCREENS: every screen is hidden")
        self.idx = 0
        self.version = 0
        self.changed = threading.Event()
        self._attention = {id(s): None for s in self.screens}
        self._last_key = None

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
    def _worker(self, s):
        """Update loop of one screen. One thread per screen, so a slow network screen (first GTFS
        download, timeouts) never delays the others (e.g. the timer alarm)."""
        while True:
            try:
                s.update()
                s.error, s.updated = None, time.time()
            except Exception as e:
                if str(e) != s.error:
                    print(f"[{s.cfg['type']}] update failed: {e}", flush=True)
                s.error = str(e)
            if s is self.current:
                self.bump()
            time.sleep(s.refresh)

    def check_attention(self):
        """Jump to a screen whose attention value just changed to something truthy: a timer that
        finished (False -> True), or a new memo then another one (each has its own token)."""
        for i, s in enumerate(self.screens):
            att = s.attention
            if att and att != self._attention[id(s)]:
                self.idx = i
                self.bump()
            self._attention[id(s)] = att

    def updater(self):
        for s in self.screens:
            threading.Thread(target=self._worker, args=(s,), daemon=True).start()
        while True:
            self.check_attention()
            time.sleep(0.5)

    def on_tap(self, x, y):
        try:
            consumed = self.current.on_tap(x, y)  # a button may consume the tap
        except Exception as e:  # never let a screen bug kill the touch thread
            print(f"[{self.current.cfg['type']}] tap failed: {e}", flush=True)
            consumed = True
        action = "button"
        if not consumed:
            # Left half = previous screen, right half = next screen
            step = -1 if x < theme.W / 2 else 1
            self.idx = (self.idx + step) % len(self.screens)
            action = "previous screen" if step < 0 else "next screen"
        print(f"tap ({x:.0f},{y:.0f}) -> {action}", flush=True)
        self.bump()

    def needs_redraw(self):
        """True when something visible changed since the last call (screen, data, clock)."""
        clock = time.strftime("%H:%M:%S" if self.current.ticks else "%H:%M")
        key = (self.idx, self.version, clock)
        changed = key != self._last_key
        self._last_key = key
        return changed

    def run(self):
        threading.Thread(target=self.updater, daemon=True).start()
        threading.Thread(target=touch.watch, args=(self.on_tap,), daemon=True).start()
        while True:
            self.changed.wait(1)
            self.changed.clear()
            if self.needs_redraw():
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


def window(scale=2, duration=None, app=None):
    """Desktop simulator (Windows/macOS/Linux): the LCD in a window, mouse click = tap.

    Left/Right arrow keys tap the left/right half of the screen. `duration` (seconds) closes
    the window automatically (used by tests).
    """
    import tkinter as tk
    from PIL import Image, ImageTk

    app = app or App()
    threading.Thread(target=app.updater, daemon=True).start()
    root = tk.Tk()
    root.title("pi-home (simulator)")
    root.resizable(False, False)
    label = tk.Label(root, bd=0)
    label.pack()

    def redraw():
        if app.needs_redraw():
            img = app.draw().resize((theme.W * scale, theme.H * scale), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            label.configure(image=photo)
            label.image = photo  # keep a reference, or Tk garbage-collects it
        root.after(100, redraw)

    label.bind("<Button-1>", lambda e: app.on_tap(e.x / scale, e.y / scale))
    root.bind("<Left>", lambda e: app.on_tap(theme.W * 0.1, theme.H * 0.5))
    root.bind("<Right>", lambda e: app.on_tap(theme.W * 0.9, theme.H * 0.5))
    if duration:
        root.after(int(duration * 1000), root.destroy)
    redraw()
    root.mainloop()
    return app


def main():
    if "--png" in sys.argv:
        preview(sys.argv[sys.argv.index("--png") + 1])
    elif "--window" in sys.argv:
        window()
    elif "--touch-test" in sys.argv:
        touch_test()
    elif "--calibrate" in sys.argv:
        sys.exit(calibrate.run())
    else:
        App().run()
