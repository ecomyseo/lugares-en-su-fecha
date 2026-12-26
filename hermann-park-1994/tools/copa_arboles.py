"""python -X utf8 tools/copa_arboles.py -> datos/arboles_copa_1983.json (lo aplica salida/arboles/colocar.py)

Árboles en la copa que se ve en la aérea de 17/02/1983 (tools/copa.py) y que el juego no tiene. Cada uno sale de una copa vista:
primero las cimas del censo (láser de 2001 + ortofoto de 1995) que caen en copa de 1983, después las copas que se distinguen en las
ortofotos, y por último el centro de cada claro de copa que aún queda sin árbol. Altura: la del láser donde lo hay (x 0,85), y si no,
la de los árboles de al lado.
`quita`: árboles del juego sin copa ni en 1983 ni en 1995.

Parte del reparto SIN estos cambios: se ejecuta sobre datos/revision/arboles_base.json (copia de instancias.json de antes).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import copa  # noqa: E402
import troncos  # noqa: E402
import geo  # noqa: E402
from copa import H, REV, W, X0, Y1  # noqa: E402

leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
base = REV / 'arboles_base.json'
if not base.exists():
    base.write_bytes((R / 'salida/arboles/instancias.json').read_bytes())
inst = json.loads(base.read_text(encoding='utf-8'))['instancias']
Z = np.load(REV / 'copa_aerea.npz')
C, p83, p95 = Z['copa'], Z['p83'] / 255, Z['p95'] / 255


def pix(x, y):
    return np.clip((Y1 - y).astype(int), 0, H - 1), np.clip((x - X0).astype(int), 0, W - 1)


# dónde no puede ir un tronco: tipos de suelo, edificios, vía y la orilla del lago (ya revisada árbol a árbol y aprobada)
duro, obra = troncos.mascara()
no = cv2.dilate(duro, np.ones((3, 3), np.uint8))
no |= cv2.dilate(obra, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
for v in leer('datos/trafico.json')['trenes']:
    cv2.polylines(no, [np.round(np.asarray(v['puntos'], float)[:, :2] * [1, -1] + [-X0, Y1]).astype(np.int32)], False, 1, 7)
lago = leer('datos/lago_1995.json')['elementos']
L = np.array([geo.a_local(*c) for c in lago[leer('datos/suelo/aguas.json')['lago']['poligono']]['puntos']], float)
L = np.round(L * [1, -1] + [-X0, Y1]).astype(np.int32)
cerca_lago = np.zeros((H, W), np.uint8)
cv2.fillPoly(cerca_lago, [L], 1)
cv2.polylines(cerca_lago, [L], True, 1, 56)
no |= cerca_lago

# censo (cimas medidas) y alturas de referencia
M = np.asarray(leer('datos/arboles_1995.json')['arboles'], float)
M = M[(M[:, 0] > X0 + 3) & (M[:, 0] < X0 + W - 3) & (M[:, 1] < Y1 - 3) & (M[:, 1] > Y1 - H + 3) & (M[:, 2] > 3.5)]
arbol = cKDTree(M[:, :2])


def altura(x, y, r):
    d, i = arbol.query((x, y), k=6)
    q = M[i[d < 30], 2]
    return float(np.clip(np.median(q) * .85 if len(q) else 3 + 2 * r, 6, 18))


def picos(n):
    a = copa.orto(n)
    s = a[..., 2] * .7 + a.mean(2) * .3
    s = s - cv2.GaussianBlur(s, (0, 0), 9)
    s /= np.sqrt(cv2.GaussianBlur(s * s, (0, 0), 9)) + 4
    q = -cv2.Laplacian(cv2.GaussianBlur(s, (0, 0), 1.8), cv2.CV_32F) * 1.8 ** 2
    m = (q == cv2.dilate(q, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))) & (q > .25) & (C > 0)
    i, j = np.nonzero(m)
    o = np.argsort(-q[i, j])
    return np.c_[X0 + j[o] + .5, Y1 - i[o] - .5]


# las copas que faltan según las diferencias confirmadas: donde piden ponerlas «a su tamaño», sale antes la pequeña que coincide
dif = leer('datos/arboles_diferencias_1981.json')
quiere = np.array([(x, y) for k in ('Z1-15', 'Z4-01') for x, y, r in dif['puntos'][k]])
cambiados, vq = [], cKDTree(quiere)
for n, l in inst.items():
    if n.startswith(('mata', 'seto')):
        continue
    sale = [q for q in l if vq.query(q[:2])[0] < 4.5]
    cambiados += [[round(float(q[0]), 2), round(float(q[1]), 2)] for q in sale]
    inst[n] = [q for q in l if vq.query(q[:2])[0] >= 4.5]
puesta = copa.juego(inst)
dentro = cv2.distanceTransform(C, cv2.DIST_L2, 3)
yy, xx = np.mgrid[-8:9, -8:9]
rr = np.hypot(xx, yy)
nuevos, rejilla = [], {}


def prueba(x, y, r, alto, fuente, libre_min=.55):
    i, j = int(Y1 - y), int(x - X0)
    if not (9 <= i < H - 9 and 9 <= j < W - 9) or no[i, j]:
        return False
    d = rr <= r
    c, g = C[i - 8:i + 9, j - 8:j + 9][d], puesta[i - 8:i + 9, j - 8:j + 9][d]
    if c.mean() < .6 or ((c > 0) & (g == 0)).mean() < libre_min:
        return False
    k = (i // 8, j // 8)
    if any((a - x) ** 2 + (b - y) ** 2 < (.72 * (r + s)) ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b, s in rejilla.get((k[0] + u, k[1] + v), ())):
        return False
    rejilla.setdefault(k, []).append((x, y, r))
    cv2.circle(puesta, (j, i), int(round(r)), 1, -1)
    nuevos.append({'x': round(float(x), 1), 'y': round(float(y), 1), 'alto': round(float(alto), 1), 'radio': round(float(r), 1), 'fuente': fuente})
    return True


def forzada(x, y, r, fuente, tope=.6):
    for d in (0, 1, 2, 3):
        for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
            u, v = x + d * np.cos(a), y + d * np.sin(a)
            i, j = int(Y1 - v), int(u - X0)
            if no[i, j]:
                continue
            disco = rr <= r
            if puesta[i - 8:i + 9, j - 8:j + 9][disco].mean() > tope:
                return False
            k = (i // 8, j // 8)
            if any((a_ - u) ** 2 + (b - v) ** 2 < (.65 * (r + s)) ** 2 for p in (-1, 0, 1) for q in (-1, 0, 1) for a_, b, s in rejilla.get((k[0] + p, k[1] + q), ())):
                return False
            rejilla.setdefault(k, []).append((u, v, r))
            cv2.circle(puesta, (j, i), int(round(r)), 1, -1)
            nuevos.append({'x': round(float(u), 1), 'y': round(float(v), 1), 'alto': round(altura(u, v, r), 1), 'radio': round(float(r), 1), 'fuente': fuente})
            return True
    return False


for k, l in dif['puntos'].items():
    print(k, sum(forzada(x, y, r, k, .75) for x, y, r in l), 'de', len(l))
for k, z in dif['poligonos'].items():
    p, r = np.asarray(z['p'], np.float32), z['r']
    n = 0
    for f, y in enumerate(np.arange(p[:, 1].min() + r / 2, p[:, 1].max(), 1.25 * r)):
        for x in np.arange(p[:, 0].min() + (f % 2) * .65 * r, p[:, 0].max(), 1.3 * r):
            if cv2.pointPolygonTest(p, (float(x), float(y)), False) >= 0:
                n += forzada(x, y, r, k.rstrip('b'))
    print(k, n)

for x, y, al, ra, *_ in M[np.argsort(-M[:, 2])]:
    prueba(x, y, float(np.clip(ra, 2.5, 5.5)), np.clip(al * .85, 5, 22), 'censo')
print('del censo', len(nuevos), flush=True)
n0 = len(nuevos)
for n in ('orto_1995', 'orto_1983'):
    for x, y in picos(n):
        i, j = int(Y1 - y), int(x - X0)
        r = float(np.clip(dentro[i, j] + 2.5, 3.8, 5.0))
        prueba(x, y, r, altura(x, y, r), 'copa ' + n[-4:])
print('de las ortofotos', len(nuevos) - n0, flush=True)
n0 = len(nuevos)
for vuelta in range(3):
    hueco = ((C > 0) & (puesta == 0) & (no == 0)).astype(np.uint8)
    d = cv2.distanceTransform(hueco, cv2.DIST_L2, 3)
    i, j = np.nonzero((d >= 2.0) & (d == cv2.dilate(d, np.ones((5, 5), np.uint8))))
    for k in np.argsort(-d[i, j]):
        x, y, r = X0 + j[k] + .5, Y1 - i[k] - .5, float(np.clip(d[i[k], j[k]] + 2.0, 3.6, 4.8))
        prueba(x, y, r, altura(x, y, r), 'claro de copa', .4)
print('en claros de copa', len(nuevos) - n0, flush=True)

# hoja en enero de 1995, para la especie (mismas dos columnas que el censo)
a95 = copa.orto('orto_1995')
ndvi = cv2.blur((a95[..., 2] - a95[..., 1]) / (a95[..., 2] + a95[..., 1] + 1), (5, 5))
luz = cv2.blur(a95.mean(2), (5, 5))
for q in nuevos:
    i, j = int(Y1 - q['y']), int(q['x'] - X0)
    q['ndvi'], q['luz'] = round(float(ndvi[i, j]), 2), round(float(luz[i, j]))

# quitar: ni rastro de copa en ninguna de las dos fotos (los comprobados uno a uno no se tocan)
suave83, suave95 = cv2.blur(p83.astype(np.float32), (5, 5)), cv2.blur(p95.astype(np.float32), (5, 5))
max83, max95 = cv2.dilate(suave83, np.ones((7, 7), np.uint8)), cv2.dilate(suave95, np.ones((7, 7), np.uint8))
fijos = [(q['x'], q['y']) for q in leer('datos/arboles_orilla_1983.json')['nuevos']] + [(q['x'], q['y']) for q in leer('datos/liquidambar.json')['marcas']]
fijos = cKDTree(np.array(fijos))
P = np.array([q[:2] for n, l in inst.items() if not n.startswith(('mata', 'seto')) for q in l], float)
m = (P[:, 0] > X0 + 3) & (P[:, 0] < X0 + W - 3) & (P[:, 1] < Y1 - 3) & (P[:, 1] > Y1 - H + 3)
P = P[m]
i, j = pix(P[:, 0], P[:, 1])
fuera = (max83[i, j] < .06) & (max95[i, j] < .12) & (no[i, j] == 0) & (fijos.query(P)[0] > 3)
# y los que caen sobre gris claro y liso de la de 1983 (coches, patios, cubiertas), sin copa a menos de 4 m
a83 = copa.orto('orto_1983')
rojo, claro = cv2.blur(a83[..., 2] - a83[..., 1], (5, 5)), cv2.blur(a83.mean(2), (5, 5))
fuera |= (cv2.dilate(C, np.ones((9, 9), np.uint8))[i, j] == 0) & (rojo[i, j] < 8) & (claro[i, j] > 125) & (fijos.query(P)[0] > 3)
fuera &= cerca_lago[i, j] == 0                                              # la orilla del lago está aprobada: no se toca
quita = [[round(float(x), 2), round(float(y), 2)] for x, y in P[fuera]] + cambiados
(R / 'datos/arboles_copa_1983.json').write_text(json.dumps({'nota': __doc__.split('\n')[2], 'nuevos': nuevos, 'quita': quita}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('nuevos', len(nuevos), 'quitados', len(quita), 'copa sin árbol que queda: %.1f ha de %.1f' % (((C > 0) & (puesta == 0)).sum() / 1e4, C.sum() / 1e4))
