import time

from src.timer.screen import TimerScreen
from tests.helpers import cfg, render

PLUS_1, PLUS_5 = (80, 205), (240, 205)
MAIN, CLEAR = (160, 268), (400, 268)
DISPLAY = (240, 120)  # not a button


class FakeAlarm:
    def __init__(self):
        self.ringing = False

    def start(self):
        self.ringing = True

    def stop(self):
        self.ringing = False


def test_timer_buttons_countdown_alarm_and_stop():
    screen = TimerScreen(cfg("timer"))
    screen.alarm = FakeAlarm()

    assert screen.on_tap(*PLUS_5) and screen.on_tap(*PLUS_1)
    assert screen.remaining() == 360
    assert screen.on_tap(*DISPLAY) is False  # lets the app change screen
    render(screen)

    assert screen.on_tap(*MAIN) and screen.running          # start
    render(screen)
    assert screen.on_tap(*MAIN) and screen.paused           # pause
    render(screen)
    assert screen.on_tap(*MAIN) and screen.running          # resume

    screen.end = time.time() - 1                             # time is up
    screen.update()
    assert screen.finished and screen.attention and screen.alarm.ringing
    render(screen)

    assert screen.on_tap(*MAIN)                              # big "stop alarm" button
    assert not screen.finished and not screen.alarm.ringing and screen.remaining() == 0


def test_clear_resets_everything():
    screen = TimerScreen(cfg("timer"))
    screen.alarm = FakeAlarm()
    screen.on_tap(*PLUS_5)
    screen.on_tap(*MAIN)
    assert screen.on_tap(*CLEAR)
    assert screen.remaining() == 0 and not screen.running and not screen.paused
