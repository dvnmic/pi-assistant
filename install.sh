#!/usr/bin/env bash
# Installe les dépendances de pi-home sur le Raspberry Pi.
#   ./install.sh            # dépendances seulement
#   ./install.sh --service  # + démarrage automatique au boot (systemd)
set -euo pipefail

cd "$(dirname "$0")"
DIR="$(pwd)"
USER_NAME="${SUDO_USER:-$USER}"

echo "==> Paquets système"
sudo apt-get update
sudo apt-get install -y python3-pil python3-numpy python3-venv fonts-dejavu-core git

echo "==> Environnement Python (.venv)"
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo "==> Accès écran et tactile pour $USER_NAME"
sudo usermod -aG video,input "$USER_NAME"

if [[ "${1:-}" == "--service" ]]; then
    echo "==> Service systemd"
    sed -e "s|^User=.*|User=$USER_NAME|" \
        -e "s|/home/pi/pi-home|$DIR|g" \
        pi-home.service | sudo tee /etc/systemd/system/pi-home.service >/dev/null
    sudo systemctl daemon-reload
    sudo systemctl enable --now pi-home
    echo "Service démarré : journalctl -u pi-home -f"
else
    echo
    echo "Terminé. Lancer :  cd $DIR && .venv/bin/python -m src"
    echo "Démarrage auto :   ./install.sh --service"
fi
echo "(Si tu viens d'être ajouté aux groupes video/input, reconnecte-toi.)"
