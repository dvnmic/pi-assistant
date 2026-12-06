"""Dimensions, colors and fonts shared by every screen."""
import os

from PIL import ImageFont

W, H, S = 480, 320, 2  # logical size; drawn at 2x then downscaled for smooth edges

BG, CARD, TEAL = (11, 16, 32), (22, 30, 56), (0, 184, 169)
WHITE, GREY, DIM = (240, 244, 255), (140, 150, 180), (90, 100, 130)
GREEN, ORANGE, RED = (60, 210, 120), (255, 170, 60), (255, 90, 90)
HOT, COLD = (255, 150, 70), (130, 210, 255)  # temperature highs / lows

_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
_REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]
_cache = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _cache:
        for p in (_BOLD if bold else _REG):
            if os.path.exists(p):
                _cache[key] = ImageFont.truetype(p, size * S)
                break
        else:
            _cache[key] = ImageFont.load_default()
    return _cache[key]
