# pi-home

Dashboard pour écran LCD tactile 3,5" (480x320, framebuffer `/dev/fb0`) sur Raspberry Pi.
**Un toucher sur l'écran passe à l'écran suivant** : Les Aubes -> Pompignan -> Météo -> ...

## Structure

```
src/
  app.py            boucle principale (écrans, threads, tactile, affichage)
  config.py         liste des écrans, coordonnées météo, rafraîchissements
  tram/             gtfs.py (données TaM GTFS + temps réel), screen.py (écran)
  weather/          api.py (Open-Meteo), icons.py, screen.py (écran)
  utils/            theme, canvas, widgets (en-tête/pied), framebuffer, touch, screen (classe de base)
```

Ajouter un écran : créer un dossier `src/<nom>/` avec une classe qui hérite de `utils.screen.Screen`
(`update()` récupère les données, `render(c)` dessine), l'enregistrer dans `SCREEN_TYPES` (`app.py`)
et l'ajouter dans `SCREENS` (`config.py`).

## Installation sur le Pi

```bash
git clone https://github.com/dvnmic/pi-assistant.git ~/pi-home
cd ~/pi-home
./install.sh            # paquets, venv, dépendances, groupes video/input
.venv/bin/python -m src
```

`./install.sh --service` installe en plus le démarrage automatique (systemd).

Mise à jour : `cd ~/pi-home && git pull && sudo systemctl restart pi-home` (ou relancer le script).
Le premier lancement télécharge et analyse le GTFS (quelques dizaines de secondes), ensuite c'est en cache.

## Tactile

Le périphérique est détecté automatiquement. Si rien ne se passe au toucher :

```bash
cat /proc/bus/input/devices | grep -i -A4 touch    # repérer eventN
TOUCH_DEVICE=/dev/input/event0 .venv/bin/python -m src
```

## Aperçu sans Pi

```bash
pip install pillow
python -m src --png apercu.png   # un PNG par écran, données de démo
```
