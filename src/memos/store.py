"""Memos kept in a small JSON file. Shared by the HTTP thread (phone) and the screen (touch)."""
import json
import os
import threading
import time
from pathlib import Path

MAX_MEMOS = 30
MAX_TEXT = 120


class Store:
    def __init__(self, path=None):
        """`path` None keeps the memos in memory only (tests, demo)."""
        self.path = Path(path).expanduser() if path else None
        self._lock = threading.Lock()
        self._items = []   # dicts: id, text, due (timestamp or None), created (timestamp), chat
        self._next_id = 1
        self._meta = {}    # small extra state (e.g. the Telegram update offset)
        self._load()

    def _load(self):
        if not self.path or not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._items, self._next_id = data["items"], data["next_id"]
            self._meta = data.get("meta", {})
        except (OSError, ValueError, KeyError) as e:
            print(f"[memos] cannot read {self.path}: {e}", flush=True)

    def _save(self):
        if not self.path:
            return
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"items": self._items, "next_id": self._next_id, "meta": self._meta},
                                  ensure_ascii=False), encoding="utf-8")
        for attempt in range(5):  # atomic: a power cut never leaves a half-written file
            try:
                os.replace(tmp, self.path)
                return
            except PermissionError:  # Windows (simulator): the file can be briefly locked
                if attempt == 4:
                    raise
                time.sleep(0.05)

    def add(self, text, due=None, chat=None):
        """Add a memo (`due` = timestamp or None, `chat` = who sent it, to tell them when it is done).
        Raises ValueError when invalid or full."""
        text = text.strip()
        if not text:
            raise ValueError("empty")
        if len(text) > MAX_TEXT:
            raise ValueError("too long")
        with self._lock:
            if len(self._items) >= MAX_MEMOS:
                raise ValueError("full")
            item = {"id": self._next_id, "text": text, "due": due, "created": time.time(),
                    "chat": chat}
            self._next_id += 1
            self._items.append(item)
            self._save()
            return dict(item)

    def remove(self, memo_id):
        """Remove a memo; returns it (or None if it was already gone)."""
        with self._lock:
            gone = next((i for i in self._items if i["id"] == memo_id), None)
            self._items = [i for i in self._items if i["id"] != memo_id]
            self._save()
            return gone

    def snooze(self, memo_id, seconds):
        with self._lock:
            for i in self._items:
                if i["id"] == memo_id:
                    i["due"] = time.time() + seconds
            self._save()

    def items(self):
        """Copies, sorted: timed memos by due time first, then notes by creation."""
        with self._lock:
            items = [dict(i) for i in self._items]
        return sorted(items, key=lambda i: (i["due"] is None, i["due"] or 0, i["created"]))

    def due(self, now=None):
        now = now or time.time()
        return [i for i in self.items() if i["due"] is not None and i["due"] <= now]

    def newest(self):
        with self._lock:
            return dict(max(self._items, key=lambda i: i["id"])) if self._items else None

    def get_meta(self, key, default=None):
        with self._lock:
            return self._meta.get(key, default)

    def set_meta(self, key, value):
        with self._lock:
            self._meta[key] = value
            self._save()
