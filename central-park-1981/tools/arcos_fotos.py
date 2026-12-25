"""Fotos libres de cada arco (Wikimedia Commons) para la pieza «arcos». Uso: python arcos_fotos.py [nombre...]

Guarda miniaturas en salida/arcos/ref/<nombre>_<n>.jpg y el crédito en salida/arcos/ref/indice.json. De una en una.
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

SAL = Path("D:/dev/central-park-1981/salida/arcos/ref")
SAL.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"
API = "https://commons.wikimedia.org/w/api.php"
Q = {"Gapstow": "Gapstow Bridge", "Balcony": "Balcony Bridge Central Park", "Dalehead": "Dalehead Arch", "Driprock": "Driprock Arch",
     "Greyshot": "Greyshot Arch", "Dipway": "Dipway Arch", "PineBank": "Pine Bank Arch", "Playmates": "Playmates Arch Central Park",
     "Willowdell": "Willowdell Arch", "Denesmouth": "Denesmouth Arch Central Park", "GreenGap": "Green Gap Arch Central Park", "Inscope": "Inscope Arch",
     "Trefoil": "Trefoil Arch Central Park", "Glade": "Glade Arch Central Park", "Riftstone": "Riftstone Arch", "Oak": "Oak Bridge Central Park",
     "Greywacke": "Greywacke Arch", "Winterdale": "Winterdale Arch", "Eaglevale": "Eaglevale Arch Central Park", "GillRustico": "Central Park Ramble bridge Gill",
     "RambleArch": "Ramble Stone Arch Central Park"}


def pedir(p):
    for _ in range(9):
        r = S.get(API, params=p, timeout=40)
        if r.status_code == 200 and r.content[:1] == b"{" and "error" not in r.json():
            return r.json()
        time.sleep(int(r.headers.get("Retry-After") or 5) + 4)
    return {}


ind = json.loads((SAL / "indice.json").read_text(encoding="utf-8")) if (SAL / "indice.json").exists() else {}
for n in (sys.argv[1:] or list(Q)):
    j = pedir({"action": "query", "format": "json", "generator": "search", "gsrsearch": Q[n], "gsrnamespace": 6, "gsrlimit": 14,
               "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1280})
    ps = sorted(j.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    k = 0
    for p in ps:
        i = (p.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata", {})
        v = lambda c: re.sub("<[^>]+>", "", str(m.get(c, {}).get("value", ""))).strip()[:160]
        lic = v("LicenseShortName")
        url = i.get("thumburl", "")
        if not url or not re.match(r"(?i)(public|cc0|cc by|no restrictions)", lic) or not url.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png")):
            continue
        r = S.get(url, timeout=60)
        if r.status_code != 200:
            time.sleep(8)
            continue
        f = f"{n}_{k}.jpg"
        (SAL / f).write_bytes(r.content)
        ind[f] = {"titulo": p["title"], "autor": v("Artist"), "licencia": lic, "enlace": i.get("descriptionurl"), "fecha": v("DateTimeOriginal")}
        k += 1
        time.sleep(1.0)
        if k >= 7:
            break
    (SAL / "indice.json").write_text(json.dumps(ind, ensure_ascii=False, indent=1), encoding="utf-8")
    print(n, k, flush=True)
    time.sleep(1.5)
