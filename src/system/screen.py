"""Raspberry Pi status screen: temperature, CPU, memory, disk, uptime, IP address."""
from .. import config
from ..utils import theme as t
from ..utils.screen import Screen
from ..utils.theme import font
from ..utils.widgets import header
from . import stats

COLS = [(12, 234), (246, 468)]
ROWS = [(72, 140), (148, 216), (224, 292)]


def chip_icon(c):
    c.rect((22, 16, 52, 46), 6, t.TEAL)
    c.rect((29, 23, 45, 39), 3, t.CARD)
    for k in range(3):
        c.line([(28 + k * 8, 11), (28 + k * 8, 16)], 2, t.GREY)
        c.line([(28 + k * 8, 46), (28 + k * 8, 51)], 2, t.GREY)
        c.line([(17, 24 + k * 8), (22, 24 + k * 8)], 2, t.GREY)
        c.line([(52, 24 + k * 8), (57, 24 + k * 8)], 2, t.GREY)


def level_color(pct, warn=70, crit=90):
    return t.GREEN if pct < warn else t.ORANGE if pct < crit else t.RED


class SystemScreen(Screen):
    refresh = config.SYSTEM_REFRESH

    def __init__(self, cfg):
        super().__init__(cfg)
        self.cpu_meter = stats.CpuMeter()
        self.data = {}

    def update(self):
        self.data = {
            "temp": stats.cpu_temp(),
            "cpu": self.cpu_meter.percent(),
            "mem": stats.memory(),
            "disk": stats.disk(),
            "uptime": stats.uptime_seconds(),
            "ip": stats.ip_address(),
        }

    def status_text(self):
        return ""

    def demo(self):
        self.data = {"temp": 54.2, "cpu": 23.0, "mem": (612, 1900), "disk": (6.4, 30.0),
                     "uptime": 3 * 86400 + 4 * 3600, "ip": "192.168.1.42"}
        self.updated = 1

    def _tile(self, c, col, row, label, value, color, fraction=None, sub=None):
        x0, x1 = COLS[col]
        y0, y1 = ROWS[row]
        c.rect((x0, y0, x1, y1), 12, t.CARD)
        c.text(x0 + 14, y0 + 9, label, font(12, True), t.GREY)
        c.text(x0 + 14, y0 + 24, value, font(28, True), color)
        if sub:
            c.text(x1 - 14, y0 + 36, sub, font(12), t.GREY, "ra")
        if fraction is not None:
            c.rect((x0 + 14, y1 - 14, x1 - 14, y1 - 8), 3, t.DIM)
            w = (x1 - x0 - 28) * min(max(fraction, 0), 1)
            if w > 6:
                c.rect((x0 + 14, y1 - 14, x0 + 14 + w, y1 - 8), 3, color)

    def render(self, c):
        d = self.data
        header(c, self.cfg["name"], "État du système", chip_icon)
        na = "—"

        temp = d.get("temp")
        if temp is None:
            self._tile(c, 0, 0, "TEMPÉRATURE", na, t.GREY)
        else:  # 40..85 °C mapped onto the bar
            color = t.GREEN if temp < 60 else t.ORANGE if temp < 75 else t.RED
            self._tile(c, 0, 0, "TEMPÉRATURE", f"{temp:.0f}°C", color, (temp - 40) / 45)

        cpu = d.get("cpu")
        if cpu is None:
            self._tile(c, 1, 0, "PROCESSEUR", na, t.GREY)
        else:
            self._tile(c, 1, 0, "PROCESSEUR", f"{cpu:.0f}%", level_color(cpu), cpu / 100)

        mem = d.get("mem")
        if mem:
            pct = 100 * mem[0] / mem[1]
            self._tile(c, 0, 1, "MÉMOIRE", f"{pct:.0f}%", level_color(pct), pct / 100,
                       f"{mem[0]} / {mem[1]} Mo")
        else:
            self._tile(c, 0, 1, "MÉMOIRE", na, t.GREY)

        disk = d.get("disk")
        if disk:
            pct = 100 * disk[0] / disk[1]
            self._tile(c, 1, 1, "DISQUE", f"{pct:.0f}%", level_color(pct, 80, 95), pct / 100,
                       f"{disk[0]:.1f} / {disk[1]:.0f} Go")
        else:
            self._tile(c, 1, 1, "DISQUE", na, t.GREY)

        up = d.get("uptime")
        self._tile(c, 0, 2, "ALLUMÉ DEPUIS", stats.format_uptime(up) if up is not None else na, t.WHITE)
        self._tile(c, 1, 2, "ADRESSE IP", d.get("ip") or "Hors ligne", t.TEAL if d.get("ip") else t.RED)
