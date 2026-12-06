"""Réglages du dashboard. Modifie ici, pas dans le code."""

# Arrêts affichés. Un toucher sur l'écran passe à l'arrêt suivant.
# "kwargs" est passé tel quel à tram.next_trams(n, **kwargs).
# Les Aubes = comportement actuel de ton tram.py (aucun argument).
# Pompignan : adapte kwargs selon ton tram.py (ex. {"stop": "Pompignan"}).
STOPS = [
    {"name": "Les Aubes", "dest": "Corum", "kwargs": {}},
    {"name": "Pompignan", "dest": "Corum", "kwargs": {"stop": "Pompignan"}},
]

# Météo (Open-Meteo, gratuit, sans clé)
LAT, LON = 43.6108, 3.8767  # Montpellier

TRAM_REFRESH = 30      # secondes
WEATHER_REFRESH = 900  # secondes
