"""Datos que Blender no puede sacar solo (usa el Python del sistema): color de cada tejado en la foto de 1996
y huellas del hospital de veteranos y de Poly Prep (catastro de hoy, solo lo anterior a 1981).

    python blender/edificios_prep.py   -> salida/edificios/_trabajo/previo.json
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Ruta

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import geo  # noqa: E402

RAIZ = geo.RAIZ
lista = json.loads((RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8"))
lista = lista if isinstance(lista, list) else lista["edificios"]
foto = geo.Foto("foto1996")
img = np.asarray(foto.im.convert("RGB"))


def tejado(puntos):
    p = np.asarray(puntos)
    c = p.mean(0)
    q = c + (p - c) * 0.9
    xs = np.arange(q[:, 0].min(), q[:, 0].max(), 0.6)
    ys = np.arange(q[:, 1].min(), q[:, 1].max(), 0.6)
    g = np.array([(x, y) for x in xs for y in ys]) if len(xs) and len(ys) else c[None]
    g = g[Ruta(q).contains_points(g)] if len(g) > 1 else g
    if not len(g):
        g = c[None]
    px, py = foto.pixel(g[:, 0], g[:, 1])
    px = np.clip(np.asarray(px).astype(int), 0, img.shape[1] - 1)
    py = np.clip(np.asarray(py).astype(int), 0, img.shape[0] - 1)
    r, gg, b = np.median(img[py, px], axis=0)
    luz = (r + gg + b) / 3
    if r - gg > 28 and r - b > 35:
        cl = "rojo"
    elif gg >= r + 11 and luz > 75:
        cl = "verde"
    elif luz > 165:
        cl = "blanco"
    elif luz < 100:
        cl = "negro"
    else:
        cl = "gris"
    return cl, [int(r), int(gg), int(b)]


previo = {"tejado": {e["id"]: tejado(e["puntos"])[0] for e in lista}, "extra": []}
ids = 0
for pr, g in geo.capa("edificios"):
    anio = int(float(pr.get("construction_year") or 0))
    if anio > 1980 and len(g["coordinates"][0][0] if g["type"] == "MultiPolygon" else g["coordinates"][0]) < 60:
        continue
    for poli in geo.anillos(g):
        a = poli[0][:-1]
        c = a.mean(0)
        zona = None
        if 745 < c[0] < 1040 and -480 < c[1] < -270 and (np.abs(c).max() > 760):
            zona = "hospital_va"
        elif 620 < c[0] <= 862 and 80 < c[1] < 265 and len(a) >= 4:
            x, y = a[:, 0], a[:, 1]
            area = 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
            if area > 5000:
                zona = "poly_prep"
        if not zona:
            continue
        x, y = a[:, 0], a[:, 1]
        if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) < 0:
            a = a[::-1]
        alto = 12.0 if zona == "poly_prep" else float(pr.get("height_roof") or 30) * geo.PIE
        previo["extra"].append({"id": f"x{ids}", "zona": zona, "puntos": np.round(a, 2).tolist(), "alto": round(alto, 2), "anio": anio,
                                "tejado": tejado(a)[0]})
        ids += 1
destino = RAIZ / "salida/edificios/_trabajo"
destino.mkdir(parents=True, exist_ok=True)
(destino / "previo.json").write_text(json.dumps(previo))
import collections
print(collections.Counter(previo["tejado"].values()))
for e in previo["extra"]:
    print(e["id"], e["zona"], np.mean(e["puntos"], 0).astype(int), e["alto"], e["anio"], e["tejado"])
