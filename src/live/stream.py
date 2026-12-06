"""Start/stop the YouTube live stream (scripts/stream.sh) as a child process."""
import atexit
import os
import subprocess
import tempfile
import time
from pathlib import Path

from .. import config

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "stream.sh"
LOG = Path(tempfile.gettempdir()) / "pi-home-stream.log"


def has_webcam():
    return os.path.exists(config.VIDEO_DEV)


def _last_log_line():
    try:
        text = LOG.read_text(errors="replace")
    except OSError:
        return ""
    # ffmpeg -stats rewrites its line with \r; keep the last non-empty piece
    parts = [p.strip() for p in text.replace("\r", "\n").split("\n") if p.strip()]
    return parts[-1] if parts else ""


class Streamer:
    def __init__(self):
        self.proc = None
        self.started = None
        self.last_error = None
        atexit.register(self.stop)

    @property
    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def elapsed(self):
        return time.time() - self.started if self.running else 0

    def start(self):
        if self.running:
            return
        self.last_error = None
        env = {**os.environ, "VIDEO_DEV": config.VIDEO_DEV}
        with open(LOG, "w") as log:
            # stream.sh ends with `exec ffmpeg`, so the child PID is ffmpeg itself
            self.proc = subprocess.Popen(
                ["bash", str(SCRIPT)], stdin=subprocess.DEVNULL,
                stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        self.started = time.time()

    def stop(self):
        if self.running:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None

    def poll(self):
        """Detect an unexpected exit and remember why."""
        if self.proc is not None and self.proc.poll() is not None:
            code = self.proc.returncode
            self.last_error = _last_log_line() or f"exit code {code}"
            self.proc = None
