"""Météo via Open-Meteo (pas de clé API)."""
import json
import urllib.request

URL = (
    "https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
    "&current=temperature_2m,weather_code"
    "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
    "&timezone=Europe%2FParis&forecast_days=1"
)


def get_weather(lat, lon):
    with urllib.request.urlopen(URL.format(lat=lat, lon=lon), timeout=8) as r:
        j = json.load(r)
    c, d = j["current"], j["daily"]
    return {
        "temp": round(c["temperature_2m"]),
        "code": c["weather_code"],
        "min": round(d["temperature_2m_min"][0]),
        "max": round(d["temperature_2m_max"][0]),
        "rain": d["precipitation_probability_max"][0] or 0,
    }


def describe(code):
    """Code WMO -> (type d'icône, libellé)."""
    if code == 0:
        return "sun", "Clear"
    if code in (1, 2):
        return "partly", "Partly cloudy"
    if code == 3:
        return "cloud", "Overcast"
    if code in (45, 48):
        return "fog", "Fog"
    if code in (51, 53, 55, 56, 57):
        return "rain", "Drizzle"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "rain", "Rain"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow", "Snow"
    if code in (95, 96, 99):
        return "storm", "Thunderstorm"
    return "cloud", "Unknown"
