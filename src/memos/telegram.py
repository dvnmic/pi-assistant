"""Telegram bot: memos sent from the phone ("sortir le poulet à 17h") land on the memo screen.

The Pi long-polls the Telegram Bot API (outgoing HTTPS only: no port to open, works from anywhere).
Only chats listed in config.MEMO_TELEGRAM_CHATS_FILE may add memos; any other chat gets its chat id
in the answer, so the owner can add it to that file (re-read at each message, no restart needed).
"""
import json
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from .parse import parse, spoken

API = "https://api.telegram.org/bot{token}/{method}"
POLL_SECONDS = 50  # long-poll: Telegram answers at once when a message arrives
HELP = ("Envoie-moi un mémo, il s'affiche sur l'écran de la cuisine.\n"
        "Exemples : « sortir le poulet à 17h », « four dans 20 min », « plombier demain à 9h », "
        "« acheter du pain ».\n"
        "/liste : les mémos en attente.")


def describe(item, now=None):
    if item["due"] is None:
        return item["text"]
    return f"{item['text']}, {spoken(datetime.fromtimestamp(item['due']), now)}"


def read_chats(path):
    """Allowed chat ids, one per line ('#' comments allowed). Missing file = nobody."""
    try:
        lines = Path(path).expanduser().read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {int(l.split("#")[0]) for l in lines if l.split("#")[0].strip().lstrip("-").isdigit()}


class Bot:
    def __init__(self, token, chats_file, store):
        self.token = token
        self.chats_file = chats_file
        self.store = store
        self.error = None  # last polling error (shown in the screen footer), None when fine

    def _api(self, method, http_timeout=10, **params):
        req = urllib.request.Request(API.format(token=self.token, method=method),
                                     data=json.dumps(params).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=http_timeout) as r:
                data = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise RuntimeError("jeton refusé") from None
            raise RuntimeError(f"HTTP {e.code}") from None
        if not data.get("ok"):
            raise RuntimeError(data.get("description", "réponse invalide"))
        return data["result"]

    def send(self, chat, text):
        """Send a message without blocking the caller (touch/update threads)."""
        def run():
            try:
                self._api("sendMessage", chat_id=chat, text=text)
            except Exception as e:
                print(f"[memos] telegram send failed: {e}", flush=True)
        threading.Thread(target=run, daemon=True).start()

    # --- incoming messages ---
    def answer(self, chat, text):
        """The reply to a message `text` from an allowed `chat` (adds the memo)."""
        command = text.strip().split("@")[0].lower()
        if command in ("/start", "/aide", "aide"):
            return HELP
        if command in ("/liste", "liste"):
            items = self.store.items()
            if not items:
                return "Aucun mémo."
            return "\n".join(f"• {describe(i)}" for i in items)
        memo, due = parse(text)
        try:
            item = self.store.add(memo, due.timestamp() if due else None, chat=chat)
        except ValueError as e:
            return {"full": "Trop de mémos, coches-en d'abord sur l'écran.",
                    "too long": "Mémo trop long (120 caractères max)."}.get(str(e), "Je n'ai rien compris.")
        print(f"[memos] added #{item['id']} from {chat}: {describe(item)}", flush=True)
        return f"Noté : {describe(item)}."

    def handle(self, update):
        msg = update.get("message") or {}
        chat, text = msg.get("chat", {}).get("id"), msg.get("text")
        if chat is None or not text:
            return
        if chat not in read_chats(self.chats_file):
            print(f"[memos] refused chat {chat} ({msg.get('from', {}).get('first_name', '?')})", flush=True)
            self.send(chat, f"Accès refusé. Ton identifiant est {chat} : ajoute-le dans "
                            f"{self.chats_file} sur le Raspberry Pi.")
            return
        self.send(chat, self.answer(chat, text))

    def poll_once(self):
        """One long-poll. The offset is saved so no message is lost or doubled across restarts."""
        offset = self.store.get_meta("telegram_offset")
        params = {"timeout": POLL_SECONDS, "allowed_updates": ["message"]}
        if offset:
            params["offset"] = offset
        updates = self._api("getUpdates", http_timeout=POLL_SECONDS + 10, **params)
        for u in updates:
            self.store.set_meta("telegram_offset", u["update_id"] + 1)
            try:
                self.handle(u)
            except Exception as e:  # one bad message must not stop the bot
                print(f"[memos] telegram message failed: {e}", flush=True)

    def run(self):
        delay = 5
        while True:
            try:
                self.poll_once()
                self.error, delay = None, 5
            except Exception as e:
                if str(e) != self.error:
                    print(f"[memos] telegram: {e}", flush=True)
                self.error = str(e) if not isinstance(e, OSError) else "pas de réseau"
                time.sleep(delay)
                delay = min(delay * 2, 120)

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()
        return self
