# pi-home

Touch dashboard for a Raspberry Pi with a 3.5" LCD (480x320, framebuffer `/dev/fb0`).
**Tap the right half of the screen for the next screen, the left half for the previous one.**
Buttons drawn on a screen (timer, memos, live) take priority over this.
The on-screen text is in French; the code and docs are in English.

| Screen | What it shows |
|---|---|
| Tram | Next two departures at Les Aubes -> Corum (TaM GTFS + realtime) |
| Weather | Montpellier today and tomorrow (Open-Meteo) |
| Clock | Big time, date and saint of the day (Nominis) |
| Agenda | Next events of your Google Calendar (secret iCal URL) |
| Timer | Kitchen timer: +1/+5/+10 min, start/pause, alarm (jumps to the screen when done) |
| Memos | Memos sent from the iPhone with Siri (jumps to the screen when one arrives or is due) |
| Live | Start/stop the YouTube live with the webcam |
| Raspberry Pi | Temperature, CPU, memory, disk, uptime, IP address |

## Dependencies

Managed with [uv](https://docs.astral.sh/uv/): declared in `pyproject.toml`, pinned in `uv.lock`.
Add one with `uv add <package>` (commit both files).

## Layout

```
src/
  app.py            main loop (update thread, touch thread, display)
  config.py         screen list/order, coordinates, refresh rates, touch calibration
  tram/ weather/ clock/ agenda/ timer/ memos/ live/ system/    one folder per screen
  utils/            theme, canvas, widgets, dates, alarm, framebuffer, touch, calibrate, screen (base class)
scripts/
  stream.sh         webcam + mic -> YouTube Live (ffmpeg)
  pi-stream.service systemd unit to stream at boot (optional)
```

To add a screen: create `src/<name>/screen.py` with a `Screen` subclass (`update()` fetches data,
`render(c)` draws, optional `on_tap(x, y)` for buttons), register it in `SCREEN_TYPES` (`app.py`)
and list it in `SCREENS` (`config.py`, the order there is the navigation order).
To hide a screen without deleting its settings, add `"hidden": True` to its entry in `SCREENS`.

## Install on the Pi

```bash
git clone https://github.com/dvnmic/pi-assistant.git ~/pi-home
cd ~/pi-home
./install.sh                 # system packages, uv, dependencies (uv sync), video/input/audio groups
.venv/bin/python -m src
```

`./install.sh --service` also installs the dashboard as a systemd service (starts at boot).

Update: `cd ~/pi-home && git pull && uv sync --frozen --no-dev && sudo systemctl restart pi-home`
(or just restart the script).
The first run downloads and parses the GTFS feed (can take a while), then it is cached.

## Google Calendar (agenda screen)

No OAuth or API key: use the private iCal link of your calendar.
Google Calendar (web) -> Settings -> your calendar -> *Integrate calendar* ->
**Secret address in iCal format**. Put it in `~/.gcal_url` (one URL per line, several calendars allowed):

```bash
echo "https://calendar.google.com/calendar/ical/....../basic.ics" > ~/.gcal_url && chmod 600 ~/.gcal_url
```

Use the **secret** address, not the *public* one (the public address only works for calendars made
public, otherwise Google answers 401/404). Anyone with the secret URL can read your calendar, so keep it
out of the repo (it lives in your home folder). If one calendar fails, the footer names it
(`agenda 2: lien refusé (401)`) and the others still show.
Recurring events are expanded; the next 7 days are fetched every 10 minutes (`AGENDA_DAYS` in `config.py`).

## Timer alarm

The alarm beeps through `aplay` (package `alsa-utils`, installed by `install.sh`). Without a speaker
it stays silent and the screen flashes instead. Use `ALARM_DEVICE` in `config.py` to pick the output.

## Memos from the iPhone ("Dis Siri, mémo maison")

Say *"Dis Siri, mémo maison"* then *"sortir le poulet à 17h"*: the memo shows up on the LCD.
The dashboard switches to the memo screen each time a memo arrives (one short beep) and again when one is due
(full-screen alert with **C'EST FAIT** / **+10 MIN** and repeated beeps, silent from 22:00 to 07:00).
The check button on each row removes a memo; taps elsewhere change screens as usual.

Understood times: `à 17h`, `à 17h30`, `17:30`, `à midi`, `demain à 8h`, `dans 20 min`, `dans 1h30`,
`dans une demi-heure`... A time already past today means tomorrow; no time = a plain note.
Memos are kept in `~/.pi_home_memos.json` (survives reboots).

**Key.** `install.sh` creates `~/.memo_key` (a random secret) and prints it. Any request without it is refused.
To make one by hand: `python3 -c "import secrets; print(secrets.token_urlsafe(24))" > ~/.memo_key && chmod 600 ~/.memo_key`.

**Shortcut "Mémo maison"** (Shortcuts app on the iPhone, *+* new shortcut, named exactly *Mémo maison*):

1. **Dicter le texte** (Dictate text).
2. **Obtenir le contenu de l'URL** (Get contents of URL): `http://<pi-address>:8765/memo`, method **POST**,
   header `Authorization` = `Bearer <your key>`, request body **JSON** with a text field `text` = *Texte dicté*.
3. **Énoncer le texte** (Speak text) with *Contenu de l'URL*: Siri reads back "Noté : Sortir le poulet, à 17h00."

**Shortcut "Mémos maison"** (optional, Siri reads the pending memos): one **Obtenir le contenu de l'URL**
action, `http://<pi-address>:8765/memos`, method **GET**, same header, then **Énoncer le texte**.

Share the shortcuts with the family through *Share > Copy iCloud link*: they contain the key, so only send them
to people you trust. Before building them, check that Siri launches the shortcut and does not create an Apple
reminder instead: name an empty shortcut *Mémo maison* and say the phrase.

**Address.** At home, use the Pi's local address (`hostname -I`). To send memos from anywhere, install
[Tailscale](https://tailscale.com/) on the Pi and on each iPhone, and use the Pi's Tailscale name instead:
nothing is opened on the router. The port is `MEMO_PORT` in `config.py`.

Test from a PC: `curl -H "Authorization: Bearer $(cat ~/.memo_key)" -d "pain dans 2 min" http://<pi-address>:8765/memo`.

## YouTube live

The live screen starts/stops `scripts/stream.sh` from the touchscreen. It shows a message when no
webcam is detected, and otherwise asks whether to start the live (green button) or lets you stop
it (red button). Taps outside the button switch to the next screen.

```bash
echo "YOUR-STREAM-KEY" > ~/.ytkey && chmod 600 ~/.ytkey    # from YouTube Studio, never commit it
./scripts/stream.sh --devices                               # list webcam and mic names
./scripts/stream.sh                                         # stream from the terminal (Ctrl+C to stop)
WIDTH=1920 HEIGHT=1080 BITRATE=4500k ./scripts/stream.sh    # other quality
./install.sh --stream                                       # stream at boot (systemd), instead of the button
```

If the mic is not `plughw:CARD=Camera,DEV=0`, set `AUDIO_DEV=...`. Software x264 encoding at 720p30
loads the Pi 4 CPU heavily, so the dashboard may lag while streaming.

## Touch

The input device is detected automatically. Calibrate it once (stop the service first if it runs):

```bash
sudo systemctl stop pi-home          # only if the service is installed
.venv/bin/python -m src --calibrate  # tap the 4 crosses shown on the LCD
.venv/bin/python -m src --touch-test # check: prints raw and pixel coordinates of each tap
```

The tap position is the median of the samples read while the finger is down (the last sample before
release is unreliable on resistive screens). Re-run `--calibrate` after upgrading from an older version.
Calibration detects swapped/inverted axes and the real raw range, and is saved to
`touch_calibration.json` (git-ignored, per device). Without it, the `TOUCH` flags in
`src/config.py` are used. To force a device: `TOUCH_DEVICE=/dev/input/event0 .venv/bin/python -m src`.

## Tests

One test file per screen in `tests/` (no network, no Pi needed):

```powershell
uv run pytest
```

## Test on a PC (Windows, macOS, Linux)

No Pi needed. Install [uv](https://docs.astral.sh/uv/) (`winget install astral-sh.uv` on Windows),
it fetches Python and the dependencies by itself:

```powershell
uv sync
uv run python -m src --window            # interactive simulator, real data
uv run python -m src --png preview.png   # one PNG per screen, demo data
```

In the simulator, a mouse click is a tap (same logic as the touchscreen: buttons first, then left half =
previous, right half = next); the Left/Right arrow keys do the same. Tram, weather, saint, agenda
(`~/.gcal_url` in your user folder) and the timer work for real. On a PC, the Pi-only parts show
placeholders: no webcam (live screen), no CPU temperature (Pi status), no alarm sound without `aplay`.
Fonts differ slightly (Arial instead of DejaVu), so spacing can vary a few pixels on the Pi.
