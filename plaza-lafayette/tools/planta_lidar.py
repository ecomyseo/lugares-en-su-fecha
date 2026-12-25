"""Vistas en planta de la nube LiDAR: brillo del suelo (sendas, arena, césped) y lo que hay a la altura
de una persona (troncos, farolas, estatuas).

Uso: python -I planta_lidar.py <carpeta_descargas> <plaza.json> <salida_dir>
Imágenes de 0,2 m por píxel, x de -80 a 80, y de -80 a 80, norte arriba.
"""
import json
import sys

import laspy
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

origen, plaza, salida = sys.argv[1:4]
D = json.load(open(plaza, encoding="utf-8"))
ox, oy, _ = D["origen_utm"]
MEDIO, PASO = 80.0, 0.2
N = int(2 * MEDIO / PASO)

las = laspy.read(f"{origen}/lidar2021.laz")
x, y, z = np.asarray(las.x) - ox, np.asarray(las.y) - oy, np.asarray(las.z)
cl, inten = np.asarray(las.classification), np.asarray(las.intensity).astype(float)
m = (np.abs(x) < MEDIO) & (np.abs(y) < MEDIO) & ~np.isin(cl, (7, 18))
x, y, z, cl, inten = x[m], y[m], z[m], cl[m], inten[m]
ix = np.clip(((x + MEDIO) / PASO).astype(int), 0, N - 1)
iy = np.clip(((MEDIO - y) / PASO).astype(int), 0, N - 1)

g = cl == 2
suma, cuenta = np.zeros((N, N)), np.zeros((N, N))
np.add.at(suma, (iy[g], ix[g]), inten[g])
np.add.at(cuenta, (iy[g], ix[g]), 1)
# media ponderada por vecindad: cada punto del láser pinta su alrededor
brillo = ndimage.gaussian_filter(suma, 1.6) / np.maximum(ndimage.gaussian_filter(cuenta, 1.6), 1e-6)
lo, hi = np.percentile(brillo[ndimage.gaussian_filter(cuenta, 1.6) > 0.01], (2, 98))
suelo_img = np.clip((brillo - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)

alt = np.full((N, N), np.inf)
np.minimum.at(alt, (iy[g], ix[g]), z[g])
_, (fy, fx) = ndimage.distance_transform_edt(~np.isfinite(alt), return_indices=True)
h = z - ndimage.gaussian_filter(alt[fy, fx], 4)[iy, ix]
bajo = (~g) & (h > 0.5) & (h < 3.5)
conteo = np.zeros((N, N))
np.add.at(conteo, (iy[bajo], ix[bajo]), 1)
bajo_img = np.clip(255 - ndimage.gaussian_filter(conteo, 0.8) * 420, 0, 255).astype(np.uint8)


def marco(arr, nombre):
    im = Image.fromarray(arr).convert("RGB").resize((N * 2, N * 2), Image.NEAREST)
    d = ImageDraw.Draw(im)
    pix = lambda px, py: ((px + MEDIO) / PASO * 2, (MEDIO - py) / PASO * 2)
    d.line([pix(*p) for p in D["parque"] + D["parque"][:1]], fill=(0, 200, 0), width=1)
    for v in range(-60, 61, 20):
        d.text(pix(v - 2, -76), str(v), fill=(255, 0, 0))
        d.text(pix(-78, v + 1), str(v), fill=(255, 0, 0))
    im.save(f"{salida}/{nombre}.png")


marco(suelo_img, "planta_suelo")
marco(bajo_img, "planta_bajo")
np.savez_compressed(f"{salida}/planta.npz", brillo=brillo, cuenta=cuenta, bajo=conteo)
print("puntos de suelo", int(g.sum()), "| a altura de persona", int(bajo.sum()),
      "| por m² de suelo", round(float(g.sum() / (2 * MEDIO) ** 2), 1))
