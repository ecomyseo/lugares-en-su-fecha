"""Busca y baja fotos libres de Commons para la pieza bethesda (de una en una). Uso: commons_beth.py buscar | bajar n n n"""
import json
import sys
import time
from pathlib import Path

import requests

D = Path(__file__).parent / "_fotos"
D.mkdir(exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"
BUSCA = ["Bethesda Terrace", "Bethesda Fountain", "Bethesda Terrace ceiling", "Bow Bridge Central Park",
         "Minton tile Central Park", "Naumburg Bandshell",
         "Ladies Pavilion Central Park", "Bethesda Terrace stereograph"]


def get(url, **kw):
    for _ in range(5):
        r = S.get(url, timeout=60, **kw)
        if r.status_code == 200:
            return r
        time.sleep(int(r.headers.get("Retry-After") or 8) + 2)
    raise RuntimeError(url)


if sys.argv[1] == "buscar":
    out = {}
    for q in BUSCA:
        j = get("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "generator": "search", "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 30,
            "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 500}).json()
        for p in j.get("query", {}).get("pages", {}).values():
            i = p["imageinfo"][0]
            m = i.get("extmetadata", {})
            v = lambda k: m.get(k, {}).get("value", "")
            out.setdefault(p["title"], {"t": p["title"], "f": v("DateTimeOriginal")[:40], "lic": v("LicenseShortName"),
                                        "autor": v("Artist")[-80:], "thumb": i.get("thumburl"), "url": i["url"], "q": q})
        time.sleep(3)
    lista = list(out.values())
    (D / "lista.json").write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
    for n, d in enumerate(lista):
        print(n, d["t"][5:75], "|", d["f"][:10], "|", d["lic"][:12])
else:
    lista = json.loads((D / "lista.json").read_text(encoding="utf-8"))
    for n in map(int, sys.argv[2:]):
        d = lista[n]
        u = d["thumb"].replace("/500px-", "/1920px-") if d["thumb"] else d["url"]
        try:
            r = get(u)
        except RuntimeError:
            r = get(d["thumb"])
        (D / f"c{n:03d}.jpg").write_bytes(r.content)
        print(n, len(r.content) // 1000, "kB")
        time.sleep(5)
