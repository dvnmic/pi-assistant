import json
import time
import urllib.error
import urllib.request
from datetime import datetime

import pytest

from src import config
from src.memos import screen as memo_screen
from src.memos import server
from src.memos.parse import parse, spoken
from src.memos.screen import MemosScreen
from src.memos.store import Store
from tests.helpers import cfg, render

NOW = datetime(2026, 12, 7, 14, 10)  # a Monday afternoon


@pytest.mark.parametrize("text, clean, due", [
    ("sortir le poulet à 17h", "Sortir le poulet", datetime(2026, 12, 7, 17, 0)),
    ("Sortir le poulet à 17h30", "Sortir le poulet", datetime(2026, 12, 7, 17, 30)),
    ("appeler maman 18:45", "Appeler maman", datetime(2026, 12, 7, 18, 45)),
    ("à 17 heures sortir la viande", "Sortir la viande", datetime(2026, 12, 7, 17, 0)),
    ("ranger le lave-vaisselle à 8h", "Ranger le lave-vaisselle", datetime(2026, 12, 8, 8, 0)),
    ("plombier demain à 9h", "Plombier", datetime(2026, 12, 8, 9, 0)),
    ("plombier demain 9h", "Plombier", datetime(2026, 12, 8, 9, 0)),
    ("pain à midi", "Pain", datetime(2026, 12, 8, 12, 0)),
    ("four dans 20 min", "Four", datetime(2026, 12, 7, 14, 30)),
    ("four dans 20 minutes", "Four", datetime(2026, 12, 7, 14, 30)),
    ("lessive dans 1h30", "Lessive", datetime(2026, 12, 7, 15, 40)),
    ("lessive dans une heure", "Lessive", datetime(2026, 12, 7, 15, 10)),
    ("pâtes dans une demi-heure", "Pâtes", datetime(2026, 12, 7, 14, 40)),
    ("thé dans un quart d'heure", "Thé", datetime(2026, 12, 7, 14, 25)),
    ("acheter du pain", "Acheter du pain", None),
    ("acheter 3 haricots", "Acheter 3 haricots", None),
    ("acheter 2 œufs", "Acheter 2 œufs", None),
])
def test_parse_finds_and_removes_the_time(text, clean, due):
    assert parse(text, NOW) == (clean, due)


def test_spoken_times():
    assert spoken(datetime(2026, 12, 7, 17, 5), NOW) == "à 17h05"
    assert spoken(datetime(2026, 12, 8, 8, 0), NOW) == "demain à 8h00"
    assert spoken(datetime(2026, 12, 25, 12, 0), NOW) == "le 25/12 à 12h00"


def test_store_persists_sorts_and_limits(tmp_path):
    path = tmp_path / "memos.json"
    store = Store(path)
    a = store.add("note")
    b = store.add("plus tard", time.time() + 3600)
    c = store.add("bientôt", time.time() + 60)
    assert [i["text"] for i in store.items()] == ["bientôt", "plus tard", "note"]

    reloaded = Store(path)
    assert [i["id"] for i in reloaded.items()] == [c["id"], b["id"], a["id"]]
    reloaded.remove(c["id"])
    assert len(Store(path).items()) == 2
    assert reloaded.add("suivant")["id"] == c["id"] + 1  # ids are never reused

    with pytest.raises(ValueError):
        store.add("   ")
    with pytest.raises(ValueError):
        store.add("x" * 200)


@pytest.fixture
def http():
    store = Store()
    srv = server.start(store, "secret", host="127.0.0.1", port=0)
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def call(method, path, body=None, key="secret"):
        data = json.dumps(body).encode() if isinstance(body, dict) else (body or "").encode() or None
        req = urllib.request.Request(base + path, data=data, method=method,
                                     headers={"Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    yield store, call
    srv.shutdown()


def test_server_adds_and_lists_memos(http):
    store, call = http
    assert call("GET", "/memos") == (200, "Aucun mémo.")

    status, answer = call("POST", "/memo", {"text": "sortir le poulet dans 20 min"})
    assert status == 200 and answer.startswith("Noté : Sortir le poulet, à ")
    status, answer = call("POST", "/memo", "acheter du pain")  # plain-text body works too
    assert (status, answer) == (200, "Noté : Acheter du pain.")

    status, answer = call("GET", "/memos")
    assert status == 200 and answer.startswith("2 mémos : Sortir le poulet, à ")
    assert answer.endswith("Acheter du pain.")


def test_server_rejects_bad_requests(http):
    store, call = http
    assert call("POST", "/memo", {"text": "x"}, key="wrong")[0] == 401
    assert call("GET", "/memos", key="")[0] == 401
    assert call("POST", "/memo", {"text": "  "}) == (400, "Je n'ai rien compris.")
    assert call("POST", "/memo", {"text": "x" * 200}) == (400, "Mémo trop long.")
    assert call("POST", "/other", {"text": "x"})[0] == 404
    assert store.items() == []


class FakeAlarm:
    def __init__(self):
        self.ringing = False

    def start(self):
        self.ringing = True

    def stop(self):
        self.ringing = False


@pytest.fixture
def screen(monkeypatch):
    beeps = []
    monkeypatch.setattr(memo_screen, "beep_once", lambda: beeps.append(1))
    monkeypatch.setattr(memo_screen, "quiet", lambda now=None: False)
    s = MemosScreen(cfg("memos"), store=Store())
    s.alarm = FakeAlarm()
    s.server = object()  # no real HTTP server in screen tests
    s.status_text = lambda: ""
    s.beeps = beeps
    return s


def test_new_memo_highlights_beeps_once_and_wants_attention(screen):
    assert screen.attention is None
    render(screen)  # empty state

    a = screen.store.add("acheter du pain")
    assert screen.attention == ("new", a["id"])
    screen.update()
    screen.update()
    assert screen.beeps == [1]  # one beep per new memo
    render(screen)

    b = screen.store.add("arroser le basilic")
    assert screen.attention == ("new", b["id"])  # a different token: the app jumps again
    screen.update()
    assert screen.beeps == [1, 1]

    screen.store._items[-1]["created"] -= 120  # older than a minute: no longer new
    assert screen.attention is None


def test_due_memo_rings_and_done_or_snooze_stop_it(screen):
    item = screen.store.add("sortir le poulet", time.time() - 1)
    other = screen.store.add("acheter du pain")
    att = screen.attention
    assert att[0] == "due" and att[1] == item["id"]
    screen.update()
    assert screen.alarm.ringing and screen.ticks
    render(screen)

    assert screen.on_tap(240, 150) is False  # the text is not a button: screen change allowed
    assert screen.on_tap(390, 266)            # +10 MIN
    assert not screen.alarm.ringing and screen.attention != att
    assert screen.store.items()[0]["due"] > time.time() + 500

    screen.store.snooze(item["id"], -1)       # due again: a new token, so a new jump
    assert screen.attention[0] == "due" and screen.attention != att
    screen.update()
    assert screen.alarm.ringing
    assert screen.on_tap(160, 266)            # C'EST FAIT
    assert not screen.alarm.ringing
    assert [i["id"] for i in screen.store.items()] == [other["id"]]


def test_check_button_removes_a_row_and_overflow_renders(screen):
    for n in range(7):
        screen.store.add(f"mémo {n}", time.time() + 3600 * (n + 1))
    render(screen)  # 4 rows + "+ 3 autres"
    first = screen.store.items()[0]["id"]
    assert screen.on_tap(240, 91) is False   # row text: lets the app change screen
    assert screen.on_tap(443, 91)            # check button of the first row
    assert first not in [i["id"] for i in screen.store.items()]


def test_missing_key_is_reported(screen, monkeypatch, tmp_path):
    screen.server = None
    monkeypatch.setattr(config, "MEMO_KEY_FILE", str(tmp_path / "nope"))
    with pytest.raises(RuntimeError, match="clé absente"):
        screen.update()


def test_quiet_hours(monkeypatch):
    monkeypatch.setattr(config, "MEMO_QUIET_HOURS", (22, 7))
    assert memo_screen.quiet(datetime(2026, 12, 7, 23, 0))
    assert memo_screen.quiet(datetime(2026, 12, 7, 6, 59))
    assert not memo_screen.quiet(datetime(2026, 12, 7, 7, 0))


def test_demo_renders():
    s = MemosScreen(cfg("memos"), store=Store())
    s.demo()
    render(s)
