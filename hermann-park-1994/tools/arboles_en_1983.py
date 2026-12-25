"""python -X utf8 tools/arboles_en_1983.py

¿Estaba cada árbol del censo (aérea de enero de 1995) en la aérea de febrero de 1983? Compara un recorte de 15 m alrededor de cada tronco
con recortes de árboles seguros (14 a 28 m de alto en 2001: ya eran grandes en 1983) y de suelo sin árbol, y da una probabilidad.
Se entrena y se mide en cuadros distintos (bloques de 200 m), para que no se copie de un vecino.
Escribe datos/base/arboles_en_1983.json {'x,y': probabilidad} y su medida.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier

B = Path(__file__).resolve().parents[1]
leer = lambda f: json.loads((B / f).read_text(encoding='utf-8'))
T = leer('datos/base/transformaciones.json')['orto_1983']
im = np.array(Image.open(B / 'datos/base/orto_1983.png').convert('RGB')).astype(np.float32)
A = leer('salida/arboles/especies.json')
P, H = np.array([(a['x'], a['y']) for a in A]), np.array([a['alto_m'] for a in A])

luz = im.mean(-1)
capas = [im[..., 0], im[..., 1], im[..., 2], luz - nd.gaussian_filter(luz, 8), luz - nd.gaussian_filter(luz, 20), nd.gaussian_gradient_magnitude(luz, 1),
         np.sqrt(np.maximum(nd.uniform_filter(luz ** 2, 7) - nd.uniform_filter(luz, 7) ** 2, 0)), nd.minimum_filter(luz, 5), nd.maximum_filter(luz, 5), im[..., 0] - im[..., 2]]
capas = np.stack([nd.gaussian_filter(c, .7) for c in capas], -1)
paso = [(i, j) for i in range(-6, 7, 2) for j in range(-6, 7, 2)]


def rasgos(Q):
    i, j = (T['y1'] - Q[:, 1]).astype(int), (Q[:, 0] - T['x0']).astype(int)
    f = [capas[np.clip(i + a, 0, capas.shape[0] - 1), np.clip(j + b, 0, capas.shape[1] - 1)][:, (3, 4, 6, 9) if (a, b) != (0, 0) else slice(None)] for a, b in paso]
    return np.hstack(f)


rng = np.random.default_rng(7)
Q = np.c_[rng.uniform(P[:, 0].min(), P[:, 0].max(), 90000), rng.uniform(P[:, 1].min(), P[:, 1].max(), 90000)]
Q = Q[cKDTree(P).query(Q)[0] > 9]
Q = Q[rng.permutation(len(Q))[:20000]]
si = (H >= 14) & (H <= 28)
X, y, D = np.vstack([rasgos(P[si]), rasgos(Q)]), np.r_[np.ones(si.sum()), np.zeros(len(Q))], np.vstack([P[si], Q])
bloque = lambda q: (np.floor(q[:, 0] / 200) * 7 + np.floor(q[:, 1] / 200) * 13).astype(int) % 5
peso = np.where(y > 0, .5 / y.sum(), .5 / (1 - y).sum()) * len(y)
R, pt, pa = rasgos(P), np.zeros(len(y)), np.zeros(len(P))
for k in range(5):
    e, v = bloque(D) != k, bloque(D) == k
    m = HistGradientBoostingClassifier(max_iter=200, learning_rate=.06, max_leaf_nodes=15, l2_regularization=2, random_state=0).fit(X[e], y[e], sample_weight=peso[e])
    pt[v] = m.predict_proba(X[v])[:, 1]
    q = bloque(P) == k
    pa[q] = m.predict_proba(R[q])[:, 1]
med = {f'p<{c}': {'arboles_seguros': round(float((pt[y > 0] < c).mean()), 4), 'suelo_sin_arbol': round(float((pt[y == 0] < c).mean()), 3), 'del_censo': int((pa < c).sum())} for c in (.05, .1, .2, .3, .5, .8)}
(B / 'datos/base/arboles_en_1983.json').write_text(json.dumps({'medida': med, 'p': {f"{a['x']},{a['y']}": round(float(q), 3) for a, q in zip(A, pa)}}, ensure_ascii=False), encoding='utf-8')
print(json.dumps(med, indent=0), 'más de 28 m:', int((H > 28).sum()))
