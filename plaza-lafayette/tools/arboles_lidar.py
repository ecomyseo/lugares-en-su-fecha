"""Separa la nube LiDAR árbol por árbol: la forma real de cada copa.

Uso: python -I arboles_lidar.py <carpeta_descargas> <plaza.json> <salida.json>
"""
import json
import math
import os
import sys

import laspy
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

origen, plaza, salida = sys.argv[1:4]
D = json.load(open(plaza, encoding="utf-8"))
ox, oy, _ = D["origen_utm"]
MEDIO, CELDA, VOXEL = D["medio"], 0.5, 0.55

las = laspy.read(f"{origen}/lidar2021.laz")
x, y, z = np.asarray(las.x) - ox, np.asarray(las.y) - oy, np.asarray(las.z)
cl = np.asarray(las.classification)
m = (np.abs(x) < MEDIO) & (np.abs(y) < MEDIO) & ~np.isin(cl, (7, 18))
x, y, z, cl = x[m], y[m], z[m], cl[m]

n = int(2 * MEDIO / CELDA)
ix = np.clip(((x + MEDIO) / CELDA).astype(int), 0, n - 1)
iy = np.clip(((y + MEDIO) / CELDA).astype(int), 0, n - 1)
suelo = np.full((n, n), np.inf)
np.minimum.at(suelo, (iy[cl == 2], ix[cl == 2]), z[cl == 2])
_, (fy, fx) = ndimage.distance_transform_edt(~np.isfinite(suelo), return_indices=True)
alto = z - ndimage.gaussian_filter(suelo[fy, fx], 3)[iy, ix]

edificios = Image.new("L", (n, n), 0)
dib = ImageDraw.Draw(edificios)
for e in D["edificios"]:
    dib.polygon([((px + MEDIO) / CELDA, (py + MEDIO) / CELDA) for px, py in e["puntos"]], fill=1)
edificios = ndimage.binary_dilation(np.asarray(edificios).astype(bool), iterations=2)

arboles = D["arboles"]
# los árboles calcados en fotos sustituyen al que el láser tenga en ese sitio (posición y grosor son los de la foto)
calcos = []
ruta_calcos = os.path.join(os.path.dirname(salida), "calcos3d.json")
if os.path.exists(ruta_calcos):
    calcos = json.load(open(ruta_calcos, encoding="utf-8"))
    TALLA = {"platano": (26, 8.0), "roble": (21, 7.5), "roble_copa": (18, 5.5), "magnolia": (13, 5.0)}
    # una foto también prueba dónde NO hay árbol: delante de la cámara y cerca solo quedan los calcados
    cam = json.load(open(os.path.join(os.path.dirname(salida), "camaras_fotos.json"), encoding="utf-8"))

    capturas = json.load(open(os.path.join(os.path.dirname(salida), "..", "referencia", "camaras.json"), encoding="utf-8"))

    def a_la_vista(x_, y_):
        for c in list(cam.values()) + [capturas["hebert"]]:
            vx, vy = x_ - c["pos"][0], y_ - c["pos"][1]
            rumbo = math.radians(c["rumbo"])
            delante = vx * math.cos(rumbo) + vy * math.sin(rumbo)
            if math.hypot(vx, vy) < 5 or (0 < delante < 24 and abs(vx * math.sin(rumbo) - vy * math.cos(rumbo)) < delante * 0.62):
                return True
        return False

    def doblado(x_, y_):
        """Mismo sitio en la foto y parecida distancia que un árbol calcado: es ese árbol."""
        for c in calcos:
            k = cam.get(c["foto"])
            if not k:
                continue
            rumbo = math.radians(k["rumbo"])
            f = k["tam"][0] / 2 / math.tan(math.radians(k["campo"]) / 2)
            vistas = []
            for px, py in ((x_, y_), c["base"]):
                vx, vy = px - k["pos"][0], py - k["pos"][1]
                delante = vx * math.cos(rumbo) + vy * math.sin(rumbo)
                vistas.append((f * (vx * math.sin(rumbo) - vy * math.cos(rumbo)) / max(delante, 1), delante))
            (u1, d1), (u2, d2) = vistas
            if 0 < d1 and d2 < 40 and abs(u1 - u2) < 90 and abs(d1 - d2) < 9:
                return True
        return False

    antes = len(arboles)
    arboles = [a for a in arboles if all(math.dist((a["x"], a["y"]), c["base"]) > 6.0 for c in calcos)
               and not a_la_vista(a["x"], a["y"]) and not doblado(a["x"], a["y"])]
    print("árboles del escaneo quitados por las fotos:", antes - len(arboles))
    arboles += [{"x": c["base"][0], "y": c["base"][1], "alto": TALLA[c["especie"]][0], "radio": TALLA[c["especie"]][1],
                 "calco": c} for c in calcos]
centros = np.array([(a["x"], a["y"]) for a in arboles])
radios = np.array([max(a["radio"], 2.0) for a in arboles])
v = (cl == 1) & (alto > 1.0) & (alto < 30) & ~edificios[iy, ix]
P = np.column_stack((x[v], y[v], alto[v]))
# cada punto va al árbol más cercano en proporción a su tamaño
dist, idx = cKDTree(centros).query(P[:, :2], k=min(6, len(arboles)))
rel = dist / radios[idx]
mejor = rel.argmin(axis=1)
dueno = idx[np.arange(len(P)), mejor]
dentro = rel[np.arange(len(P)), mejor] < 1.45

res = []
for k, a in enumerate(arboles):
    q = P[dentro & (dueno == k)]
    q = q[q[:, 2] <= a["alto"] + 1.5]
    base = np.array((a["x"], a["y"]))
    # tronco: si el láser llegó abajo, el grumo más denso entre 1 y 2,8 m
    bajo = q[(q[:, 2] < 2.8) & (np.hypot(*(q[:, :2] - base).T) < radios[k] * 0.8)]
    tronco_medido = "calco" in a
    if len(bajo) >= 8 and "calco" not in a:
        rej = np.floor(bajo[:, :2] / 0.8).astype(int)
        celdas, cuenta = np.unique(rej, axis=0, return_counts=True)
        if cuenta.max() >= 6:
            base = bajo[(rej == celdas[cuenta.argmax()]).all(axis=1), :2].mean(axis=0)
            tronco_medido = True
    hoja = q[q[:, 2] > max(2.2, a["alto"] * 0.2)]
    if len(hoja) < 25:
        res.append({"base": base.round(2).tolist(), "puntos": [], "alto": a["alto"], "radio": a["radio"],
                    "tronco": tronco_medido, "calco": a.get("calco")})
        continue
    celdas, inv = np.unique(np.floor(hoja / VOXEL).astype(int), axis=0, return_inverse=True)
    suma = np.zeros((len(celdas), 3))
    np.add.at(suma, inv.ravel(), hoja)
    medios = suma / np.bincount(inv.ravel())[:, None]
    medios[:, :2] -= base
    res.append({"base": base.round(2).tolist(), "puntos": medios.round(2).tolist(), "alto": a["alto"],
                "radio": a["radio"], "tronco": tronco_medido, "calco": a.get("calco")})

json.dump(res, open(salida, "w", encoding="utf-8"))
cuantos = [len(r["puntos"]) for r in res]
print(f"ARBOLES {len(res)} | puntos por copa: mín {min(cuantos)} mediana {int(np.median(cuantos))} máx {max(cuantos)} "
      f"| total {sum(cuantos)} | sin puntos {sum(c == 0 for c in cuantos)} | tronco medido {sum(r['tronco'] for r in res)}")
