"""Icônes météo dessinées avec des formes simples (pas d'image à installer)."""
import math

SUN, CLOUD, RAIN, SNOW = (255, 200, 60), (175, 185, 210), (90, 160, 255), (225, 235, 255)


def _sun(c, cx, cy, s):
    c.dot(cx, cy, s * 0.5, SUN)
    for k in range(8):
        a = k * math.pi / 4
        c.line([(cx + math.cos(a) * s * 0.7, cy + math.sin(a) * s * 0.7),
                (cx + math.cos(a) * s * 0.95, cy + math.sin(a) * s * 0.95)], 2.5, SUN)


def _cloud(c, cx, cy, s, col=CLOUD):
    c.dot(cx - s * 0.45, cy + s * 0.1, s * 0.38, col)
    c.dot(cx + s * 0.05, cy - s * 0.2, s * 0.5, col)
    c.dot(cx + s * 0.5, cy + s * 0.12, s * 0.36, col)
    c.rect((cx - s * 0.45, cy + s * 0.1, cx + s * 0.5, cy + s * 0.48), s * 0.18, col)


def draw(c, kind, cx, cy, s):
    if kind == "sun":
        _sun(c, cx, cy, s)
    elif kind == "partly":
        _sun(c, cx - s * 0.3, cy - s * 0.3, s * 0.7)
        _cloud(c, cx + s * 0.1, cy + s * 0.15, s * 0.85)
    elif kind == "cloud":
        _cloud(c, cx, cy, s)
    elif kind == "fog":
        for i in range(3):
            y = cy - s * 0.4 + i * s * 0.4
            c.line([(cx - s * 0.8, y), (cx + s * 0.8, y)], 3, CLOUD)
    elif kind == "rain":
        _cloud(c, cx, cy - s * 0.2, s * 0.9, (140, 150, 180))
        for i in range(3):
            x = cx - s * 0.4 + i * s * 0.4
            c.line([(x, cy + s * 0.45), (x - s * 0.15, cy + s * 0.85)], 2.5, RAIN)
    elif kind == "snow":
        _cloud(c, cx, cy - s * 0.2, s * 0.9, (140, 150, 180))
        for i in range(3):
            c.dot(cx - s * 0.4 + i * s * 0.4, cy + s * 0.65, 2.5, SNOW)
    elif kind == "storm":
        _cloud(c, cx, cy - s * 0.2, s * 0.9, (110, 120, 150))
        c.poly([(cx + s * 0.1, cy + s * 0.3), (cx - s * 0.25, cy + s * 0.7),
                (cx - s * 0.02, cy + s * 0.7), (cx - s * 0.15, cy + s * 1.05),
                (cx + s * 0.3, cy + s * 0.55), (cx + s * 0.05, cy + s * 0.55)], SUN)
