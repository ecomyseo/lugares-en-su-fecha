"""python -X utf8 arboles_en_foto.py <central_park|brooklyn> <año>

¿Está cada árbol del juego en una aérea de otro año? Aprende en esa misma foto cómo es una copa (árboles de copa ancha, que ya eran viejos)
y cómo es el suelo sin árbol, por bloques de 200 m para no copiarse del vecino, y da una probabilidad a cada tronco.
Escribe D:/juegos/auditorias/2026-12-25/foto_<escenario>_<año>.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier

Image.MAX_IMAGE_PIXELS = None
esc, ano = sys.argv[1], sys.argv[2]
if esc == 'central_park':
    A = json.loads(Path('D:/dev/central-park-1981/salida/arboles/arboles.json').read_text(encoding='utf-8'))
    DL, O, r = 'D:/dev/central-park-1981_dl', (-73.9714, 40.7746), np.array([a['copa_m'] for a in A])
    dentro, viejo = np.array([a['zona'] not in ('calle',) for a in A]), 12
else:
    sys.path.insert(0, 'D:/dev/verrazano-1980/tools')
    import geo
    A = json.loads(Path('D:/dev/verrazano-1980/datos/arboles1980.json').read_text(encoding='utf-8'))
    DL, O, r = 'D:/dev/verrazano-1980_dl', None, np.array([a['copa_m'] for a in A])
    dentro, viejo = np.ones(len(A), bool), 9
P = np.array([(a['x'], a['y']) for a in A])
T = json.loads(Path(DL, f'foto{ano}.json').read_text())


def a_pixel(Q):
    if O:
        ida, vuelta = Transformer.from_crs('EPSG:4326', 'EPSG:26918', always_xy=True), Transformer.from_crs('EPSG:26918', 'EPSG:3857', always_xy=True)
        ox, oy = ida.transform(*O)
        mx, my = vuelta.transform(Q[:, 0] + ox, Q[:, 1] + oy)
    else:
        lon, lat = geo.a_grados(Q[:, 0], Q[:, 1])
        mx, my = Transformer.from_crs('EPSG:4326', 'EPSG:3857', always_xy=True).transform(lon, lat)
    return (T['my1'] - np.asarray(my)) / T['mpp'], (np.asarray(mx) - T['mx0']) / T['mpp']


im = Image.open(f'{DL}/foto{ano}.png').convert('L')
F = 3                                                         # 0,30 m de mercator a unos 0,68 m de terreno
im = np.asarray(im.resize((im.width // F, im.height // F), Image.BOX), np.float32)
sd = np.sqrt(np.maximum(nd.uniform_filter(im ** 2, 7) - nd.uniform_filter(im, 7) ** 2, 0))
capas = np.stack([im, im - nd.gaussian_filter(im, 10), im - nd.gaussian_filter(im, 30), nd.gaussian_gradient_magnitude(im, 1.2), sd, nd.minimum_filter(im, 7), nd.maximum_filter(im, 7)], -1)
paso = [(i, j) for i in range(-9, 10, 3) for j in range(-9, 10, 3)]


def rasgos(Q):
    i, j = a_pixel(Q)
    i, j = (i / F).astype(int), (j / F).astype(int)
    return np.hstack([capas[np.clip(i + a, 0, im.shape[0] - 1), np.clip(j + b, 0, im.shape[1] - 1)][:, (1, 4) if (a, b) != (0, 0) else slice(None)] for a, b in paso])


rng = np.random.default_rng(5)
d, _ = cKDTree(P).query(P[rng.integers(0, len(P), 200000)] + rng.normal(0, 18, (200000, 2)))
rng = np.random.default_rng(5)
Q = P[rng.integers(0, len(P), 200000)] + rng.normal(0, 18, (200000, 2))
Q = Q[(d > 9)][:12000]
si = np.flatnonzero((r >= viejo) & dentro)
si = si if len(si) < 12000 else np.random.default_rng(1).permutation(si)[:12000]
X, y, D = np.vstack([rasgos(P[si]), rasgos(Q)]), np.r_[np.ones(len(si)), np.zeros(len(Q))], np.vstack([P[si], Q])
bl = lambda q: (np.floor(q[:, 0] / 200) * 7 + np.floor(q[:, 1] / 200) * 13).astype(int) % 4
w = np.where(y > 0, .5 / len(si), .5 / len(Q)) * len(y)
R, pt, pa = rasgos(P), np.zeros(len(y)), np.zeros(len(P))
for k in range(4):
    e = bl(D) != k
    m = HistGradientBoostingClassifier(max_iter=120, learning_rate=.08, max_leaf_nodes=15, l2_regularization=2, random_state=0).fit(X[e], y[e], sample_weight=w[e])
    pt[~e] = m.predict_proba(X[~e])[:, 1]
    pa[bl(P) == k] = m.predict_proba(R[bl(P) == k])[:, 1]
med = {f'p<{c}': {'copa_ancha': round(float((pt[y > 0] < c).mean()), 3), 'sin_arbol': round(float((pt[y == 0] < c).mean()), 3), 'todos': int((pa < c).sum())} for c in (.05, .1, .2, .5, .7)}
sal = Path('D:/juegos/auditorias/2026-12-25')
(sal / f'foto_{esc}_{ano}.json').write_text(json.dumps({'medida': med, 'muestras': [len(si), len(Q)], 'p': [round(float(v), 3) for v in pa]}), encoding='utf-8')
print(esc, ano, len(si), len(Q), json.dumps(med))
