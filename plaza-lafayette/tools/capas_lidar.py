"""Capas en planta sacadas de la nube LiDAR, todas alineadas, para colocar cada cosa con medida.

Uso: python -I capas_lidar.py <carpeta_descargas_lidar> <plaza.json> <salida_dir_imagenes>
Guarda en la carpeta de descargas `nube.npz` (puntos con su altura sobre el suelo) y `capas.npz` (rejillas de 0,2 m,
x e y de -MEDIO a MEDIO, fila 0 = norte), y deja imágenes de control en la carpeta de salida.
"""
import json
import sys

import laspy
import numpy as np
from PIL import Image
from scipy import ndimage

origen, plaza, salida = sys.argv[1:4]
D = json.load(open(plaza, encoding="utf-8"))
ox, oy, _ = D["origen_utm"]
MEDIO, PASO = 140.0, 0.2
N = int(round(2 * MEDIO / PASO))

las = laspy.read(f"{origen}/lidar2021.laz")
x, y, z = np.asarray(las.x) - ox, np.asarray(las.y) - oy, np.asarray(las.z)
cl = np.asarray(las.classification)
m = (np.abs(x) < MEDIO) & (np.abs(y) < MEDIO) & ~np.isin(cl, (7, 18))
x, y, z, cl = x[m], y[m], z[m], cl[m]
inten = np.asarray(las.intensity)[m].astype(np.float32)
rn = np.asarray(las.return_number)[m].astype(np.uint8)
nr = np.asarray(las.number_of_returns)[m].astype(np.uint8)
ang = np.asarray(las.scan_angle)[m].astype(np.float32) if hasattr(las, "scan_angle") else np.zeros(len(x), np.float32)
ix = np.clip(((x + MEDIO) / PASO).astype(int), 0, N - 1)
iy = np.clip(((MEDIO - y) / PASO).astype(int), 0, N - 1)
g = cl == 2

# suelo: cota mínima por celda, rellenando huecos con la más cercana
cota = np.full((N, N), np.inf)
np.minimum.at(cota, (iy[g], ix[g]), z[g])
hueco = ~np.isfinite(cota)
_, (fy, fx) = ndimage.distance_transform_edt(hueco, return_indices=True)
cota = cota[fy, fx]
liso = ndimage.gaussian_filter(cota, 6)          # 1,2 m: quita bordillos y ruido para medir alturas
h = (z - liso[iy, ix]).astype(np.float32)

suma, cuenta = np.zeros((N, N)), np.zeros((N, N))
np.add.at(suma, (iy[g], ix[g]), inten[g])
np.add.at(cuenta, (iy[g], ix[g]), 1)
brillo = ndimage.gaussian_filter(suma, 1.2) / np.maximum(ndimage.gaussian_filter(cuenta, 1.2), 1e-6)
visto = ndimage.gaussian_filter(cuenta, 1.2)


def conteo(mask):
    c = np.zeros((N, N), np.float32)
    np.add.at(c, (iy[mask], ix[mask]), 1)
    return c


ng = ~g
ras = conteo(ng & (h > 0.12) & (h < 0.45))        # bordes, bordillos altos, raíces
bajo = conteo(ng & (h >= 0.25) & (h < 1.1))       # setos, parterres, bancos
tronco = conteo(ng & (h >= 1.1) & (h < 2.6))      # troncos, postes, personas, coches altos
medio = conteo(ng & (h >= 2.6) & (h < 6.0))       # postes y ramas bajas
chm = np.zeros((N, N), np.float32)
np.maximum.at(chm, (iy[ng], ix[ng]), h[ng])
multi = conteo(ng & (nr > 1))
todos = conteo(ng)

np.savez_compressed(f"{origen}/nube.npz", x=x.astype(np.float32), y=y.astype(np.float32), z=z.astype(np.float32), h=h,
                    cl=cl.astype(np.uint8), inten=inten, rn=rn, nr=nr, ang=ang)
np.savez_compressed(f"{origen}/capas.npz", medio=MEDIO, paso=PASO, cota=cota.astype(np.float32), liso=liso.astype(np.float32),
                    brillo=brillo.astype(np.float32), visto=visto.astype(np.float32), ras=ras, bajo=bajo, tronco=tronco,
                    media=medio, chm=chm, multi=multi, todos=todos)


def imagen(a, nombre, lo=None, hi=None, mitad=75.0):
    k0, k1 = int((MEDIO - mitad) / PASO), int((MEDIO + mitad) / PASO)
    rec = a[k0:k1, k0:k1]
    lo = np.percentile(rec, 2) if lo is None else lo
    hi = np.percentile(rec, 98) if hi is None else hi
    im = Image.fromarray(np.clip((rec - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8))
    im.resize((1500, 1500), Image.BILINEAR).save(f"{salida}/{nombre}.png")


imagen(brillo, "capa_brillo")
imagen(ndimage.gaussian_filter(bajo, 0.7), "capa_bajo", 0, 3)
imagen(ndimage.gaussian_filter(tronco, 0.7), "capa_tronco", 0, 2)
imagen(ndimage.gaussian_filter(ras, 0.7), "capa_ras", 0, 3)
imagen(cota - ndimage.gaussian_filter(cota, 25), "capa_relieve", -0.25, 0.6)
imagen(chm, "capa_chm", 0, 30)
print(f"puntos {len(x)} | suelo {int(g.sum())} | por m2 {len(x) / (2 * MEDIO) ** 2:.1f} | entre 0,25 y 1,1 m {int(bajo.sum())} "
      f"| entre 1,1 y 2,6 m {int(tronco.sum())} | ángulos de barrido {float(ang.min()):.0f}..{float(ang.max()):.0f}")
