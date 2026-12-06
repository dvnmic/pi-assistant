#!/usr/bin/env bash
# Installe les dépendances de pi-home sur le Raspberry Pi.
#   ./install.sh                  # dépendances seulement
#   ./install.sh --service        # + dashboard LCD au boot (systemd)
#   ./install.sh --stream         # + stream webcam YouTube au boot (systemd)
set -euo pipefail

cd "$(dirname "$0")"
DIR="$(pwd)"
USER_NAME="${SUDO_USER:-$USER}"

echo "==> Paquets système"
sudo apt-get update
sudo apt-get install -y python3-pil python3-numpy python3-venv fonts-dejavu-core git \
    ffmpeg v4l-utils alsa-utils

echo "==> Environnement Python (.venv)"
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo "==> Accès écran, tactile, webcam et micro pour $USER_NAME"
sudo usermod -aG video,input,audio "$USER_NAME"

chmod +x scripts/stream.sh

install_unit() {  # $1 = fichier .service, $2 = nom du service
    sed -e "s|^User=.*|User=$USER_NAME|" \
        -e "s|/home/pi/pi-home|$DIR|g" \
        "$1" | sudo tee "/etc/systemd/system/$2.service" >/dev/null
    sudo systemctl daemon-reload
    sudo systemctl enable --now "$2"
    echo "Service $2 démarré : journalctl -u $2 -f"
}

for arg in "$@"; do
    case "$arg" in
        --service) install_unit pi-home.service pi-home ;;
        --stream)
            [[ -r "$HOME/.ytkey" ]] || echo "Attention : crée d'abord ~/.ytkey (clé YouTube)."
            install_unit scripts/pi-stream.service pi-stream ;;
    esac
done

echo
echo "Terminé. Dashboard : cd $DIR && .venv/bin/python -m src"
echo "Stream : ./scripts/stream.sh   (clé dans ~/.ytkey)"
echo "(Si tu viens d'être ajouté aux groupes, reconnecte-toi.)"
