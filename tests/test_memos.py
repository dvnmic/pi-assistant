import time
from datetime import datetime

import pytest

from src import config
from src.memos import screen as memo_screen
from src.memos import telegram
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


class FakeApi:
    """Stands in for the Telegram Bot API: queued updates in, sent messages recorded."""

    def __init__(self, updates=()):
        self.updates = list(updates)
        self.sent = []
        self.offsets = []

    def __call__(self, method, http_timeout=10, **params):
        if method == "getUpdates":
            self.offsets.append(params.get("offset"))
            batch, self.updates = self.updates, []
            return batch
        if method == "sendMessage":
            self.sent.append((params["chat_id"], params["text"]))
            return {}
        raise AssertionError(method)


def _msg(update_id, chat, text):
    return {"update_id": update_id, "message": {"chat": {"id": chat}, "text": text,
                                                 "from": {"first_name": "Test"}}}


@pytest.fixture
def bot(tmp_path, monkeypatch):
    chats = tmp_path / "chats"
    chats.write_text("111  # me\n-222\n", encoding="utf-8")
    store = Store(tmp_path / "memos.json")
    b = telegram.Bot("token", str(chats), store)
    b._api = FakeApi()
    monkeypatch.setattr(b, "send", lambda chat, text: b._api("sendMessage", chat_id=chat, text=text))
    return b


def test_bot_adds_memos_from_allowed_chats_and_lists_them(bot):
    bot._api.updates = [_msg(5, 111, "sortir le poulet dans 20 min"), _msg(6, -222, "acheter du pain"),
                        _msg(7, 111, "/liste")]
    bot.poll_once()
    sent = bot._api.sent
    assert sent[0][0] == 111 and sent[0][1].startswith("Noté : Sortir le poulet, à ")
    assert sent[1] == (-222, "Noté : Acheter du pain.")
    assert sent[2][0] == 111 and sent[2][1].startswith("• Sortir le poulet, à ")
    assert sent[2][1].endswith("\n• Acheter du pain")
    assert [i["chat"] for i in bot.store.items()] == [111, -222]

    # the offset is saved, so a restart does not add the same messages again
    again = telegram.Bot("token", bot.chats_file, Store(bot.store.path))
    again._api = FakeApi()
    again.poll_once()
    assert again._api.offsets == [8]


def test_bot_refuses_unknown_chats_and_bad_memos(bot):
    bot._api.updates = [_msg(1, 999, "acheter du pain"), _msg(2, 111, "x" * 200),
                        _msg(3, 111, "/start"), {"update_id": 4, "message": {"chat": {"id": 111}}}]
    bot.poll_once()
    sent = bot._api.sent
    assert sent[0][0] == 999 and "999" in sent[0][1] and "refusé" in sent[0][1]
    assert sent[1] == (111, "Mémo trop long (120 caractères max).")
    assert sent[2][1].startswith("Envoie-moi un mémo")
    assert len(sent) == 3  # a message without text (sticker, photo) is ignored
    assert bot.store.items() == []


def test_read_chats_ignores_junk(tmp_path):
    f = tmp_path / "chats"
    f.write_text("# family\n123\n\n-456 # group\nabc\n", encoding="utf-8")
    assert telegram.read_chats(f) == {123, -456}
    assert telegram.read_chats(tmp_path / "missing") == set()


class FakeBot:
    error = None

    def __init__(self):
        self.sent = []

    def send(self, chat, text):
        self.sent.append((chat, text))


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
    s.bot = FakeBot()  # no real Telegram bot in screen tests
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


def test_check_button_is_easy_to_hit(screen):
    for n in range(3):
        screen.store.add(f"mémo {n}")
    ids = lambda: [i["id"] for i in screen.store.items()]
    row0, row1, row2 = ids()
    assert screen.on_tap(479, 91)   # right edge of the screen, first row
    assert ids() == [row1, row2]
    assert screen.on_tap(380, 113)  # left part of the button, gap under the (new) first row
    assert ids() == [row2]
    assert screen.on_tap(360, 91) is False  # left of the button: the app may change screen
    assert ids() == [row2]


def test_missing_token_and_bot_errors_are_reported(screen, monkeypatch, tmp_path):
    screen.bot = None
    monkeypatch.setattr(config, "MEMO_TELEGRAM_TOKEN_FILE", str(tmp_path / "nope"))
    with pytest.raises(RuntimeError, match="jeton Telegram absent"):
        screen.update()
    screen.bot = FakeBot()
    screen.bot.error = "pas de réseau"
    with pytest.raises(RuntimeError, match="pas de réseau"):
        screen.update()


def test_done_tells_the_sender(screen):
    item = screen.store.add("sortir le poulet", time.time() - 1, chat=111)
    screen.store.add("note sans expéditeur")
    assert screen.on_tap(160, 266)  # C'EST FAIT
    assert screen.bot.sent == [(111, "✓ Fait : sortir le poulet")]
    assert screen.on_tap(443, 91)   # check button of the remaining note: nobody to tell
    assert screen.bot.sent == [(111, "✓ Fait : sortir le poulet")]
    assert screen.store.items() == [] and item


def test_quiet_hours(monkeypatch):
    monkeypatch.setattr(config, "MEMO_QUIET_HOURS", (22, 7))
    assert memo_screen.quiet(datetime(2026, 12, 7, 23, 0))
    assert memo_screen.quiet(datetime(2026, 12, 7, 6, 59))
    assert not memo_screen.quiet(datetime(2026, 12, 7, 7, 0))


def test_demo_renders():
    s = MemosScreen(cfg("memos"), store=Store())
    s.demo()
    render(s)
