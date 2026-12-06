"""Détection d'un toucher sur l'écran, sans dépendance (lecture de /dev/input)."""
import os
import re
import struct
import time

BTN_TOUCH = 0x14A
EV_KEY = 1
_EVENT = struct.Struct("llHHi")  # struct input_event (taille native 32/64 bits)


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


def watch(on_tap, debounce=0.4):
    """Bloquant : appelle on_tap() à chaque appui. À lancer dans un thread."""
    last = 0.0
    while True:
        path = find_device()
        if not path:
            time.sleep(5)  # écran tactile pas (encore) détecté
            continue
        try:
            with open(path, "rb", buffering=0) as f:
                while True:
                    data = f.read(_EVENT.size)
                    if len(data) < _EVENT.size:
                        break
                    _, _, typ, code, val = _EVENT.unpack(data)
                    if typ == EV_KEY and code == BTN_TOUCH and val == 1:
                        now = time.monotonic()
                        if now - last > debounce:
                            last = now
                            on_tap()
        except OSError:
            time.sleep(5)
