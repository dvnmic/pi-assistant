"""Saint of the day from the Nominis (CEF) JSON endpoint (today's saint, no API key)."""
import json
import urllib.request

URL = "https://nominis.cef.fr/json/saintdujour.php"


def get_saint():
    """Return today's saint name, e.g. 'Saint Nicolas de Myre'."""
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        j = json.load(r)
    return j["response"]["saintdujour"]["nom"].strip()
