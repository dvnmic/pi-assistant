# pi-home

Touch dashboard for a Raspberry Pi 4 (2 GB) with a 3.5" 480x320 LCD (framebuffer `/dev/fb0`).
Tapping the right/left half of the screen goes to the next/previous screen (tram, weather,
clock, agenda, timer, YouTube live, Pi status); on-screen buttons take priority.

## Language rules

- **All code, comments, docstrings, identifiers, log/error messages, commit messages, README and
  other docs are written in English. Always.**
- The only exception is **text displayed on the LCD**, which is in French
  (the user-facing UI language).

## Layout

- `src/app.py`: main loop (update thread, touch thread, rendering to the framebuffer).
- `src/config.py`: screen list (order = tap order), coordinates, refresh intervals, touch calibration.
- `src/<feature>/`: one folder per screen (`tram`, `weather`, `clock`, `agenda`, `timer`, `live`,
  `system`), each with a `Screen` subclass.
- `src/utils/`: shared code (theme, canvas, widgets, framebuffer, touch, `Screen` base class).
- `scripts/`: shell utilities (`stream.sh` for the YouTube live) and their systemd units.

Adding a screen: create `src/<name>/screen.py` with a `Screen` subclass (`update()` fetches data,
`render(c)` draws, optional `on_tap(x, y)` for buttons), register it in `SCREEN_TYPES` in `app.py`,
then list it in `SCREENS` in `config.py`.

## Constraints

- Keep it light: Pi 4 with 2 GB RAM, no heavy dependencies (Pillow, numpy, requests, gtfs-realtime-bindings, icalendar,
  recurring-ical-events; prefer the standard library otherwise).
- Never commit secrets: the YouTube stream key lives in `~/.ytkey` and the Google Calendar secret
  iCal URL in `~/.gcal_url` (both outside the repo).
- Preview without a Pi: `python -m src --png preview.png` (demo data, one PNG per screen).
- Shell scripts must keep LF line endings (`.gitattributes` enforces it).
