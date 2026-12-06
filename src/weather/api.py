"""Weather from Open-Meteo (no API key)."""
import json
import urllib.request

URL = (
    "https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
    "&current=temperature_2m,weather_code"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
    "&timezone=Europe%2FParis&forecast_days=2"
)


def _day(d, i):
    return {
        "code": d["weather_code"][i],
        "min": round(d["temperature_2m_min"][i]),
        "max": round(d["temperature_2m_max"][i]),
        "rain": d["precipitation_probability_max"][i] or 0,
    }


def get_weather(lat, lon):
    """Return {"temp", "code", "today": {...}, "tomorrow": {...}}."""
    with urllib.request.urlopen(URL.format(lat=lat, lon=lon), timeout=8) as r:
        j = json.load(r)
    c, d = j["current"], j["daily"]
    return {
        "temp": round(c["temperature_2m"]),
        "code": c["weather_code"],
        "today": _day(d, 0),
        "tomorrow": _day(d, 1),
    }


def describe(code):
    """WMO weather code -> (icon kind, French label)."""
    if code == 0:
        return "sun", "Dégagé"
    if code in (1, 2):
        return "partly", "Éclaircies"
    if code == 3:
        return "cloud", "Couvert"
    if code in (45, 48):
        return "fog", "Brouillard"
    if code in (51, 53, 55, 56, 57):
        return "rain", "Bruine"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "rain", "Pluie"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow", "Neige"
    if code in (95, 96, 99):
        return "storm", "Orage"
    return "cloud", "Variable"
