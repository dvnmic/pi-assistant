from src.live import screen as live_screen
from src.live.screen import LiveScreen
from tests.helpers import cfg, render

BUTTON = (240, 256)


class FakeProcess:
    """Stands in for the ffmpeg process: running until terminated."""

    def __init__(self):
        self.returncode = None

    def poll(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0

    def wait(self, timeout=None):
        return 0


def test_no_webcam_shows_message_and_button_tap_changes_screen(monkeypatch):
    monkeypatch.setattr(live_screen, "has_webcam", lambda: False)
    screen = LiveScreen(cfg("live"))
    screen.update()

    assert screen.cam is False
    assert screen.on_tap(*BUTTON) is False  # no button: the app switches screen
    render(screen)


def test_start_and_stop_buttons(monkeypatch):
    monkeypatch.setattr(live_screen, "has_webcam", lambda: True)
    screen = LiveScreen(cfg("live"))
    screen.update()
    started = []

    def fake_start():
        started.append(1)
        screen.streamer.proc = FakeProcess()
        screen.streamer.started = 0

    monkeypatch.setattr(screen.streamer, "start", fake_start)
    render(screen)

    assert screen.on_tap(*BUTTON) is True and started == [1]   # start
    assert screen.streamer.running and screen.ticks
    render(screen)

    assert screen.on_tap(*BUTTON) is True                      # stop
    assert not screen.streamer.running
