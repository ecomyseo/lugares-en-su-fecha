"""python inventario.py : detecta las copas en la ortofoto de 1996 (verano) -> _trabajo/copas.json.

Rejilla de 0,5 m girada con la cuadrícula. Copa = verde oscuro o con grano (el césped es claro y liso). Cada copa es un
máximo de luz (la cima al sol); su ancho, del área de copa que le toca. Conífera = sigue verde en la foto de 2001 (marzo).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo
import suelo

AQUI = Path(__file__).parent
P = 0.5
A0, A1, B0, B1 = -1100.0, 1100.0, -500.0, 500.0
a = A1 - (np.arange(int((A1 - A0) / P)) + .5) * P
b = B0 + (np.arange(int((B1 - B0) / P)) + .5) * P
x = (a[:, None] * suelo.U[0] + b[None] * suelo.W[0]).astype(np.float64)
y = (a[:, None] * suelo.U[1] + b[None] * suelo.W[1]).astype(np.float64)


def muestrear(nombre):
    f = geo.Foto(nombre)
    px, py = f.pixel(x.ravel(), y.ravel())
    px, py = px.reshape(x.shape).astype(np.float32), py.reshape(x.shape).astype(np.float32)
    x0, y0 = max(0, int(px.min()) - 2), max(0, int(py.min()) - 2)
    im = np.asarray(f.im.crop((x0, y0, int(px.max()) + 3, int(py.max()) + 3)).convert("RGB"))
    return cv2.remap(im, px - x0, py - y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)


v = muestrear("foto1996")
r, g, az = v[..., 0], v[..., 1], v[..., 2]
lum = v @ np.array((.3, .59, .11), np.float32)
media = cv2.blur(lum, (7, 7))
grano = np.sqrt(np.maximum(cv2.blur(lum * lum, (7, 7)) - media * media, 0))
verde = (g > r * 1.04) & (g > az * .86)
copa = verde & ((media < 92) | ((grano > 15) & (media < 125)))
copa |= (lum < 48) & (ndimage.binary_dilation(verde & (lum < 110), iterations=3))        # huecos de sombra dentro de la arboleda
copa = cv2.morphologyEx(copa.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
copa = cv2.morphologyEx(copa, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))).astype(bool)
suelo_t = suelo.tipo(x.ravel(), y.ravel()).reshape(x.shape)
copa &= ~((suelo_t == suelo.AGUA) & (ndimage.distance_transform_edt(suelo_t == suelo.AGUA) > 14))
Image_ = __import__("PIL.Image", fromlist=["Image"])
Image_.fromarray((copa * 255).astype(np.uint8)).resize((copa.shape[1] // 2, copa.shape[0] // 2)).save(AQUI / "_trabajo/copas.png")

suave = ndimage.gaussian_filter(lum, 3.2)
dist = ndimage.distance_transform_edt(copa)
nota = suave + 2.0 * np.minimum(dist, 8)
picos = (nota == ndimage.maximum_filter(nota, footprint=cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))) & copa & (dist >= 2)
ii, jj = np.nonzero(picos)
orden = np.argsort(-nota[ii, jj])
tomados = []
ocupado = np.zeros(copa.shape, bool)
for k in orden:
    i, j = ii[k], jj[k]
    if ocupado[i, j]:
        continue
    tomados.append((i, j))
    cv2.circle(tocar := ocupado.view(np.uint8), (int(j), int(i)), 13, 1, -1)
# huecos grandes de arboleda sin máximo propio
resto = copa & ~ocupado
for i in range(7, copa.shape[0], 15):
    for j in range(7 + (i // 15 % 2) * 7, copa.shape[1], 15):
        if resto[i, j] and not ocupado[i, j] and dist[i, j] >= 4:
            tomados.append((i, j))
            cv2.circle(ocupado.view(np.uint8), (int(j), int(i)), 13, 1, -1)
t = np.array(tomados, float)
arbol = cKDTree(t)
ci, cj = np.nonzero(copa)
d, k = arbol.query(np.column_stack([ci, cj]), distance_upper_bound=28)
area = np.bincount(k[np.isfinite(d)], minlength=len(t)) * P * P
radio = np.clip(np.sqrt(area / np.pi) * 1.12, 1.8, 11.0)

v2 = muestrear("foto2001")
siempre = (v2[..., 1] > v2[..., 0] * 1.015) & (v2[..., 1] > v2[..., 2] * .97) & (v2 @ np.array((.3, .59, .11), np.float32) < 105)
frac = cv2.blur(siempre.astype(np.float32), (9, 9))
salida = []
for n, (i, j) in enumerate(t.astype(int)):
    salida.append([round(float(x[i, j]), 2), round(float(y[i, j]), 2), round(float(radio[n]), 2), int(frac[i, j] > .45 and area[n] > 6)])
(AQUI / "_trabajo/copas.json").write_text(json.dumps(salida))
print("copas", len(salida), "coniferas", sum(s[3] for s in salida), "area de copa ha", round(float(copa.sum()) * P * P / 1e4, 1),
      "radio medio", round(float(radio.mean()), 2))
