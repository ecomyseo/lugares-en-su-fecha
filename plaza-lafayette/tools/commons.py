"""Baja fotos libres (Wikimedia Commons) hechas en la plaza y guarda autor y licencia.

python commons.py <carpeta_destino> [ancho]
"""
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
AGENTE = {"User-Agent": "plaza-model/1.0"}
LAT, LON = 29.94827, -90.07034


def pedir(url):
    for intento in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or intento == 3:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 20))


def main():
    destino = Path(sys.argv[1])
    destino.mkdir(parents=True, exist_ok=True)
    ancho = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
    q = {"action": "query", "generator": "geosearch", "ggscoord": f"{LAT}|{LON}", "ggsradius": 160,
         "ggsnamespace": 6, "ggslimit": 200, "prop": "imageinfo|coordinates", "colimit": 200,
         "iiprop": "url|size|extmetadata", "iiurlwidth": ancho, "format": "json"}
    datos, extra = {}, {}
    while True:
        r = json.loads(pedir(API + "?" + urllib.parse.urlencode({**q, **extra})))
        for k, v in r.get("query", {}).get("pages", {}).items():
            datos.setdefault(k, {}).update(v)
        if "continue" not in r:
            break
        extra = r["continue"]
    fichas = []
    for v in datos.values():
        i = (v.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata", {})

        def campo(c):
            return html.unescape(re.sub("<[^>]+>", "", str(m.get(c, {}).get("value", "")))).strip()

        fecha = campo("DateTimeOriginal")[:10]
        # el desfile de 2024 (137 fotos) queda fuera: la gente tapa los troncos
        if not fecha.startswith(("2017", "2021", "2024-03", "2026")) or not i.get("thumburl"):
            continue
        c = (v.get("coordinates") or [{}])[0]
        fichas.append({"titulo": v["title"][5:], "fecha": fecha, "autor": campo("Artist"),
                       "licencia": campo("LicenseShortName"), "pagina": i.get("descriptionurl"),
                       "este": round((c.get("lon", LON) - LON) * 96400, 1),
                       "norte": round((c.get("lat", LAT) - LAT) * 110900, 1), "url": i["thumburl"]})
    fichas.sort(key=lambda f: (f["fecha"], f["titulo"]))
    for n, f in enumerate(fichas):
        f["fichero"] = f"c{n:02d}.jpg"
        ruta = destino / f["fichero"]
        if not ruta.exists():
            ruta.write_bytes(pedir(f["url"]))
            time.sleep(1)
    (destino / "creditos.json").write_text(json.dumps(fichas, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in fichas:
        print(f["fichero"], f["fecha"], f["este"], f["norte"], f["titulo"][:60])


main()
