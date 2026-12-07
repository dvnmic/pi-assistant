"""Memos sent from the phone through a Telegram bot: a list with a check button per memo, and a
full-screen alert with a beep when one is due. A new memo or a due one takes over the display.
"""
import time
from datetime import datetime, timedelta
from pathlib import Path

from .. import config
from ..utils import theme as t
from ..utils.alarm import Alarm, beep_once
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import button, header, hit
from .store import Store
from .telegram import Bot

NEW_SECONDS = 60          # a new memo stays highlighted (and keeps the screen's attention) this long
ROW_Y, ROW_H, ROW_STEP, MAX_ROWS = 70, 42, 46, 5
CHECK_X = 372             # left edge of the check button of each row (wide: easy to hit)
DONE_BUTTON = (12, 236, 312, 296)
SNOOZE_BUTTON = (324, 236, 468, 296)
PAD = (50, 62, 104)
TAP_MARGIN = 4
WEEKDAYS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]


def memo_icon(c):
    c.rect((20, 14, 52, 50), 4, t.TEAL)
    c.rect((24, 18, 48, 46), 2, t.CARD)
    for y in (25, 32, 39):
        c.line([(29, y), (43, y)], 2, t.WHITE)


def check_button(c, y, color):
    """The check button at the right end of a row starting at `y`."""
    c.rect((CHECK_X + 6, y + 5, 462, y + ROW_H - 5), 10, color)
    x, mid = (CHECK_X + 6 + 462) / 2, y + ROW_H / 2
    c.line([(x - 9, mid), (x - 3, mid + 7), (x + 10, mid - 8)], 4, t.WHITE if color == PAD else t.BG)


def check_box(i):
    """Tap area of the check button of row `i`: the whole right end of the row, gaps included,
    up to the screen edge (taps near the edge of a resistive screen are the least accurate)."""
    y0 = ROW_Y + i * ROW_STEP
    gap = (ROW_STEP - ROW_H) / 2
    return (CHECK_X, y0 - gap, t.W, y0 + ROW_H + gap)


def quiet(now=None):
    """True during config.MEMO_QUIET_HOURS (no sound at night)."""
    start, end = config.MEMO_QUIET_HOURS
    h = (now or datetime.now()).hour
    return (h >= start or h < end) if start > end else start <= h < end


def wrap(c, text, f, width, max_lines):
    """Split `text` into lines that fit `width`; the last line gets an ellipsis if cut."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if c.width(trial, f) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
    return [c.fit(s, f, width) for s in lines]


class MemosScreen(Screen):
    refresh = 1  # due times are checked every second, even when another screen is shown

    def __init__(self, cfg, store=None):
        super().__init__(cfg)
        self.store = store or Store(config.MEMO_FILE)
        self.alarm = Alarm()
        self.bot = None
        self._ringing_for = None  # id of the due memo the alarm rings for
        self._beeped_id = (self.store.newest() or {}).get("id")  # memos from before boot: no beep

    # --- state ---
    def _new(self, now=None):
        """The newest memo if it arrived less than NEW_SECONDS ago."""
        item = self.store.newest()
        if item and (now or time.time()) - item["created"] < NEW_SECONDS:
            return item
        return None

    @property
    def attention(self):
        """A token that changes for each new memo and each memo coming due, so the app jumps to
        this screen every time (and not again while the same memo is shown)."""
        due = self.store.due()
        if due:
            return ("due", due[0]["id"], due[0]["due"])
        new = self._new()
        return ("new", new["id"]) if new else None

    @property
    def ticks(self):
        return bool(self.store.due())  # blinking border while a memo is due

    def status_text(self):
        return "Telegram connecté" if self.bot else ""

    def update(self):
        due = self.store.due()
        ring_for = due[0]["id"] if due else None
        if ring_for != self._ringing_for:
            self._ringing_for = ring_for
            if ring_for is not None and not quiet():
                self.alarm.start()
            elif ring_for is None:
                self.alarm.stop()
        new = self._new()
        if new and new["id"] != self._beeped_id:
            self._beeped_id = new["id"]
            if not due and not quiet():
                beep_once()
        if self.bot is None:
            self._start_bot()
        if self.bot.error:
            raise RuntimeError(f"telegram : {self.bot.error}")

    def _start_bot(self):
        token_file = Path(config.MEMO_TELEGRAM_TOKEN_FILE).expanduser()
        try:
            token = token_file.read_text(encoding="utf-8").strip()
        except OSError:
            token = ""
        if not token:
            raise RuntimeError(f"jeton Telegram absent : {config.MEMO_TELEGRAM_TOKEN_FILE}")
        self.bot = Bot(token, config.MEMO_TELEGRAM_CHATS_FILE, self.store).start()

    def _done(self, memo_id):
        """Remove a memo and tell whoever sent it that it is done."""
        item = self.store.remove(memo_id)
        if item and item.get("chat") is not None and self.bot:
            self.bot.send(item["chat"], f"✓ Fait : {item['text']}")

    # --- actions ---
    def on_tap(self, x, y):
        due = self.store.due()
        if due:
            if hit(DONE_BUTTON, x, y, TAP_MARGIN):
                self._done(due[0]["id"])
            elif hit(SNOOZE_BUTTON, x, y, TAP_MARGIN):
                self.store.snooze(due[0]["id"], config.MEMO_SNOOZE)
            else:
                return False
            self.alarm.stop()
            self._ringing_for = None
            return True
        for i, item in enumerate(self._rows()[0]):
            if hit(check_box(i), x, y):
                self._done(item["id"])
                return True
        return False

    def _rows(self):
        """(memos shown, number not shown)."""
        items = self.store.items()
        if len(items) <= MAX_ROWS:
            return items, 0
        return items[:MAX_ROWS - 1], len(items) - (MAX_ROWS - 1)

    def demo(self):
        self.store = Store()  # in memory: the preview must never touch the real memo file
        now = time.time()
        today = datetime.now().replace(second=0, microsecond=0)
        self.store.add("Sortir le poulet du congélateur", now + 2 * 3600)
        self.store.add("Appeler le plombier",
                       (today.replace(hour=9, minute=0) + timedelta(days=1)).timestamp())
        self.store.add("Acheter du pain")
        self.store.add("Arroser le basilic")
        self.updated = now

    # --- drawing ---
    def _when(self, due):
        """(time label, day label or None) for a row."""
        d, now = datetime.fromtimestamp(due), datetime.now()
        label = f"{d.hour}:{d.minute:02d}"
        if d.date() == now.date():
            return label, None
        if d.date() == now.date() + timedelta(days=1):
            return label, "demain"
        return label, WEEKDAYS[d.weekday()] if (d.date() - now.date()).days < 7 else f"{d.day}/{d.month}"

    def render(self, c):
        due = self.store.due()
        if due:
            return self._render_due(c, due)
        items, more = self._rows()
        n = len(self.store.items())
        header(c, self.cfg["name"], f"{n} mémo{'s' if n > 1 else ''}" if n else "Rien à faire", memo_icon)
        if not items:
            c.rect((12, 72, 468, 290), 14, t.CARD)
            c.text(240, 160, "Aucun mémo", font(26, True), t.GREY, "mm")
            c.text(240, 200, "Envoie un message au bot Telegram", font(18), t.DIM, "mm")
            return
        new = self._new()
        for i, item in enumerate(items):
            y = ROW_Y + i * ROW_STEP
            is_new = new is not None and item["id"] == new["id"]
            if is_new:
                c.rect((10, y - 2, 470, y + ROW_H + 2), 12, t.TEAL)
            c.rect((12, y, 468, y + ROW_H), 10, t.CARD)
            mid = y + ROW_H / 2
            if item["due"] is None:
                c.text(52, mid, "note", font(14), t.DIM, "mm")
            else:
                label, day = self._when(item["due"])
                if day:
                    c.text(52, mid - 7, label, font(16, True), t.ORANGE, "mm")
                    c.text(52, mid + 11, day, font(11), t.GREY, "mm")
                else:
                    c.text(52, mid, label, font(18, True), t.ORANGE, "mm")
            f = font(18, is_new)
            c.text(96, mid, c.fit(item["text"], f, CHECK_X - 106), f, t.WHITE, "lm")
            check_button(c, y, t.GREEN if is_new else PAD)
        if more:
            y = ROW_Y + (MAX_ROWS - 1) * ROW_STEP
            c.text(240, y + ROW_H / 2, f"+ {more} autre{'s' if more > 1 else ''}", font(16), t.GREY, "mm")

    def _render_due(self, c, due):
        item = due[0]
        label, day = self._when(item["due"])
        sub = f"prévu à {label}" + (f" ({day})" if day else "")
        if len(due) > 1:
            sub += f" · 1/{len(due)}"
        header(c, "C'est l'heure !", sub, memo_icon)
        blink = int(time.time()) % 2 == 0
        c.rect((12, 72, 468, 226), 14, t.ORANGE if blink else t.CARD)
        c.rect((16, 76, 464, 222), 11, t.CARD)
        f = font(30, True)
        lines = wrap(c, item["text"], f, 420, 3)
        top = 149 - (len(lines) - 1) * 20
        for i, line in enumerate(lines):
            c.text(240, top + i * 40, line, f, t.WHITE, "mm")
        button(c, DONE_BUTTON, "C'EST FAIT", t.GREEN, t.BG, 24)
        button(c, SNOOZE_BUTTON, f"+{config.MEMO_SNOOZE // 60} MIN", PAD, t.WHITE, 22)
