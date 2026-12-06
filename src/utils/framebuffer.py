"""Écriture d'une image Pillow sur /dev/fb0 (RGB565)."""
try:
    import numpy as np
except ImportError:  # plus lent mais fonctionne sans numpy
    np = None


def _rgb565(img):
    if np is not None:
        a = np.asarray(img.convert("RGB"), dtype=np.uint16)
        v = ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)
        return v.astype("<u2").tobytes()
    raw = bytearray()
    for r, g, b in img.getdata():
        raw += (((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)).to_bytes(2, "little")
    return bytes(raw)


def show(img, device="/dev/fb0"):
    with open(device, "wb") as fb:
        fb.write(_rgb565(img))
