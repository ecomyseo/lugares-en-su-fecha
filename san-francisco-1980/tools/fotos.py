"""Fotos de referencia con licencia libre: Wikimedia Commons, Biblioteca del Congreso (LoC) y KartaView (calle, CC BY-SA).

    python -X utf8 tools/fotos.py buscar "Flood Mansion San Francisco 1980" [--max=60]        busca en Commons
    python -X utf8 tools/fotos.py categoria "Huntington Park (San Francisco)" [--max=200]      ficheros de una categoría de Commons (y sus subcategorías)
    python -X utf8 tools/fotos.py bajar <area> "File:Título exacto.jpg" ["File:Otra.jpg" ...] [--ancho=2560]
    python -X utf8 tools/fotos.py loc "San Francisco cable railway California street" [--max=50]
    python -X utf8 tools/fotos.py bajar-url <area> <url de la imagen> --titulo=... --autor=... --licencia=... --pagina=... --fecha=...
    python -X utf8 tools/fotos.py calle <lat> <lon> [radio en metros]                          fotos de KartaView alrededor de un punto

Lo bajado queda en referencia/<area>/ con su autor, fecha y licencia en referencia/<area>/indice.json. Varias órdenes a la vez se ponen en fila solas
(las webs cortan a quien pide muy seguido).
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

RAIZ = Path("D:/dev/san-francisco-1980")
REF = RAIZ / "referencia"
API = "https://commons.wikimedia.org/w/api.php"
S = requests.Session()
S.headers["User-Agent"] = "map-research/1.0"
LIBRES = re.compile(r"public domain|^pd|cc0|cc[ -]by|no restrictions|attribution|no known", re.I)


class Fila:
    """Cerrojo entre procesos: una petición cada vez a cada web, con su respiro."""

    def __init__(self, web, respiro=1.0):
        self.f, self.respiro = RAIZ / "datos" / f".fila_{web}", respiro

    def __enter__(self):
        t0 = time.time()
        while True:
            try:
                self.d = os.open(self.f, os.O_CREAT | os.O_EXCL)
                return self
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - self.f.stat().st_mtime > 90:
                        self.f.unlink()
                except OSError:
                    pass
                if time.time() - t0 > 240:
                    raise SystemExit("la fila no avanza")
                time.sleep(.3)

    def __exit__(self, *_):
        time.sleep(self.respiro)
        os.close(self.d)
        try:
            self.f.unlink()
        except OSError:
            pass


def pide(url, web, respiro=1.0, **k):
    r = None
    for i in range(6):
        with Fila(web, respiro):
            try:
                r = S.get(url, timeout=60, **k)
            except requests.RequestException as e:
                print("   aviso:", str(e)[:120])
                continue
        if r.status_code == 200:
            return r
        time.sleep(int(r.headers.get("Retry-After") or 4) + 2 * i)
    raise SystemExit(f"no responde {url[:80]} ({r.status_code if r is not None else 'sin conexión'})")


def opcion(nombre, defecto):
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{nombre}=")), defecto)


def limpia(p):
    i = (p.get("imageinfo") or [{}])[0]
    m = i.get("extmetadata", {})
    v = lambda k, n=160: re.sub(r"\s+", " ", re.sub("<[^>]+>", "", str(m.get(k, {}).get("value", ""))))[:n].strip()
    return {"titulo": p["title"], "fecha": v("DateTimeOriginal", 60), "autor": v("Artist", 80), "licencia": v("LicenseShortName", 40), "ancho": i.get("width"),
            "alto": i.get("height"), "mini": i.get("thumburl") or i.get("url"), "pagina": i.get("descriptionurl"), "desc": v("ImageDescription"),
            "gps": [v("GPSLatitude", 12), v("GPSLongitude", 12)]}


def commons(params, tope, ancho=2560):
    out, cont = [], {}
    while len(out) < tope:
        for i in range(6):
            j = pide(API, "commons", params={"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": ancho, **params, **cont}).json()
            if "error" not in j:
                break
            time.sleep(4 + 4 * i)
        else:
            print("Commons responde con error (no es que no haya fotos):", j["error"].get("info", "")[:120], "| prueba con «categoria» o repite más tarde")
            break
        out += [limpia(p) for p in j.get("query", {}).get("pages", {}).values()]
        cont = j.get("continue")
        if not cont:
            break
    return out[:tope]


def pinta(fotos):
    for f in sorted(fotos, key=lambda f: f["fecha"]):
        print(f"{f['titulo']} | {f['fecha']} | {f['licencia']} | {f['ancho']}x{f['alto']} | {f['autor'][:40]} | {f['desc'][:110]}")
    print(len(fotos), "fotos")


def apunta(area, ficha):
    d = REF / area
    d.mkdir(parents=True, exist_ok=True)
    ind = d / "indice.json"
    with Fila("indice_" + area, 0):
        l = json.loads(ind.read_text(encoding="utf-8")) if ind.exists() else []
        l = [x for x in l if x["fichero"] != ficha["fichero"]] + [ficha]
        ind.write_text(json.dumps(l, ensure_ascii=False, indent=1), encoding="utf-8")


def nombre(t):
    b, e = os.path.splitext(re.sub(r"[^A-Za-z0-9._-]+", "_", t))
    return b[:80] + (e if e.lower() in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff") else ".jpg")


def main():
    orden, resto = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith("--")]
    tope = int(opcion("max", 60))
    if orden == "buscar":
        pinta(commons({"generator": "search", "gsrsearch": " ".join(resto), "gsrnamespace": 6, "gsrlimit": 50}, tope))
    elif orden == "categoria":
        cats, vistas, todas = [resto[0]], set(), {}
        while cats and len(todas) < tope:
            c = cats.pop(0)
            if c in vistas or len(vistas) > 12:
                continue
            vistas.add(c)
            for f in commons({"generator": "categorymembers", "gcmtitle": "Category:" + c, "gcmtype": "file", "gcmlimit": 50}, tope):
                todas[f["titulo"]] = f
            j = pide(API, "commons", params={"action": "query", "format": "json", "list": "categorymembers", "cmtitle": "Category:" + c, "cmtype": "subcat", "cmlimit": 50}).json()
            cats += [k["title"].split(":", 1)[1] for k in j.get("query", {}).get("categorymembers", [])]
        print("categorías miradas:", ", ".join(vistas), "| sin mirar:", ", ".join(cats[:20]) or "ninguna")
        pinta(list(todas.values()))
    elif orden == "bajar":
        area, ancho = resto[0], int(opcion("ancho", 2560))
        for t in resto[1:]:
            fs = commons({"titles": t}, 1, ancho)
            if not fs or not fs[0]["mini"]:
                print("no existe:", t)
                continue
            f = fs[0]
            if not LIBRES.search(f["licencia"] or ""):
                print("licencia no libre, no se baja:", t, f["licencia"])
                continue
            n = nombre(t.split(":", 1)[-1])
            (REF / area).mkdir(parents=True, exist_ok=True)
            (REF / area / n).write_bytes(pide(f["mini"], "commons").content)
            apunta(area, {"fichero": n, **{k: f[k] for k in ("titulo", "fecha", "autor", "licencia", "pagina", "desc")}})
            print("bajada", REF / area / n, f["fecha"], f["licencia"])
    elif orden == "loc":
        j = pide("https://www.loc.gov/photos/", "loc", 3, params={"q": " ".join(resto), "fo": "json", "c": min(tope, 100)}).json()
        for r in j.get("results", []):
            img = r.get("image_url") or []
            print(" | ".join([str(r.get("title"))[:110], str(r.get("date")), str(r.get("id")), (img[-1].split("#")[0] if img else "sin imagen"),
                              str((r.get("item") or {}).get("call_number"))[:60]]))
        print(len(j.get("results", [])), "de", (j.get("pagination") or {}).get("of"))
    elif orden == "bajar-url":
        area, url = resto[0], resto[1]
        n = nombre(opcion("titulo", url.split("/")[-1]) + os.path.splitext(url.split("?")[0])[1])
        (REF / area).mkdir(parents=True, exist_ok=True)
        (REF / area / n).write_bytes(pide(url, re.sub(r"\W", "", url.split("/")[2]), 1.5).content)
        apunta(area, {"fichero": n, "titulo": opcion("titulo", ""), "fecha": opcion("fecha", ""), "autor": opcion("autor", ""), "licencia": opcion("licencia", ""),
                      "pagina": opcion("pagina", url), "desc": ""})
        print("bajada", REF / area / n)
    elif orden == "calle":
        la, lo, r = float(resto[0]), float(resto[1]), int(resto[2]) if len(resto) > 2 else 40
        j = pide("https://api.kartaview.org/2.0/photo/", "karta", params={"lat": la, "lng": lo, "radius": r, "itemsPerPage": tope, "page": 1}).json()
        for p in (j.get("result") or {}).get("data") or []:
            print(p.get("id"), p.get("shotDate"), p.get("lat"), p.get("lng"), "rumbo", p.get("heading"), p.get("width"), "x", p.get("height"), p.get("fileurlProc") or p.get("fileurl") or p.get("imageProcUrl"))
        print((j.get("status") or {}).get("apiMessage"), len((j.get("result") or {}).get("data") or []))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
