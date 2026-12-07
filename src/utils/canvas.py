"""Thin Pillow wrapper: coordinates are screen pixels, drawing happens at 2x."""
from PIL import Image, ImageDraw

from . import emoji
from . import theme as t


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (t.W * t.S, t.H * t.S), t.BG)
        self.d = ImageDraw.Draw(self.img)

    def rect(self, box, r, fill):
        self.d.rounded_rectangle([v * t.S for v in box], radius=r * t.S, fill=fill)

    def text(self, x, y, s, font, fill, anchor="la"):
        if not emoji.has_emoji(s):
            self.d.text((x * t.S, y * t.S), s, font=font, fill=fill, anchor=anchor)
            return
        # Mixed text: lay the runs out left to right, emoji pasted as color images.
        h, v = anchor[0], anchor[1]
        x0 = x * t.S - {"l": 0, "m": 0.5, "r": 1}[h] * self.width(s, font) * t.S
        ascent, descent = font.getmetrics()
        baseline = y * t.S + {"a": ascent, "m": (ascent - descent) / 2, "s": 0, "d": -descent}.get(v, ascent)
        for is_emoji, run in emoji.split(s):
            if is_emoji:
                img = emoji.image(run, self._emoji_height(font))
                if img:
                    top = round(baseline - (ascent - descent) / 2 - img.height / 2)
                    self.img.paste(img, (round(x0), top), img)
                    x0 += img.width
            else:
                self.d.text((x0, baseline), run, font=font, fill=fill, anchor="ls")
                x0 += self.d.textlength(run, font=font)

    @staticmethod
    def _emoji_height(font):
        return round(font.size * 1.1)

    def width(self, s, font):
        if not emoji.has_emoji(s):
            return self.d.textlength(s, font=font) / t.S
        total = 0
        for is_emoji, run in emoji.split(s):
            if is_emoji:
                img = emoji.image(run, self._emoji_height(font))
                total += img.width if img else 0
            else:
                total += self.d.textlength(run, font=font)
        return total / t.S

    def fit(self, s, font, max_width):
        """Shorten `s` with an ellipsis so it fits in `max_width` pixels."""
        if self.width(s, font) <= max_width:
            return s
        while s and self.width(s + "…", font) > max_width:
            m = None
            for m in emoji.EMOJI.finditer(s):
                pass
            # drop a whole emoji at once, never half of a sequence
            s = s[:m.start()] if m and m.end() == len(s) else s[:-1]
        return s.rstrip() + "…"

    def dot(self, x, y, r, fill):
        self.d.ellipse([(x - r) * t.S, (y - r) * t.S, (x + r) * t.S, (y + r) * t.S], fill=fill)

    def line(self, pts, w, fill):
        self.d.line([(x * t.S, y * t.S) for x, y in pts], fill=fill, width=max(1, int(w * t.S)))

    def poly(self, pts, fill):
        self.d.polygon([(x * t.S, y * t.S) for x, y in pts], fill=fill)

    def result(self):
        return self.img.resize((t.W, t.H), Image.LANCZOS)
