#!/usr/bin/env bash
# Install pi-home dependencies on the Raspberry Pi.
#   ./install.sh                  # dependencies only
#   ./install.sh --service        # + LCD dashboard at boot (systemd)
#   ./install.sh --stream         # + YouTube webcam stream at boot (systemd)
set -euo pipefail

cd "$(dirname "$0")"
DIR="$(pwd)"
USER_NAME="${SUDO_USER:-$USER}"

if [[ "$(uname -m)" != "aarch64" && "$(uname -m)" != "x86_64" ]]; then
    echo "Warning: $(uname -m) detected. Prebuilt Pillow/numpy wheels need a 64-bit OS" >&2
    echo "         (Raspberry Pi OS 64-bit); on 32-bit the install will try to compile them." >&2
fi

echo "==> System packages"
sudo apt-get update
sudo apt-get install -y curl git fonts-dejavu-core ffmpeg v4l-utils alsa-utils

if ! command -v uv >/dev/null 2>&1; then
    echo "==> Installing uv (official installer from astral.sh)"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "==> Python environment (.venv) from uv.lock"
uv sync --frozen --no-dev  # no test tools on the Pi

echo "==> Display, touch, webcam and mic access for $USER_NAME"
sudo usermod -aG video,input,audio "$USER_NAME"

chmod +x scripts/stream.sh

if [[ ! -s "$HOME/.memo_key" ]]; then
    echo "==> Memo key for the iPhone Shortcut (~/.memo_key)"
    (umask 077 && python3 -c "import secrets; print(secrets.token_urlsafe(24))" > "$HOME/.memo_key")
fi

install_unit() {  # $1 = .service file, $2 = service name
    sed -e "s|^User=.*|User=$USER_NAME|" \
        -e "s|/home/pi/pi-home|$DIR|g" \
        "$1" | sudo tee "/etc/systemd/system/$2.service" >/dev/null
    sudo systemctl daemon-reload
    sudo systemctl enable --now "$2"
    echo "Service $2 started: journalctl -u $2 -f"
}

for arg in "$@"; do
    case "$arg" in
        --service) install_unit pi-home.service pi-home ;;
        --stream)
            [[ -r "$HOME/.ytkey" ]] || echo "Warning: create ~/.ytkey first (YouTube stream key)."
            install_unit scripts/pi-stream.service pi-stream ;;
    esac
done

echo
echo "Done. Dashboard: cd $DIR && .venv/bin/python -m src"
echo "Stream:    ./scripts/stream.sh   (key in ~/.ytkey)"
echo "Memos:     key for the iPhone Shortcut: $(cat "$HOME/.memo_key")"
echo "(If you were just added to new groups, log out and back in.)"
