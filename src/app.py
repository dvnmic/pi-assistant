"""Boucle principale : écrans, threads de mise à jour, tactile, affichage."""
import os
import sys
import threading
import time

from . import config
from .tram.screen import TramScreen
from .utils import framebuffer, touch
from .utils.canvas import Canvas
from .utils.widgets import footer
from .weather.screen import WeatherScreen

SCREEN_TYPES = {"tram": TramScreen, "weather": WeatherScreen}


class App:
    def __init__(self):
        self.screens = [SCREEN_TYPES[c["type"]](c) for c in config.SCREENS]
        self.idx = 0
        self.version = 0
        self.changed = threading.Event()

    def bump(self):
        self.version += 1
        self.changed.set()

    def draw(self):
        s = self.screens[self.idx]
        c = Canvas()
        s.render(c)
        footer(c, s.error, s.updated, self.idx, len(self.screens))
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
                    self.bump()
            time.sleep(1)

    def on_tap(self):
        self.idx = (self.idx + 1) % len(self.screens)
        self.bump()

    def run(self):
        threading.Thread(target=self.updater, daemon=True).start()
        threading.Thread(target=touch.watch, args=(self.on_tap,), daemon=True).start()
        last = None
        while True:
            self.changed.wait(1)
            self.changed.clear()
            key = (self.idx, self.version, time.strftime("%H:%M"))
            if key != last:
                last = key
                framebuffer.show(self.draw())


def preview(path):
    """Un PNG par écran, avec des données de démo (sans réseau ni Pi)."""
    app = App()
    root, ext = os.path.splitext(path)
    for i, s in enumerate(app.screens):
        s.demo()
        app.idx = i
        app.draw().save(f"{root}_{i}_{s.name.lower().replace(' ', '')}{ext}")
    print("aperçus ->", f"{root}_*{ext}")


def main():
    if "--png" in sys.argv:
        preview(sys.argv[sys.argv.index("--png") + 1])
    else:
        App().run()
