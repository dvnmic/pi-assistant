"""Touchscreen taps with pixel coordinates, read from /dev/input (no extra dependency)."""
import os
import re
import struct
import time

from .. import config
from . import theme

EV_KEY, EV_ABS = 1, 3
BTN_TOUCH = 0x14A
X_CODES = (0x00, 0x35)  # ABS_X, ABS_MT_POSITION_X
Y_CODES = (0x01, 0x36)  # ABS_Y, ABS_MT_POSITION_Y
_EVENT = struct.Struct("llHHi")  # struct input_event (native size, 32/64-bit)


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


def to_pixels(raw_x, raw_y, x_range, y_range, cal=None):
    """Map raw touch coordinates to screen pixels using the TOUCH calibration."""
    cal = cal or config.TOUCH
    nx = (raw_x - x_range[0]) / max(1, x_range[1] - x_range[0])
    ny = (raw_y - y_range[0]) / max(1, y_range[1] - y_range[0])
    if cal.get("swap_xy"):
        nx, ny = ny, nx
    if cal.get("invert_x"):
        nx = 1 - nx
    if cal.get("invert_y"):
        ny = 1 - ny
    nx, ny = min(max(nx, 0), 1), min(max(ny, 0), 1)
    return nx * theme.W, ny * theme.H


def watch(on_tap, debounce=0.3):
    """Blocking: call on_tap(x, y) in pixels at each finger release. Run in a thread."""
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
                while True:
                    data = f.read(_EVENT.size)
                    if len(data) < _EVENT.size:
                        break
                    _, _, typ, code, val = _EVENT.unpack(data)
                    if typ == EV_ABS and code in X_CODES:
                        rx, x_range = val, ranges[code]
                    elif typ == EV_ABS and code in Y_CODES:
                        ry, y_range = val, ranges[code]
                    elif typ == EV_KEY and code == BTN_TOUCH and val == 0:
                        # Fire on release: the last reported position is the most reliable.
                        now = time.monotonic()
                        if now - last > debounce:
                            last = now
                            on_tap(*to_pixels(rx, ry, x_range, y_range))
        except OSError:
            time.sleep(5)
