#!/usr/bin/env python3
"""Dashboard LCD 3.5" : prochain tram + météo. Toucher l'écran = arrêt suivant.

Usage :
    python3 tram_lcd.py                 # écrit sur /dev/fb0 (sur le Pi)
    python3 tram_lcd.py --png out.png   # aperçu PNG avec données de démo (sur PC)
"""
import os
import sys
import threading
import time

from PIL import Image, ImageDraw, ImageFont

import config
import touch
import weather

try:
    from tram import next_trams
except ImportError:  # tram.py pas encore copié dans le dossier
    next_trams = None

W, H, S = 480, 320, 2  # dessin en 2x puis réduction (bords lisses)

_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
_REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]


def F(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size * S)
    return ImageFont.load_default()


BG, CARD, TEAL = (11, 16, 32), (22, 30, 56), (0, 184, 169)
WHITE, GREY, DIM = (240, 244, 255), (140, 150, 180), (90, 100, 130)
GREEN, ORANGE, RED = (60, 210, 120), (255, 170, 60), (255, 90, 90)
SUN, CLOUD, RAIN, SNOW = (255, 200, 60), (175, 185, 210), (90, 160, 255), (225, 235, 255)

f12, f12b, f14, f16 = F(_REG, 12), F(_BOLD, 12), F(_REG, 14), F(_REG, 16)
f20, f22b, f24, f34b = F(_REG, 20), F(_BOLD, 22), F(_REG, 24), F(_BOLD, 34)
f56b, f68b = F(_BOLD, 56), F(_BOLD, 68)


def render(stop, trams, err, wx, wx_err):
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)

    def R(box, r, fill):
        d.rounded_rectangle([v * S for v in box], radius=r * S, fill=fill)

    def T(x, y, s, font, fill, anchor="la"):
        d.text((x * S, y * S), s, font=font, fill=fill, anchor=anchor)

    def L(s, font):
        return d.textlength(s, font=font) / S

    def dot(x, y, r, fill):
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill)

    def line(pts, w, fill):
        d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, int(w * S)))

    def poly(pts, fill):
        d.polygon([(x * S, y * S) for x, y in pts], fill=fill)

    # ---------- icônes météo ----------
    def sun(cx, cy, s):
        import math
        dot(cx, cy, s * 0.5, SUN)
        for k in range(8):
            a = k * math.pi / 4
            line([(cx + math.cos(a) * s * 0.7, cy + math.sin(a) * s * 0.7),
                  (cx + math.cos(a) * s * 0.95, cy + math.sin(a) * s * 0.95)], 2.5, SUN)

    def cloud(cx, cy, s, col=CLOUD):
        dot(cx - s * 0.45, cy + s * 0.1, s * 0.38, col)
        dot(cx + s * 0.05, cy - s * 0.2, s * 0.5, col)
        dot(cx + s * 0.5, cy + s * 0.12, s * 0.36, col)
        R((cx - s * 0.45, cy + s * 0.1, cx + s * 0.5, cy + s * 0.48), s * 0.18, col)

    def icon(kind, cx, cy, s):
        if kind == "sun":
            sun(cx, cy, s)
        elif kind == "partly":
            sun(cx - s * 0.3, cy - s * 0.3, s * 0.7)
            cloud(cx + s * 0.1, cy + s * 0.15, s * 0.85)
        elif kind == "cloud":
            cloud(cx, cy, s)
        elif kind == "fog":
            for i in range(3):
                line([(cx - s * 0.8, cy - s * 0.4 + i * s * 0.4),
                      (cx + s * 0.8, cy - s * 0.4 + i * s * 0.4)], 3, CLOUD)
        elif kind == "rain":
            cloud(cx, cy - s * 0.2, s * 0.9, (140, 150, 180))
            for i in range(3):
                x = cx - s * 0.4 + i * s * 0.4
                line([(x, cy + s * 0.45), (x - s * 0.15, cy + s * 0.85)], 2.5, RAIN)
        elif kind == "snow":
            cloud(cx, cy - s * 0.2, s * 0.9, (140, 150, 180))
            for i in range(3):
                dot(cx - s * 0.4 + i * s * 0.4, cy + s * 0.65, 2.5, SNOW)
        elif kind == "storm":
            cloud(cx, cy - s * 0.2, s * 0.9, (110, 120, 150))
            poly([(cx + s * 0.1, cy + s * 0.3), (cx - s * 0.25, cy + s * 0.7),
                  (cx - s * 0.02, cy + s * 0.7), (cx - s * 0.15, cy + s * 1.05),
                  (cx + s * 0.3, cy + s * 0.55), (cx + s * 0.05, cy + s * 0.55)], SUN)

    # ---------- en-tête avec icône de tram ----------
    R((0, 0, W, 62), 0, CARD)
    x, y = 14, 14
    line([(x, y + 3), (x + 48, y + 3)], 1.5, DIM)
    line([(x + 16, y + 11), (x + 24, y + 3), (x + 32, y + 11)], 2, GREY)
    R((x + 2, y + 10, x + 46, y + 30), 6, TEAL)
    for i in range(4):
        R((x + 6 + i * 10, y + 14, x + 14 + i * 10, y + 21), 2, (200, 235, 255))
    dot(x + 12, y + 33, 3.5, WHITE)
    dot(x + 36, y + 33, 3.5, WHITE)
    T(74, 8, stop["name"], f22b, WHITE)
    T(74, 35, "\u2192  " + stop["dest"], f16, GREY)
    T(466, 12, time.strftime("%H:%M"), f22b, WHITE, "ra")

    # ---------- prochain tram ----------
    now = time.time()
    upcoming = [t for t in trams if t[0] > now - 30]
    R((12, 72, 468, 180), 14, CARD)
    R((12, 72, 20, 180), 4, TEAL)
    if not upcoming:
        T(240, 126, "No tram found", f24, GREY, "mm")
    else:
        t, _, live = upcoming[0][:3]
        m = max(0, round((t - now) / 60))
        if m == 0:
            T(36, 84, "NOW", f68b, GREEN)
        else:
            T(36, 84, str(m), f68b, WHITE)
            T(36 + L(str(m), f68b) + 10, 150, "min", f24, GREY, "ls")
        T(452, 90, "Departs", f14, GREY, "ra")
        T(452, 106, time.strftime("%H:%M", time.localtime(t)), f34b, WHITE, "ra")
        label, col = ("LIVE", GREEN) if live else ("TIMETABLE", ORANGE)
        w = L(label, f12b) + 20
        R((452 - w, 148, 452, 170), 11, col)
        T(452 - w / 2, 159, label, f12b, BG, "mm")

    # ---------- météo ----------
    R((12, 190, 468, 298), 14, CARD)
    if wx:
        kind, text = weather.describe(wx["code"])
        icon(kind, 62, 232, 34)
        T(112, 196, f"{wx['temp']}\u00b0", f56b, WHITE)
        T(112, 268, text, f16, GREY)
        T(452, 206, f"{wx['max']}\u00b0 / {wx['min']}\u00b0", f24, WHITE, "ra")
        T(452, 244, f"Rain {wx['rain']}%", f20, RAIN if wx["rain"] >= 40 else GREY, "ra")
    else:
        T(240, 244, "Weather unavailable", f20, GREY, "mm")

    # ---------- pied de page ----------
    problem = err or wx_err
    if problem:
        T(12, 308, f"offline: {problem}"[:46], f12, RED, "lm")
    else:
        T(12, 308, f"updated {time.strftime('%H:%M:%S')}", f12, DIM, "lm")
    n = len(config.STOPS)
    for i in range(n):
        dot(W - 14 - (n - 1 - i) * 12, 308, 3.5, TEAL if config.STOPS[i] is stop else DIM)
    return img.resize((W, H), Image.LANCZOS)


def to_fb(img):
    raw = bytearray()
    for r, g, b in img.getdata():
        raw += (((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)).to_bytes(2, "little")
    with open("/dev/fb0", "wb") as fb:
        fb.write(raw)


# ---------- état partagé + threads ----------
class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.idx = 0
        self.trams = {}   # idx -> liste de (timestamp, _, live)
        self.errs = {}    # idx -> message d'erreur
        self.wx = None
        self.wx_err = None
        self.version = 0
        self.changed = threading.Event()
        self.refresh_now = threading.Event()

    def bump(self):
        self.version += 1
        self.changed.set()


def tram_worker(st):
    while True:
        for i, stop in enumerate(config.STOPS):
            try:
                if next_trams is None:
                    raise RuntimeError("tram.py missing")
                res = next_trams(3, **stop["kwargs"])
                with st.lock:
                    st.trams[i], st.errs[i] = res, None
            except Exception as e:
                with st.lock:
                    st.errs[i] = str(e)
        st.bump()
        st.refresh_now.wait(config.TRAM_REFRESH)
        st.refresh_now.clear()


def weather_worker(st):
    while True:
        try:
            wx = weather.get_weather(config.LAT, config.LON)
            with st.lock:
                st.wx, st.wx_err = wx, None
        except Exception as e:
            with st.lock:
                st.wx_err = str(e)
        st.bump()
        time.sleep(config.WEATHER_REFRESH)


def on_tap(st):
    with st.lock:
        st.idx = (st.idx + 1) % len(config.STOPS)
    st.bump()


def draw(st):
    with st.lock:
        i = st.idx
        return render(config.STOPS[i], st.trams.get(i, []), st.errs.get(i), st.wx, st.wx_err)


def demo(path):
    now = time.time()
    st = State()
    st.trams[0] = [(now + 240, "", True), (now + 720, "", False), (now + 1200, "", False)]
    st.wx = {"temp": 18, "code": 2, "min": 11, "max": 22, "rain": 20}
    root, ext = os.path.splitext(path)
    for i in range(len(config.STOPS)):
        st.idx = i
        draw(st).save(f"{root}_{i}{ext}")
    print("preview ->", f"{root}_*{ext}")


def main():
    if "--png" in sys.argv:
        demo(sys.argv[sys.argv.index("--png") + 1])
        return
    st = State()
    threading.Thread(target=tram_worker, args=(st,), daemon=True).start()
    threading.Thread(target=weather_worker, args=(st,), daemon=True).start()
    threading.Thread(target=touch.watch, args=(lambda: on_tap(st),), daemon=True).start()
    last = None
    while True:
        st.changed.wait(1)
        st.changed.clear()
        key = (st.idx, st.version, time.strftime("%H:%M"))
        if key != last:
            last = key
            to_fb(draw(st))


if __name__ == "__main__":
    main()
