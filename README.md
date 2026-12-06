# pi-home

Dashboard pour écran LCD tactile 3,5" (480x320, framebuffer `/dev/fb0`) sur Raspberry Pi :
prochain tram + météo. **Un toucher sur l'écran change d'arrêt** (Les Aubes <-> Pompignan).

## Fichiers

| Fichier | Rôle |
|---|---|
| `tram_lcd.py` | Interface + boucle principale |
| `tram.py` | Prochains trams TaM (GTFS + temps réel) ; `python3 tram.py pompignan corum` pour tester en ligne de commande |
| `config.py` | Arrêts, coordonnées météo, fréquences de rafraîchissement |
| `weather.py` | Météo Open-Meteo (sans clé) |
| `touch.py` | Lecture du tactile via `/dev/input` |
| `pi-home.service` | Démarrage automatique (systemd) |

## Installation sur le Pi

```bash
git clone https://github.com/dvnmic/pi-assistant.git ~/pi-home
cd ~/pi-home
./install.sh            # paquets, venv, dépendances, groupes video/input
.venv/bin/python tram_lcd.py
```

`./install.sh --service` installe en plus le démarrage automatique (systemd).

Mise à jour : `cd ~/pi-home && git pull && sudo systemctl restart pi-home` (ou relancer le script). Le premier lancement télécharge et analyse le GTFS (quelques dizaines de secondes), ensuite c'est mis en cache.

## Tactile

Le périphérique est détecté automatiquement. Si rien ne se passe au toucher :

```bash
cat /proc/bus/input/devices | grep -i -A4 touch    # repérer eventN
TOUCH_DEVICE=/dev/input/event0 .venv/bin/python tram_lcd.py # forcer le bon
```

L'utilisateur doit être dans les groupes `video` et `input`.

## Démarrage automatique

```bash
sudo cp pi-home.service /etc/systemd/system/
sudo systemctl enable --now pi-home
```

(Adapter `User` et les chemins dans le fichier si ton utilisateur n'est pas `pi`.)

## Aperçu sans Pi

```bash
pip install pillow
python tram_lcd.py --png apercu.png   # génère apercu_0.png, apercu_1.png
```
