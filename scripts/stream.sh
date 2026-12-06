#!/usr/bin/env bash
# Stream webcam + micro vers YouTube Live (RTMP) avec ffmpeg.
#
# La clé de stream est lue dans ~/.ytkey (jamais dans le repo) :
#   echo "xxxx-xxxx-xxxx-xxxx-xxxx" > ~/.ytkey && chmod 600 ~/.ytkey
#
# Réglages modifiables par variables d'environnement, ex. :
#   WIDTH=1920 HEIGHT=1080 BITRATE=4500k ./scripts/stream.sh
#   ./scripts/stream.sh --devices      # liste les périphériques audio/vidéo

# ---- Réglages (surchargeables) ----
WIDTH=${WIDTH:-1280}
HEIGHT=${HEIGHT:-720}
FPS=${FPS:-30}
BITRATE=${BITRATE:-2500k}   # 1080p: 4500k | 720p: 2500k | 480p: 1000k
PRESET=${PRESET:-ultrafast}
AUDIO_DEV=${AUDIO_DEV:-plughw:CARD=Camera,DEV=0}
VIDEO_DEV=${VIDEO_DEV:-/dev/video0}
KEY_FILE=${KEY_FILE:-$HOME/.ytkey}
# -----------------------------------

if [[ "${1:-}" == "--devices" ]]; then
    echo "== Vidéo =="; ls /dev/video* 2>/dev/null
    v4l2-ctl --list-formats-ext -d "$VIDEO_DEV" 2>/dev/null || true
    echo "== Audio (entrées) =="; arecord -L | grep -E '^(plughw|hw):' || true
    exit 0
fi

if [[ ! -r "$KEY_FILE" ]]; then
    echo "Clé YouTube introuvable : $KEY_FILE" >&2
    exit 1
fi
KEY=$(tr -d '[:space:]' < "$KEY_FILE")

# Attendre que la webcam soit présente
while [ ! -e "$VIDEO_DEV" ]; do sleep 5; done

exec ffmpeg -hide_banner -loglevel warning -stats \
  -f v4l2 -input_format mjpeg -video_size "${WIDTH}x${HEIGHT}" -framerate "$FPS" -i "$VIDEO_DEV" \
  -f alsa -ac 1 -ar 48000 -i "$AUDIO_DEV" \
  -c:v libx264 -preset "$PRESET" -tune zerolatency \
  -b:v "$BITRATE" -maxrate "$BITRATE" -bufsize "$(( ${BITRATE%k} * 2 ))k" \
  -g "$(( FPS * 2 ))" -pix_fmt yuv420p \
  -c:a aac -b:a 128k -ar 44100 \
  -f flv "rtmp://a.rtmp.youtube.com/live2/$KEY"
