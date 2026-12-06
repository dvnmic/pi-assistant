# pi-home

Dashboard pour écran LCD tactile 3,5" (480x320, framebuffer `/dev/fb0`) sur Raspberry Pi :
prochain tram + météo. **Un toucher sur l'écran change d'arrêt** (Les Aubes <-> Pompignan).

## Fichiers

| Fichier | Rôle |
|---|---|
| `tram_lcd.py` | Interface + boucle principale |
| `tram.py` | **Ton script tram** (à copier ici, il doit exposer `next_trams(n, **kwargs)`) |
| `config.py` | Arrêts, coordonnées météo, fréquences de rafraîchissement |
| `weather.py` | Météo Open-Meteo (sans clé) |
| `touch.py` | Lecture du tactile via `/dev/input` |
| `pi-home.service` | Démarrage automatique (systemd) |

`next_trams` doit renvoyer une liste de `(timestamp_unix, _, live_bool)`.

## Installation sur le Pi

```bash
sudo apt install -y python3-pil fonts-dejavu-core git
git clone <URL_DU_REPO> ~/pi-home
cd ~/pi-home
python3 tram_lcd.py
```

Mise à jour : `cd ~/pi-home && git pull && sudo systemctl restart pi-home` (ou relancer le script).

## Tactile

Le périphérique est détecté automatiquement. Si rien ne se passe au toucher :

```bash
cat /proc/bus/input/devices | grep -i -A4 touch    # repérer eventN
TOUCH_DEVICE=/dev/input/event0 python3 tram_lcd.py # forcer le bon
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
