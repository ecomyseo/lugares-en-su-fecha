"""Mide el desfase de la ortofoto y del borde oficial de calzada respecto a la nube LiDAR (que es la referencia).

Uso: python -I calibrar_capas.py <capas.npz> <carpeta_ciudad> <naip.tif>
Imprime (dx, dy) en metros que hay que sumar a cada capa para que caiga sobre el LiDAR.
"""
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
capas, ciudad, tif = sys.argv[1:4]
Z = np.load(capas)
MEDIO, PASO = float(Z["medio"]), float(Z["paso"])
N = Z["cota"].shape[0]

# ---- calzada oficial contra el escalón del bordillo en la cota del suelo
cal = cv2.imread(f"{ciudad}/calzada.png", cv2.IMREAD_UNCHANGED)
via = (cal[..., 3] > 128).astype(np.uint8)                       # 10 px/m, ±200 m
k0 = int((200 - MEDIO) * 10)
via = via[k0:k0 + int(2 * MEDIO * 10), k0:k0 + int(2 * MEDIO * 10)]
via = cv2.resize(via, (N, N), interpolation=cv2.INTER_AREA)      # a la rejilla de 0,2 m
fuera = cv2.distanceTransform(1 - via, cv2.DIST_L2, 5) * PASO
dentro = cv2.distanceTransform(via, cv2.DIST_L2, 5) * PASO
cota = Z["cota"]
visto = Z["visto"] > 0.02
rel = cota - ndimage.gaussian_filter(cota, 15)
banda_f = (fuera > 0.3) & (fuera < 1.3)
banda_d = (dentro > 0.3) & (dentro < 1.3)
mejor = None
for dy in np.arange(-3, 3.01, 0.2):
    for dx in np.arange(-3, 3.01, 0.2):
        sx, sy = int(round(dx / PASO)), int(round(-dy / PASO))
        f = np.roll(np.roll(banda_f, sy, 0), sx, 1) & visto
        d = np.roll(np.roll(banda_d, sy, 0), sx, 1) & visto
        salto = float(rel[f].mean() - rel[d].mean())
        if mejor is None or salto > mejor[0]:
            mejor = (salto, round(float(dx), 1), round(float(dy), 1))
f0, d0 = banda_f & visto, banda_d & visto
print(f"CALZADA: escalón sin mover {float(rel[f0].mean() - rel[d0].mean()):.3f} m | mejor {mejor[0]:.3f} m con (dx, dy) = {mejor[1:]}")

# ---- ortofoto contra el brillo del suelo (césped claro, sendas oscuras) en la zona abierta
orto = np.array(Image.open(tif)).astype(np.float32)
ppm = orto.shape[0] / 400.0
ndvi = (orto[..., 3] - orto[..., 0]) / np.maximum(orto[..., 3] + orto[..., 0], 1)
k0 = int((200 - MEDIO) * ppm)
lado = int(2 * MEDIO * ppm)
ndvi = cv2.resize(ndvi[k0:k0 + lado, k0:k0 + lado], (N, N), interpolation=cv2.INTER_AREA)
verde = cv2.resize(orto[k0:k0 + lado, k0:k0 + lado, 1], (N, N), interpolation=cv2.INTER_AREA)
b = Z["brillo"]
c0, c1 = int((MEDIO - 45) / PASO), int((MEDIO + 45) / PASO)
ventana = np.zeros((N, N), bool)
ventana[c0:c1, c0:c1] = True
abierto = ventana & (Z["chm"] < 1.0) & visto            # sin copa encima: lo que ve la ortofoto es el suelo
a = (b - b[abierto].mean()) / b[abierto].std()
mejor = None
for dy in np.arange(-5, 5.01, 0.2):
    for dx in np.arange(-5, 5.01, 0.2):
        sx, sy = int(round(dx / PASO)), int(round(-dy / PASO))
        o = np.roll(np.roll(ndvi, sy, 0), sx, 1)
        v = o[abierto]
        r = float(np.mean(a[abierto] * (v - v.mean()) / max(v.std(), 1e-6)))
        if mejor is None or r > mejor[0]:
            mejor = (r, round(float(dx), 1), round(float(dy), 1))
v = ndvi[abierto]
print(f"ORTOFOTO: correlación sin mover {float(np.mean(a[abierto] * (v - v.mean()) / v.std())):.3f} | mejor {mejor[0]:.3f} con (dx, dy) = {mejor[1:]}")
