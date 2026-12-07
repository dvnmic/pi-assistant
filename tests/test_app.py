from src.app import App


def _index(app, kind):
    return [s.cfg["type"] for s in app.screens].index(kind)


def test_left_half_goes_back_right_half_goes_forward_with_wrap():
    app = App()
    n = len(app.screens)
    app.idx = 0
    app.on_tap(400, 150)
    assert app.idx == 1
    app.on_tap(50, 150)
    app.on_tap(50, 150)
    assert app.idx == n - 1  # wrapped around


def test_a_crashing_button_does_not_break_navigation(monkeypatch):
    app = App()

    def boom(x, y):
        raise RuntimeError("bug in a screen")

    monkeypatch.setattr(app.current, "on_tap", boom)
    app.on_tap(400, 150)  # must not raise
    assert app.idx == 0   # treated as consumed: no unexpected screen change


def test_finished_timer_takes_over_the_display():
    app = App()
    timer = app.screens[_index(app, "timer")]
    app.check_attention()
    assert app.idx == 0

    timer.finished = True
    app.check_attention()
    assert app.idx == _index(app, "timer")

    app.idx = 0  # user leaves while it rings: no jump back until the next alarm
    app.check_attention()
    assert app.idx == 0
