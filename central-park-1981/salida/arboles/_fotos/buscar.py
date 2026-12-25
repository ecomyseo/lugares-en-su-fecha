"""python buscar.py : fotos libres de referencia de arbolado (solo referencia visual) -> _fotos/*.jpg y lista.json."""
import json
import re
import time
from pathlib import Path

import requests

AQUI = Path(__file__).parent
S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"
API = "https://commons.wikimedia.org/w/api.php"
out = []
for q in ["Category:The Mall (Central Park)", "Category:Central Park Mall", "Category:Autumn in Central Park", "Category:The Ramble and Lake", "Category:Central Park Ramble", "Category:The Lake (Central Park)"]:
    r = S.get(API, params={"action": "query", "format": "json", "generator": "categorymembers", "gcmtitle": q, "gcmtype": "file", "gcmlimit": 30,
                           "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 960}, timeout=40)
    print("##", q, r.status_code)
    for p in r.json().get("query", {}).get("pages", {}).values():
        i = p["imageinfo"][0]
        m = i.get("extmetadata", {})
        v = lambda k: re.sub("<[^>]+>", "", str(m.get(k, {}).get("value", ""))).strip()[:120]
        out.append({"q": q, "titulo": p["title"], "lic": v("LicenseShortName"), "autor": v("Artist"), "url": i.get("thumburl"), "pagina": i.get("descriptionurl")})
        print(len(out) - 1, p["title"][5:90], "|", v("LicenseShortName"))
    (AQUI / "lista.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    time.sleep(3)
(AQUI / "lista.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
