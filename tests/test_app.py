import pytest

from src import config
from src.app import App

# Every configured screen, visible, so these tests do not depend on what is hidden in config.py.
ALL = [{k: v for k, v in c.items() if k != "hidden"} for c in config.SCREENS]


def _index(app, kind):
    return [s.cfg["type"] for s in app.screens].index(kind)


def test_hidden_screens_are_left_out():
    entries = [dict(c, hidden=c["type"] in ("timer", "system")) for c in ALL]
    kinds = [s.cfg["type"] for s in App(entries).screens]
    assert "timer" not in kinds and "system" not in kinds
    assert len(kinds) == len(ALL) - 2

    with pytest.raises(SystemExit):
        App([dict(c, hidden=True) for c in ALL])


def test_left_half_goes_back_right_half_goes_forward_with_wrap():
    app = App(ALL)
    n = len(app.screens)
    app.idx = 0
    app.on_tap(400, 150)
    assert app.idx == 1
    app.on_tap(50, 150)
    app.on_tap(50, 150)
    assert app.idx == n - 1  # wrapped around


def test_a_crashing_button_does_not_break_navigation(monkeypatch):
    app = App(ALL)

    def boom(x, y):
        raise RuntimeError("bug in a screen")

    monkeypatch.setattr(app.current, "on_tap", boom)
    app.on_tap(400, 150)  # must not raise
    assert app.idx == 0   # treated as consumed: no unexpected screen change


def test_finished_timer_takes_over_the_display():
    app = App(ALL)
    timer = app.screens[_index(app, "timer")]
    app.check_attention()
    assert app.idx == 0

    timer.finished = True
    app.check_attention()
    assert app.idx == _index(app, "timer")

    app.idx = 0  # user leaves while it rings: no jump back until the next alarm
    app.check_attention()
    assert app.idx == 0


def test_each_new_memo_takes_over_the_display():
    app = App(ALL)
    memos = app.screens[_index(app, "memos")]
    app.check_attention()
    assert app.idx == 0

    memos.store.add("acheter du pain")
    app.check_attention()
    assert app.idx == _index(app, "memos")

    app.idx = 0  # user leaves: no jump back for the same memo...
    app.check_attention()
    assert app.idx == 0

    memos.store.add("arroser le basilic")  # ...but a second memo jumps again
    app.check_attention()
    assert app.idx == _index(app, "memos")
