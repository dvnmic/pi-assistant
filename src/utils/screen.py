"""Classe de base d'un écran du dashboard."""


class Screen:
    refresh = 60  # secondes entre deux update()

    def __init__(self, cfg):
        self.cfg = cfg
        self.name = cfg["name"]
        self.error = None    # dernier message d'erreur (None si tout va bien)
        self.updated = None  # timestamp du dernier update() réussi

    def update(self):
        """Récupère les données (réseau...). Lancé dans un thread, peut lever une exception."""
        raise NotImplementedError

    def render(self, c):
        """Dessine l'écran sur le Canvas `c` (sous l'en-tête/pied de page communs)."""
        raise NotImplementedError

    def demo(self):
        """Remplit l'écran avec des fausses données (aperçu PNG sans réseau)."""
