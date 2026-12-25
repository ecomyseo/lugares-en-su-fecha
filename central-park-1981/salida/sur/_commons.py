"""python -X utf8 _commons.py buscar "consulta" ... | bajar N N ... | hoja salida.jpg N N ...
Lista acumulada en _ref/lista.json, miniaturas en _ref/NNN.jpg. Una petición cada 4 s."""
import json
import re
import sys
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw

R = Path(__file__).parent / "_ref"
L = R / "lista.json"
S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"
lista = json.loads(L.read_text(encoding="utf-8")) if L.exists() else []


def pedir(url, **kw):
    for i in range(4):
        r = S.get(url, timeout=60, **kw)
        time.sleep(4)
        if r.status_code == 200:
            return r
        print("  ", r.status_code, "espero")
        time.sleep(min(60, int(r.headers.get("Retry-After") or 20)))
    return None


def limpia(v):
    return re.sub("<[^>]+>", "", str(v)).strip()


if sys.argv[1] == "buscar":
    for q in sys.argv[2:]:
        r = pedir("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 30, "gsrsearch": q,
            "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1280})
        if not r:
            continue
        print("##", q)
        for p in sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
            i = p["imageinfo"][0]
            m = i.get("extmetadata", {})
            v = lambda k: limpia(m.get(k, {}).get("value", ""))[:160]
            if any(x["titulo"] == p["title"] for x in lista) or not re.search(r"\.(jpe?g|png|tiff?)$", p["title"], re.I):
                continue
            x = {"titulo": p["title"], "fecha": v("DateTimeOriginal"), "autor": v("Artist"), "licencia": v("LicenseShortName"),
                 "mini": i.get("thumburl"), "pagina": i.get("descriptionurl")}
            lista.append(x)
            print(len(lista) - 1, x["fecha"][:22], "|", x["titulo"][5:95])
    L.write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
else:
    ns = [int(a) for a in sys.argv[2:] if a.isdigit()]
    for n in ns:
        f = R / f"{n:03d}.jpg"
        if not f.exists():
            r = pedir(lista[n]["mini"])
            if r:
                f.write_bytes(r.content)
    if sys.argv[1] == "hoja":
        col = 4
        W = Image.new("RGB", (col * 400, ((len(ns) + col - 1) // col) * 320), "white")
        d = ImageDraw.Draw(W)
        for k, n in enumerate(ns):
            f = R / f"{n:03d}.jpg"
            if not f.exists():
                continue
            im = Image.open(f).convert("RGB")
            im.thumbnail((398, 300))
            x, y = (k % col) * 400, (k // col) * 320
            W.paste(im, (x, y))
            d.text((x + 3, y + 303), f"{n} {lista[n]['fecha'][:12]} {lista[n]['titulo'][5:52]}", fill="black")
        W.save(sys.argv[2], quality=85)
