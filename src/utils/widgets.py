"""Éléments communs : en-tête avec horloge, pied de page avec points de pagination."""
import time

from . import theme as t
from .theme import font


def header(c, title, subtitle, icon=None):
    """`icon(c)` dessine une icône à gauche (zone 0..66 px) ; le texte se décale alors."""
    c.rect((0, 0, t.W, 62), 0, t.CARD)
    if icon:
        icon(c)
    x = 74 if icon else 14
    c.text(x, 8, title, font(22, True), t.WHITE)
    c.text(x, 35, subtitle, font(16), t.GREY)
    c.text(466, 12, time.strftime("%H:%M"), font(22, True), t.WHITE, "ra")


def footer(c, error, updated, index, count):
    f = font(12)
    if error:
        c.text(12, 308, f"offline: {error}"[:46], f, t.RED, "lm")
    elif updated:
        c.text(12, 308, f"updated {time.strftime('%H:%M:%S', time.localtime(updated))}", f, t.DIM, "lm")
    else:
        c.text(12, 308, "loading...", f, t.DIM, "lm")
    for i in range(count):
        c.dot(t.W - 14 - (count - 1 - i) * 12, 308, 3.5, t.TEAL if i == index else t.DIM)
