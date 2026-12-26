"""Pasa las aéreas USGS publicadas por los City Archives de Nueva Orleans (mapa web de ArcGIS
0b5287836c6a403884ddb2dfbc8e0581) a metros locales: referencia/aerea_<año>.jpg, ±600 m a 0,5 m por píxel, norte arriba.

Uso: python -I aereas.py <carpeta con web.json y a<año>.jpg>
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).parent))
from geo import E0, N0

Image.MAX_IMAGE_PIXELS = None
origen = Path(sys.argv[1])
salida = Path(__file__).resolve().parents[1] / 'referencia'
MEDIO, PASO = 600.0, 0.5
# desfase (este, norte) en metros de cada imagen publicada, medido por correlación con las calles y huellas de OSM
AJUSTE = {'1978': (6.0, 70.0), '1972': (1.0, -10.0)}


def capas(c):
    for k in c:
        yield k
        yield from capas(k.get('layers', []))


n = int(2 * MEDIO / PASO)
x = -MEDIO + (np.arange(n) + .5) * PASO
y = MEDIO - (np.arange(n) + .5) * PASO
gx, gy = np.meshgrid(x, y)

for capa in capas(json.load(open(origen / 'web.json', encoding='utf-8'))['operationalLayers']):
    anio = capa.get('title', '')[:4]
    f = origen / f'a{anio}.jpg'
    if capa.get('layerType') != 'MediaLayer' or not f.exists():
        continue
    dx, dy = AJUSTE.get(anio, (0, 0))
    X, Y = Transformer.from_crs(26915, 3857, always_xy=True).transform(gx + dx + E0, gy + dy + N0)
    a, b, c, d, e, g_, g, h = capa['georeference']['coefficients']
    # X = (a u + b v + c) / (g u + h v + 1), Y = (d u + e v + g_) / (...): se invierte punto a punto
    m11, m12, m21, m22 = a - g * X, b - h * X, d - g * Y, e - h * Y
    r1, r2 = X - c, Y - g_
    det = m11 * m22 - m12 * m21
    u, v = (r1 * m22 - m12 * r2) / det, (m11 * r2 - m21 * r1) / det
    im = np.asarray(Image.open(f).convert('RGB'))
    fuera = (u < 0) | (v < 0) | (u >= im.shape[1] - 1) | (v >= im.shape[0] - 1)
    u, v = np.clip(u, 0, im.shape[1] - 1.001), np.clip(v, 0, im.shape[0] - 1.001)
    j, i = u.astype(int), v.astype(int)
    p, q = (u - j)[..., None], (v - i)[..., None]
    res = (im[i, j] * (1 - p) + im[i, j + 1] * p) * (1 - q) + (im[i + 1, j] * (1 - p) + im[i + 1, j + 1] * p) * q
    res[fuera] = 0
    Image.fromarray(res.astype(np.uint8)).save(salida / f'aerea_{anio}.jpg', quality=93)
    print(anio, 'cubierto', round(float(1 - fuera.mean()), 2), 'm/px del original', round(float(np.hypot(a, d)) * .866, 2))
