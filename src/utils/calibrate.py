"""Guided touch calibration: tap 4 crosses drawn on the screen, then save the mapping."""
from . import framebuffer, touch
from . import theme as t
from .canvas import Canvas
from .theme import font

MARGIN = 40
TARGETS = [(MARGIN, MARGIN), (t.W - MARGIN, MARGIN),
           (t.W - MARGIN, t.H - MARGIN), (MARGIN, t.H - MARGIN)]


def _show(step, message=None, color=t.WHITE):
    c = Canvas()
    c.text(240, 130, "Calibrage du tactile", font(24, True), t.WHITE, "mm")
    c.text(240, 170, message or f"Touchez la croix ({step + 1}/{len(TARGETS)})", font(18), color, "mm")
    if step is not None and step < len(TARGETS):
        x, y = TARGETS[step]
        c.line([(x - 18, y), (x + 18, y)], 3, t.TEAL)
        c.line([(x, y - 18), (x, y + 18)], 3, t.TEAL)
        c.dot(x, y, 5, t.RED)
    framebuffer.show(c.result())


def run():
    print("Touch calibration: tap each cross shown on the LCD.")
    stream = touch.events()
    raws = []
    for step in range(len(TARGETS)):
        _show(step)
        rx, ry, _, _ = next(stream)
        print(f"  target {step + 1}: raw x={rx} y={ry}", flush=True)
        raws.append((rx, ry))
    try:
        cal = touch.compute_calibration(raws, MARGIN)
    except ValueError as e:
        _show(None, "Echec, recommencez", t.RED)
        print("Calibration failed:", e)
        return 1
    touch.save_calibration(cal)
    _show(None, "Calibrage enregistré", t.GREEN)
    print("Saved", touch.CALIBRATION_FILE, cal)
    return 0
