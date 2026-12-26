"""python -X utf8 tools/arboles_1995b.py [lámina.png x0 x1 y0 y1] : censo de copas -> datos/arboles_1995.json (mismas columnas que antes)

El láser de 2001 es ralo: entre copa y copa deja píxeles de suelo, y buscando cimas solo en él faltaban la mitad de los árboles.
Aquí el láser dice dónde hay copa y qué altura tiene (tapando sus agujeros), y la ortofoto infrarroja del 23/01/1995 (1 m) dice cuántas
copas hay: cada copa es una mancha clara o roja rodeada de sombra. Sin copa en el láser o sin vegetación en la ortofoto, no hay árbol.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

R = Path(__file__).resolve().parents[1]
B = R / 'datos/base'
T = json.loads((B / 'transformaciones.json').read_text(encoding='utf-8'))['orto_1995']
Image.MAX_IMAGE_PIXELS = None
tif = lambda n: np.array(Image.open(B / n)).astype(np.float32)

z, s = tif('terreno.tif'), tif('superficie_2001.tif')
im = np.array(Image.open(B / 'orto_1995.png').convert('RGB')).astype(np.float32)
mal = ~np.isfinite(z) | (z < -50) | ~np.isfinite(s) | (s < -50)
h = np.where(mal, 0, s - z).clip(0, 45)
ir, ro = im[..., 0], im[..., 1]
ndvi = nd.gaussian_filter((ir - ro) / (ir + ro + 1), 1.0)
luz = im.mean(-1)
rug = np.sqrt(np.maximum(nd.uniform_filter(luz ** 2, 7) - nd.uniform_filter(luz, 7) ** 2, 0))

# copa del láser: densidad de rebotes altos en 5 x 5 m, y altura = percentil alto de esos rebotes
alto_ = h > 3
dens = nd.uniform_filter(alto_.astype(np.float32), 5)
copa = (dens > .2) & (nd.grey_closing(h, size=5) > 3)
copa = nd.binary_opening(copa, iterations=1)
hm = nd.maximum_filter(nd.median_filter(np.where(alto_, h, 0), 3) * .5 + np.where(alto_, h, 0) * .5, 5)
# una cubierta plana no es copa: rebotes densos y lisos
solo = np.where(alto_, h, np.nan)
liso = nd.uniform_filter(((nd.generic_gradient_magnitude(nd.gaussian_filter(h, .7), nd.sobel) < 1.5) & alto_).astype(np.float32), 7) > .6
copa &= ~liso
claro = (luz > 118) & (rug < 14) & (ndvi < .02)                       # pavimento, cubiertas y césped liso
copa &= ~nd.binary_opening(claro, iterations=2)
# bosque que el láser ya no vio (talado entre 1995 y 2001, sobre todo en las obras del lago): en la ortofoto, copas y sombra mezcladas
sombra = nd.uniform_filter((luz < 66).astype(np.float32), 13)
aspero = nd.uniform_filter((rug > 11).astype(np.float32), 13)
agua = nd.binary_dilation(nd.binary_opening((ndvi < -.22) & (rug < 9), iterations=3), iterations=4)
bosque = nd.binary_opening((sombra > .2) & (sombra < .85) & (aspero > .75) & (nd.gaussian_filter(luz, 5) < 100), iterations=4) & ~agua & ~nd.binary_opening(claro, iterations=2)
solo_foto = bosque & ~copa
copa |= bosque
hv = nd.gaussian_filter(np.where(alto_, h, 0), 14) / np.maximum(nd.gaussian_filter(alto_.astype(np.float32), 14), .02)

# manchas de copa en la ortofoto: respuesta de Laplaciano en dos tamaños sobre infrarrojo + rojo, normalizada por el contraste local
senal = ir * .7 + luz * .3
senal = (senal - nd.gaussian_filter(senal, 9)) / (np.sqrt(nd.gaussian_filter((senal - nd.gaussian_filter(senal, 9)) ** 2, 9)) + 4)
cand = []
for sg in (1.5, 2.2, 3.1):
    q = -nd.gaussian_laplace(senal, sg) * sg * sg
    cima = (nd.maximum_filter(q, footprint=cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) == q) & (q > .28) & copa
    f, c = np.nonzero(cima)
    cand += [(float(q[i, j]), i, j, sg * 1.5) for i, j in zip(f, c)]
# cimas del láser: el árbol que en la ortofoto queda en la sombra de otro
g = nd.gaussian_filter(nd.grey_closing(h, size=5), 1.3)
cima = (nd.maximum_filter(g, 9) == g) & copa & (g > 4)
f, c = np.nonzero(cima)
cand += [(.45, i, j, 3.4) for i, j in zip(f, c)]
cand.sort(reverse=True)

# de más a menos clara, sin que dos copas se pisen más de lo que se pisan en un bosque cerrado
puestos, malla = [], {}
for q, i, j, r in cand:
    k = (int(i) // 8, int(j) // 8)
    cerca = (p for a in (-1, 0, 1) for b in (-1, 0, 1) for p in malla.get((k[0] + a, k[1] + b), ()))
    if any((p[0] - i) ** 2 + (p[1] - j) ** 2 < (.78 * (p[2] + r)) ** 2 * .72 for p in cerca):
        continue
    malla.setdefault(k, []).append((i, j, r))
    puestos.append((i, j, r))
P = np.array(puestos)
# radio: lo que tarda en salirse de la copa o en encontrarse con las vecinas
fuera = nd.distance_transform_edt(copa)
d, _ = cKDTree(P[:, :2]).query(P[:, :2], k=5)
vecino = d[:, 1:4].mean(1) * .56
out = []
for (i, j, r), v in zip(P, vecino):
    i, j = int(i), int(j)
    if i < 8 or j < 8 or i >= h.shape[0] - 8 or j >= h.shape[1] - 8:
        continue
    al = float(hm[i, j])
    if al < 3 and solo_foto[i, j]:                                       # sin láser: la altura media del arbolado de alrededor
        al = float(np.clip(hv[i, j], 6, 20))
    if al < 3:
        continue
    k = 3
    q = np.s_[i - k:i + k + 1, j - k:j + k + 1]
    n, l, ru = float(ndvi[q].mean()), float(luz[q].mean()), float(rug[q].mean())
    if not (l < 118 and (ru > 7 or n > .1 or l < 62)) or n < -.12 and l > 95:
        continue
    ra = float(np.clip(min(max(v, r), max(r, fuera[i, j] + 1.0), al * .62), 1.4, 9.5))
    out.append([round(T['x0'] + j + .5, 1), round(T['y1'] - i - .5, 1), round(al, 1), round(ra, 1), round(n, 2), round(l)])
a = np.array(out)
print('árboles', len(a), 'alto medio %.1f' % a[:, 2].mean(), 'radio medio %.1f' % a[:, 3].mean(), '| copa del láser %.1f ha, discos %.1f ha' % (copa.sum() / 1e4, (np.pi * a[:, 3] ** 2).sum() / 1e4))
if len(sys.argv) > 1:
    sys.path.insert(0, str(R / 'tools'))
    from lamina import base
    x0, x1, y0, y1 = map(float, sys.argv[2:6])
    e = 6
    v = cv2.convertScaleAbs(base(x0, x1, y0, y1, e), alpha=1.5)
    w = v.copy()
    for q in out:
        if x0 < q[0] < x1 and y0 < q[1] < y1:
            cv2.circle(w, (int((q[0] - x0) * e), int((y1 - q[1]) * e)), int(q[3] * e), (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(sys.argv[1], np.hstack([w, v]))
if '--guardar' in sys.argv or len(sys.argv) == 1:
    (R / 'datos/arboles_1995.json').write_text(json.dumps({'columnas': ['x', 'y', 'alto', 'radio_copa', 'ndvi_enero', 'luz'], 'fuente': 'ortofoto TOP 23/01/1995 (copas) y láser HCFCD 2001 (altura)', 'arboles': out},
                                                          separators=(',', ':')), encoding='utf-8')
