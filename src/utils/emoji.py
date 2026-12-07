"""Color emoji for the LCD text (Google Calendar titles, Telegram memos).

DejaVu/Arial have no emoji glyphs, so text is split into runs: plain text keeps the screen font,
each emoji is drawn from a color emoji font (Noto Color Emoji on the Pi, Segoe UI Emoji on
Windows), rendered once at the size the font supports and scaled to the text size.
Without an emoji font, emoji are dropped instead of showing as empty boxes.
"""
import os
import re

from PIL import Image, ImageDraw, ImageFont

_FONTS = [
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",  # apt: fonts-noto-color-emoji
    "C:/Windows/Fonts/seguiemj.ttf",
    "/System/Library/Fonts/Apple Color Emoji.ttc",
]
_RENDER_SIZE = 109  # the only size Noto Color Emoji (bitmap font) can be loaded at

_PICTO = "\u2300-\u23ff\u2600-\u27bf\u2b00-\u2bff\U0001F000-\U0001FAFF"
_MOD = "(?:\ufe0f|[\U0001F3FB-\U0001F3FF])*"  # emoji presentation selector, skin tones
_ONE = f"(?:[{_PICTO}]{_MOD}|[^\\s]\ufe0f\u20e3?)"  # a pictograph, or any char forced to emoji
EMOJI = re.compile(f"{_ONE}(?:\u200d{_ONE})*")
_STRAY = re.compile("[\ufe0f\u200d\u20e3\U0001F3FB-\U0001F3FF]")  # leftovers after a cut

_font = None
_cache = {}


def _emoji_font():
    global _font
    if _font is None:
        _font = False
        for p in _FONTS:
            if os.path.exists(p):
                try:
                    _font = ImageFont.truetype(p, _RENDER_SIZE)
                    break
                except OSError:
                    continue
    return _font


def split(s):
    """List of (is_emoji, text) runs. Plain runs lose stray joiners/selectors (no tofu boxes)."""
    runs, pos = [], 0
    for m in EMOJI.finditer(s):
        if m.start() > pos:
            runs.append((False, s[pos:m.start()]))
        runs.append((True, m.group()))
        pos = m.end()
    if pos < len(s):
        runs.append((False, s[pos:]))
    runs = [(e, t if e else _STRAY.sub("", t)) for e, t in runs]
    return [(e, t) for e, t in runs if t]


def has_emoji(s):
    return EMOJI.search(s) is not None


def image(cluster, height):
    """RGBA image of one emoji, `height` px tall, or None without an emoji font."""
    key = (cluster, height)
    if key not in _cache:
        f = _emoji_font()
        img = None
        if f:
            big = Image.new("RGBA", (_RENDER_SIZE * 4 * len(cluster), _RENDER_SIZE * 2), (0, 0, 0, 0))
            ImageDraw.Draw(big).text((0, 0), cluster, font=f, embedded_color=True)
            box = big.getbbox()
            if box:
                # Trim the sides only: keep the font's line box so small symbols stay small.
                ascent, descent = f.getmetrics()
                big = big.crop((box[0], 0, box[2], max(box[3], ascent + descent)))
                w = max(1, round(big.width * height / big.height))
                img = big.resize((w, height), Image.LANCZOS)
        _cache[key] = img
    return _cache[key]
