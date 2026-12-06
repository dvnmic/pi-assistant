"""Réglages du dashboard. Modifie ici, pas dans le code.

Un toucher sur l'écran passe à l'écran suivant de la liste SCREENS (puis reboucle).
"""

SCREENS = [
    {"type": "tram", "name": "Les Aubes", "dest": "Corum", "frm": "les aubes", "to": "corum"},
    {"type": "tram", "name": "Pompignan", "dest": "Corum", "frm": "pompignan", "to": "corum"},
    {"type": "weather", "name": "Montpellier", "lat": 43.6108, "lon": 3.8767},
]

TRAM_REFRESH = 30      # secondes
WEATHER_REFRESH = 900  # secondes
