# pi-home

Touch dashboard for a Raspberry Pi 4 (2 GB) with a 3.5" 480x320 LCD (framebuffer `/dev/fb0`).
Tapping the right/left half of the screen goes to the next/previous screen (tram, weather,
clock, agenda, timer, memos, YouTube live, Pi status); on-screen buttons take priority.

## Language rules

- **All code, comments, docstrings, identifiers, log/error messages, commit messages, README and
  other docs are written in English. Always.**
- The only exception is **text displayed on the LCD**, which is in French
  (the user-facing UI language).

## Layout

- `src/app.py`: main loop (update thread, touch thread, rendering to the framebuffer).
- `src/config.py`: screen list (order = tap order), coordinates, refresh intervals, touch calibration.
- `src/<feature>/`: one folder per screen (`tram`, `weather`, `clock`, `agenda`, `timer`, `memos`,
  `live`, `system`), each with a `Screen` subclass.
- `src/utils/`: shared code (theme, canvas, widgets, framebuffer, touch, `Screen` base class).
- `scripts/`: shell utilities (`stream.sh` for the YouTube live) and their systemd units.

Adding a screen: create `src/<name>/screen.py` with a `Screen` subclass (`update()` fetches data,
`render(c)` draws, optional `on_tap(x, y)` for buttons), register it in `SCREEN_TYPES` in `app.py`,
then list it in `SCREENS` in `config.py`.

## Constraints

- Keep it light: Pi 4 with 2 GB RAM, so no heavy dependencies; prefer the standard library.
- Dependencies are managed with **uv**: `pyproject.toml` + `uv.lock` (`uv add <pkg>`, `uv sync`,
  `uv run python -m src ...`). Commit both files; do not recreate `requirements.txt`.
- Never commit secrets: the YouTube stream key lives in `~/.ytkey` and the Google Calendar secret
  iCal URL in `~/.gcal_url`, the Telegram bot token in `~/.tgtoken` (all outside the repo).
- Preview without a Pi: `uv run python -m src --png preview.png` (demo data, one PNG per screen) or
  `uv run python -m src --window` (interactive desktop simulator).
- Tests: `uv run pytest` (one file per screen in `tests/`, no network: mock fetches with
  monkeypatch). Add or update the screen's test when changing a screen; keep them passing.
- Shell scripts must keep LF line endings (`.gitattributes` enforces it).
