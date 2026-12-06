"""Touchscreen taps with pixel coordinates, read from /dev/input (no extra dependency).

Raw coordinates are mapped to pixels with, in order of priority:
1. `touch_calibration.json` (created by `python -m src --calibrate`),
2. the `TOUCH` flags in config.py (swap/invert) over the range reported by the device.
"""
import json
import os
import re
import struct
import time
from pathlib import Path

from .. import config
from . import theme

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
BTN_TOUCH = 0x14A
X_CODES = (0x00, 0x35)  # ABS_X, ABS_MT_POSITION_X
Y_CODES = (0x01, 0x36)  # ABS_Y, ABS_MT_POSITION_Y
_EVENT = struct.Struct("llHHi")  # struct input_event (native size, 32/64-bit)

CALIBRATION_FILE = Path(__file__).resolve().parents[2] / "touch_calibration.json"
_calibration = "unloaded"


def load_calibration():
    global _calibration
    if _calibration == "unloaded":
        try:
            _calibration = json.loads(CALIBRATION_FILE.read_text())
        except (OSError, ValueError):
            _calibration = None
    return _calibration


def save_calibration(cal):
    global _calibration
    CALIBRATION_FILE.write_text(json.dumps(cal, indent=2))
    _calibration = cal


def find_device():
    if os.environ.get("TOUCH_DEVICE"):
        return os.environ["TOUCH_DEVICE"]
    try:
        with open("/proc/bus/input/devices") as f:
            blocks = f.read().split("\n\n")
    except OSError:
        return None
    for b in blocks:
        if re.search(r"touch|ads7846|xpt2046|goodix|stmpe", b, re.I):
            m = re.search(r"event(\d+)", b)
            if m:
                return f"/dev/input/event{m.group(1)}"
    return None


def _abs_range(fd, code):
    """(min, max) of an absolute axis via EVIOCGABS; falls back to a 12-bit range."""
    try:
        import fcntl
        req = (2 << 30) | (24 << 16) | (ord("E") << 8) | (0x40 + code)
        _, lo, hi, _, _, _ = struct.unpack("6i", fcntl.ioctl(fd, req, bytes(24)))
        if hi > lo:
            return lo, hi
    except Exception:
        pass
    return 0, 4095


def to_pixels(raw_x, raw_y, x_range=(0, 4095), y_range=(0, 4095), cal=None, flags=None):
    """Map raw touch coordinates to screen pixels."""
    cal = cal if cal is not None else load_calibration()
    if cal:
        raw = {"x": raw_x, "y": raw_y}
        nx = (raw[cal["x"]["axis"]] - cal["x"]["a"]) / (cal["x"]["b"] - cal["x"]["a"])
        ny = (raw[cal["y"]["axis"]] - cal["y"]["a"]) / (cal["y"]["b"] - cal["y"]["a"])
    else:
        flags = flags or config.TOUCH
        nx = (raw_x - x_range[0]) / max(1, x_range[1] - x_range[0])
        ny = (raw_y - y_range[0]) / max(1, y_range[1] - y_range[0])
        if flags.get("swap_xy"):
            nx, ny = ny, nx
        if flags.get("invert_x"):
            nx = 1 - nx
        if flags.get("invert_y"):
            ny = 1 - ny
    nx, ny = min(max(nx, 0), 1), min(max(ny, 0), 1)
    return nx * theme.W, ny * theme.H


def compute_calibration(raws, margin):
    """Build a calibration from raw taps on 4 targets: TL, TR, BR, BL (inset by `margin` px).

    Detects swapped axes, inverted axes and the real raw range from the taps alone.
    """
    tl, tr, br, bl = raws
    # Moving right on screen (TL -> TR) changes the raw axis that drives screen X
    ax = "x" if abs(tr[0] - tl[0]) >= abs(tr[1] - tl[1]) else "y"
    ay = "y" if ax == "x" else "x"
    i, j = (0, 1) if ax == "x" else (1, 0)  # tuple index of the axis driving screen X / Y

    left, right = (tl[i] + bl[i]) / 2, (tr[i] + br[i]) / 2
    top, bottom = (tl[j] + tr[j]) / 2, (bl[j] + br[j]) / 2
    if abs(right - left) < 50 or abs(bottom - top) < 50:
        raise ValueError("taps too close to each other, calibration failed")

    # Targets are inset by `margin`: extrapolate to the real screen edges
    px = (right - left) / (theme.W - 2 * margin)
    py = (bottom - top) / (theme.H - 2 * margin)
    return {
        "x": {"axis": ax, "a": left - px * margin, "b": right + px * margin},
        "y": {"axis": ay, "a": top - py * margin, "b": bottom + py * margin},
    }


def _median(samples):
    """Per-axis median of (x, y) samples; None when empty."""
    if not samples:
        return None
    xs, ys = sorted(p[0] for p in samples), sorted(p[1] for p in samples)
    return xs[len(xs) // 2], ys[len(ys) // 2]


def events(debounce=0.3):
    """Blocking generator: yields (raw_x, raw_y, x_range, y_range) once per tap, at finger release.

    The position is the median of all samples reported while the finger is down: on resistive
    screens the very last sample before release is often wrong, so it is not used on its own.
    """
    last = 0.0
    while True:
        path = find_device()
        if not path:
            time.sleep(5)  # touchscreen not (yet) detected
            continue
        try:
            with open(path, "rb", buffering=0) as f:
                fd = f.fileno()
                ranges = {c: _abs_range(fd, c) for c in X_CODES + Y_CODES}
                rx = ry = 0
                x_range, y_range = ranges[X_CODES[0]], ranges[Y_CODES[0]]
                down, samples = False, []
                while True:
                    data = f.read(_EVENT.size)
                    if len(data) < _EVENT.size:
                        break
                    _, _, typ, code, val = _EVENT.unpack(data)
                    if typ == EV_ABS and code in X_CODES:
                        rx, x_range = val, ranges[code]
                    elif typ == EV_ABS and code in Y_CODES:
                        ry, y_range = val, ranges[code]
                    elif typ == EV_SYN and code == 0:
                        if down:
                            samples.append((rx, ry))  # one sample per report
                    elif typ == EV_KEY and code == BTN_TOUCH:
                        if val == 1:
                            down, samples = True, []
                        elif val == 0:
                            point = _median(samples) or (rx, ry)
                            down, samples = False, []
                            now = time.monotonic()
                            if now - last > debounce:
                                last = now
                                yield point[0], point[1], x_range, y_range
        except OSError:
            time.sleep(5)


def watch(on_tap):
    """Blocking: call on_tap(x, y) in pixels at each tap. Run in a thread."""
    for rx, ry, x_range, y_range in events():
        on_tap(*to_pixels(rx, ry, x_range, y_range))
