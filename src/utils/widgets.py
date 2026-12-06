"""Shared UI pieces: header with clock, footer with page dots, buttons."""
import time

from . import theme as t
from .theme import font


def header(c, title, subtitle, icon=None):
    """Draw the top bar. `icon(c)` draws an icon on the left (0..66 px); text shifts right."""
    c.rect((0, 0, t.W, 62), 0, t.CARD)
    if icon:
        icon(c)
    x = 74 if icon else 14
    c.text(x, 8, title, font(22, True), t.WHITE)
    c.text(x, 35, subtitle, font(16), t.GREY)
    c.text(466, 12, time.strftime("%H:%M"), font(22, True), t.WHITE, "ra")


def footer(c, error, status, index, count):
    """Bottom line: error (red) or status text on the left, page dots on the right."""
    f = font(12)
    if error:
        c.text(12, 308, f"hors ligne: {error}"[:46], f, t.RED, "lm")
    elif status:
        c.text(12, 308, status, f, t.DIM, "lm")
    for i in range(count):
        c.dot(t.W - 14 - (count - 1 - i) * 12, 308, 3.5, t.TEAL if i == index else t.DIM)


def button(c, box, label, color, text_color=t.BG, size=24):
    """Draw a big rounded button; returns its box so the caller can hit-test taps."""
    c.rect(box, 16, color)
    c.text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, label, font(size, True), text_color, "mm")
    return box


def hit(box, x, y, pad=0):
    """True if (x, y) is inside `box`, grown by `pad` pixels on each side (fat-finger margin)."""
    return (box is not None and box[0] - pad <= x <= box[2] + pad
            and box[1] - pad <= y <= box[3] + pad)
