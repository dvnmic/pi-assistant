# pi-home

Touch dashboard for a Raspberry Pi with a 3.5" LCD (480x320, framebuffer `/dev/fb0`).
**Tap the screen to switch screens**: tram (Les Aubes) -> weather (Montpellier) -> YouTube live -> ...
The on-screen text is in French; the code and docs are in English.

## Layout

```
src/
  app.py            main loop (update thread, touch thread, display)
  config.py         screen list, coordinates, refresh rates, touch calibration
  tram/             gtfs.py (TaM GTFS + realtime), screen.py (next two trams)
  weather/          api.py (Open-Meteo), icons.py, screen.py (today + tomorrow)
  live/             stream.py (start/stop stream.sh), screen.py (start/stop buttons)
  utils/            theme, canvas, widgets, framebuffer, touch, screen (base class)
scripts/
  stream.sh         webcam + mic -> YouTube Live (ffmpeg)
  pi-stream.service systemd unit to stream at boot (optional)
```

To add a screen: create `src/<name>/screen.py` with a `Screen` subclass (`update()` fetches data,
`render(c)` draws, optional `on_tap(x, y)` for buttons), register it in `SCREEN_TYPES` (`app.py`)
and list it in `SCREENS` (`config.py`).

## Install on the Pi

```bash
git clone https://github.com/dvnmic/pi-assistant.git ~/pi-home
cd ~/pi-home
./install.sh                 # packages, venv, dependencies, video/input/audio groups
.venv/bin/python -m src
```

`./install.sh --service` also installs the dashboard as a systemd service (starts at boot).

Update: `cd ~/pi-home && git pull && sudo systemctl restart pi-home` (or just restart the script).
The first run downloads and parses the GTFS feed (can take a while), then it is cached.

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

Calibration detects swapped/inverted axes and the real raw range, and is saved to
`touch_calibration.json` (git-ignored, per device). Without it, the `TOUCH` flags in
`src/config.py` are used. To force a device: `TOUCH_DEVICE=/dev/input/event0 .venv/bin/python -m src`.

## Preview without a Pi

```bash
pip install pillow
python -m src --png preview.png    # one PNG per screen, demo data
```
