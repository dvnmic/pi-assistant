"""Thin Pillow wrapper: coordinates are screen pixels, drawing happens at 2x."""
from PIL import Image, ImageDraw

from . import theme as t


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (t.W * t.S, t.H * t.S), t.BG)
        self.d = ImageDraw.Draw(self.img)

    def rect(self, box, r, fill):
        self.d.rounded_rectangle([v * t.S for v in box], radius=r * t.S, fill=fill)

    def text(self, x, y, s, font, fill, anchor="la"):
        self.d.text((x * t.S, y * t.S), s, font=font, fill=fill, anchor=anchor)

    def width(self, s, font):
        return self.d.textlength(s, font=font) / t.S

    def fit(self, s, font, max_width):
        """Shorten `s` with an ellipsis so it fits in `max_width` pixels."""
        if self.width(s, font) <= max_width:
            return s
        while s and self.width(s + "…", font) > max_width:
            s = s[:-1]
        return s.rstrip() + "…"

    def dot(self, x, y, r, fill):
        self.d.ellipse([(x - r) * t.S, (y - r) * t.S, (x + r) * t.S, (y + r) * t.S], fill=fill)

    def line(self, pts, w, fill):
        self.d.line([(x * t.S, y * t.S) for x, y in pts], fill=fill, width=max(1, int(w * t.S)))

    def poly(self, pts, fill):
        self.d.polygon([(x * t.S, y * t.S) for x, y in pts], fill=fill)

    def result(self):
        return self.img.resize((t.W, t.H), Image.LANCZOS)
