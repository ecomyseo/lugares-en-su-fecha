"""Saca de las fotos libres la textura plana de cada fachada (homografía de cuatro esquinas).

Uso: python -I rectificar.py <fachadas.json> <carpeta_originales> <carpeta_tex> [--bajar] [nombres]
--bajar: descarga antes los originales (Wikimedia Commons) de las fotos que use fachadas.json.
fachadas.json: {"fotos": {id: {...credito}}, "texturas": {nombre: {"foto": id, "cuad": [TL,TR,BR,BL], "tam": [w,h]}}}
Las coordenadas de "cuad" van sobre la foto reducida a 1920 px de ancho.
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AGENTE = {"User-Agent": "plaza-model/1.0"}


def pedir(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=90) as r:
        return r.read()


def bajar(conf, destino):
    creditos = Path(__file__).resolve().parent.parent / "referencia" / "commons" / "creditos.json"
    por_id = {f["fichero"][:-4]: f for f in json.loads(creditos.read_text(encoding="utf-8"))}
    faltan = {i for i in conf["fotos"] if not (destino / f"{i}.jpg").exists()}
    if not faltan:
        return
    titulos = {"File:" + por_id[i]["titulo"]: i for i in faltan}
    q = {"action": "query", "titles": "|".join(titulos), "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 3840, "format": "json"}
    r = json.loads(pedir("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)))
    for v in r["query"]["pages"].values():
        i = titulos[v["title"]]
        info = v["imageinfo"][0]
        (destino / f"{i}.jpg").write_bytes(pedir(info.get("thumburl") or info["url"]))
        print("bajada", i)


def homografia(destino_px, origen_px):
    """H tal que origen = H(destino)."""
    a, b = [], []
    for (x, y), (u, v) in zip(destino_px, origen_px):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b += [u, v]
    return np.linalg.solve(np.array(a, float), np.array(b, float))


def main():
    conf = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    originales, tex = Path(sys.argv[2]), Path(sys.argv[3])
    originales.mkdir(parents=True, exist_ok=True)
    if "--bajar" in sys.argv:
        bajar(conf, originales)
    solo = [a for a in sys.argv[4:] if a != "--bajar"]
    Image.MAX_IMAGE_PIXELS = 80_000_000
    abiertas = {}
    for nombre, t in conf["texturas"].items():
        if solo and nombre not in solo:
            continue
        if t["foto"] not in abiertas:
            abiertas[t["foto"]] = Image.open(originales / f"{t['foto']}.jpg").convert("RGB")
        im = abiertas[t["foto"]]
        k = im.width / 1920
        w, h = t["tam"]
        h_px = homografia([(0, 0), (w, 0), (w, h), (0, h)], [(u * k, v * k) for u, v in t["cuad"]])
        sale = im.transform((w, h), Image.Transform.PERSPECTIVE, tuple(h_px), Image.Resampling.BICUBIC)
        if "espejo" in t:      # fachada simétrica: la mitad limpia sustituye a la tapada por un árbol
            c = int(round(t["espejo"] * w))
            px = np.asarray(sale).copy()
            cols = np.clip(2 * c - np.arange(c, w), 0, w - 1)
            px[:, c:] = px[:, cols]
            sale = Image.fromarray(px)
        for u0, u1, v0, v1, du in t.get("parches", []):     # tapa farolas y carteles con el vano de al lado
            caja = (round(u0 * w), round(v0 * h), round(u1 * w), round(v1 * h))
            sale.paste(sale.crop((caja[0] + round(du * w), caja[1], caja[2] + round(du * w), caja[3])), caja[:2])
        for u0, u1, v0, v1, eje in t.get("reflejos", []):  # copia especular respecto al eje (portada simétrica)
            caja = (round(u0 * w), round(v0 * h), round(u1 * w), round(v1 * h))
            c = round(eje * w)
            sale.paste(sale.crop((2 * c - caja[2], caja[1], 2 * c - caja[0], caja[3])).transpose(Image.Transpose.FLIP_LEFT_RIGHT), caja[:2])
        for u0, u1, v0, v1 in t.get("puertas", []):       # hueco oscuro con arco de medio punto
            d = ImageDraw.Draw(sale)
            x0, x1, y0, y1 = u0 * w, u1 * w, v0 * h, v1 * h
            d.pieslice((x0, y0, x1, y0 + (x1 - x0)), 180, 360, fill=(22, 22, 24))
            d.rectangle((x0, y0 + (x1 - x0) / 2, x1, y1), fill=(22, 22, 24))
            for k in range(1, 7):
                d.line((x0 + k * (x1 - x0) / 7, y0 + 4, x0 + k * (x1 - x0) / 7, y1), fill=(62, 62, 66), width=2)
        if "mosaico" in t:    # fachada larga y repetitiva: se compone con sus tramos limpios
            trozos = []
            for u0, u1, giro in t["mosaico"]:
                c = sale.crop((round(u0 * w), 0, round(u1 * w), h))
                trozos.append(c.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if giro else c)
            tira = Image.new("RGB", (sum(c.width for c in trozos), h))
            x = 0
            for c in trozos:
                tira.paste(c, (x, 0))
                x += c.width
            sale = tira.resize((w, h), Image.Resampling.BICUBIC)
        sale.save(tex / f"{nombre}.png")
        print(nombre, sale.size)


main()
