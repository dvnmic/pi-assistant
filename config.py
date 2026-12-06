"""Réglages du dashboard. Modifie ici, pas dans le code."""

# Arrêts affichés. Un toucher sur l'écran passe à l'arrêt suivant.
# "kwargs" est passé tel quel à tram.next_trams(n, **kwargs).
# kwargs -> tram.next_trams(3, frm=..., to=...) ; par défaut Les Aubes -> Corum.
STOPS = [
    {"name": "Les Aubes", "dest": "Corum", "kwargs": {}},
    {"name": "Pompignan", "dest": "Corum", "kwargs": {"frm": "pompignan", "to": "corum"}},
]

# Météo (Open-Meteo, gratuit, sans clé)
LAT, LON = 43.6108, 3.8767  # Montpellier

TRAM_REFRESH = 30      # secondes
WEATHER_REFRESH = 900  # secondes
