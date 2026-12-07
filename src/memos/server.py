"""Tiny HTTP endpoint for the iPhone Shortcuts ("Dis Siri, mémo maison").

POST /memo   body: JSON {"text": "..."} or plain text  -> adds a memo, answers a French sentence
GET  /memos                                             -> the pending memos, as a French sentence
Every request needs the header "Authorization: Bearer <key>" (key read from config.MEMO_KEY_FILE).
Answers are plain text so Siri can read them aloud.
"""
import hmac
import json
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .parse import parse, spoken

MAX_BODY = 4096


def describe(item, now=None):
    if item["due"] is None:
        return item["text"]
    return f"{item['text']}, {spoken(datetime.fromtimestamp(item['due']), now)}"


def make_handler(store, key):
    class Handler(BaseHTTPRequestHandler):
        def _answer(self, status, text):
            body = text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self):
            given = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            return bool(key) and hmac.compare_digest(given.encode(), key.encode())

        def do_GET(self):
            if self.path.rstrip("/") != "/memos":
                return self._answer(404, "Introuvable.")
            if not self._authorized():
                return self._answer(401, "Clé refusée.")
            items = store.items()
            if not items:
                return self._answer(200, "Aucun mémo.")
            n = len(items)
            listing = ". ".join(describe(i) for i in items)
            return self._answer(200, f"{n} mémo{'s' if n > 1 else ''} : {listing}.")

        def do_POST(self):
            if self.path.rstrip("/") != "/memo":
                return self._answer(404, "Introuvable.")
            if not self._authorized():
                return self._answer(401, "Clé refusée.")
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                return self._answer(413, "Message trop long.")
            raw = self.rfile.read(length).decode("utf-8", "replace")
            try:
                text = json.loads(raw)["text"] if raw.lstrip().startswith("{") else raw
                text, due = parse(str(text))
                item = store.add(text, due.timestamp() if due else None)
            except (ValueError, KeyError, TypeError) as e:
                msg = {"full": "Trop de mémos, coche-en d'abord.",
                       "too long": "Mémo trop long."}.get(str(e), "Je n'ai rien compris.")
                return self._answer(400, msg)
            print(f"[memos] added #{item['id']}: {describe(item)}", flush=True)
            return self._answer(200, f"Noté : {describe(item)}.")

        def log_message(self, fmt, *args):  # keep the journal quiet; memos are logged above
            pass

    return Handler


def start(store, key, host="0.0.0.0", port=8765):
    """Serve in a daemon thread; returns the server (`server.server_address` has the real port)."""
    server = ThreadingHTTPServer((host, port), make_handler(store, key))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
