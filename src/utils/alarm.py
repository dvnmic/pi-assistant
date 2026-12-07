"""Beeping alarm played through ALSA (`aplay`). Silent when there is no speaker/aplay."""
import math
import struct
import subprocess
import tempfile
import threading
import wave
from pathlib import Path

from .. import config

WAV = Path(tempfile.gettempdir()) / "pi-home-alarm.wav"
MAX_SECONDS = 120  # stop by itself after two minutes


def _make_wav():
    rate = 22050
    frames = bytearray()
    for _ in range(3):  # three short beeps
        for i in range(int(rate * 0.18)):
            frames += struct.pack("<h", int(12000 * math.sin(2 * math.pi * 988 * i / rate)))
        frames += b"\x00\x00" * int(rate * 0.12)
    with wave.open(str(WAV), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))


def _play():
    """Play the three-beep sound once (blocking). Raises OSError/SubprocessError without aplay."""
    if not WAV.exists():
        _make_wav()
    cmd = ["aplay", "-q"] + (["-D", config.ALARM_DEVICE] if config.ALARM_DEVICE else []) + [str(WAV)]
    subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=10)


def beep_once():
    """Play the beeps a single time, in the background (e.g. a new memo arrived)."""
    def run():
        try:
            _play()
        except (OSError, subprocess.SubprocessError):
            pass
    threading.Thread(target=run, daemon=True).start()


class Alarm:
    def __init__(self):
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._stop.clear()  # also revives a loop that is still alive but was asked to stop
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        try:
            for _ in range(MAX_SECONDS // 2):
                if self._stop.is_set():
                    break
                _play()
                self._stop.wait(1.0)
        except (OSError, subprocess.SubprocessError):
            pass  # no aplay / no sound card: the visual alarm still works
