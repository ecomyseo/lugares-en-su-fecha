"""Sonidos de ambiente con licencia libre de Wikimedia Commons.

    python tools/sonidos.py buscar <texto>       -> candidatos con duración, licencia y autor
    python tools/sonidos.py bajar "<File:...>" <nombre>   -> D:/dev/verrazano-1980_dl/sonidos/<nombre>.<ext> y su crédito en datos/creditos.txt
"""
import re
import sys
import time
from pathlib import Path

import requests

SAL = Path("D:/dev/verrazano-1980_dl/sonidos")
SAL.mkdir(parents=True, exist_ok=True)
CRED = Path("D:/dev/verrazano-1980/datos/creditos.txt")
S = requests.Session()
S.headers["User-Agent"] = "bridge-model/1.0"
API = "https://commons.wikimedia.org/w/api.php"


def pedir(**p):
    for _ in range(5):
        r = S.get(API, params=dict(p, format="json", maxlag=5), timeout=60)
        if r.status_code == 429 or "maxlag" in r.text[:200]:
            time.sleep(int(r.headers.get("Retry-After", 5)))
            continue
        return r.json()
    raise SystemExit("la API no responde")


def ficha(p):
    i = p["imageinfo"][0]
    m = i.get("extmetadata", {})
    v = lambda k: re.sub(r"<[^>]+>|\s+", " ", m.get(k, {}).get("value", "")).strip()
    dur = next((x["value"] for x in i.get("metadata") or [] if x["name"] in ("length", "playtime_seconds")), None)
    return {"titulo": p["title"], "url": i["url"], "mime": i["mime"], "s": dur, "licencia": v("LicenseShortName"), "autor": v("Artist")[:60],
            "desc": v("ImageDescription")[:110]}


def buscar(texto):
    d = pedir(action="query", generator="search", gsrsearch=f"filetype:audio {texto}", gsrnamespace=6, gsrlimit=20, prop="imageinfo",
              iiprop="url|mime|extmetadata|metadata")
    for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        f = ficha(p)
        print(f"{f['titulo']} | {f['s']} s | {f['licencia']} | {f['autor']} | {f['desc']}")


def bajar(titulo, nombre):
    d = pedir(action="query", titles=titulo, prop="imageinfo", iiprop="url|mime|extmetadata|metadata")
    f = ficha(next(iter(d["query"]["pages"].values())))
    b = S.get(f["url"], timeout=180)
    b.raise_for_status()
    destino = SAL / f"{nombre}{Path(f['url'].split('?')[0]).suffix}"
    destino.write_bytes(b.content)
    linea = f"Sonido {nombre}: {f['titulo']} | {f['autor']} | {f['licencia']} | https://commons.wikimedia.org/wiki/{f['titulo'].replace(' ', '_')}\n"
    texto = CRED.read_text(encoding="utf-8") if CRED.exists() else ""
    if linea not in texto:
        CRED.write_text(texto.rstrip("\n") + "\n" + linea, encoding="utf-8")
    print(destino, len(b.content) // 1024, "KB", f["licencia"])


if __name__ == "__main__":
    buscar(" ".join(sys.argv[2:])) if sys.argv[1] == "buscar" else bajar(sys.argv[2], sys.argv[3])
