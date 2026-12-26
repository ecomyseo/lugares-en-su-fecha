"""python -X utf8 salida/arboles/colocar.py : cada árbol de HOY, con su especie -> instancias.json, especies.json, ESTADO.txt

Sitio, altura y copa: copas del láser de 2018 (datos/base/superficie_2018.npz) que siguen verdes en la aérea de 2022, y las copas nuevas que
solo se ven en 2022. Especie, por este orden:
1. ejemplar identificado hoy en ese mismo sitio (iNaturalist; tools/cipreses.py);
2. el mismo árbol que ya estaba en el escenario de 1981, con la especie que allí tiene;
3. alineación de roble vivo de las calles y del estanque largo;
4. por porte, la más parecida de las que constan alrededor: es una suposición y así va apuntada en especies.json.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / 'tools'))
from cota import cota  # noqa: E402
import cipreses  # noqa: E402
import mapa_hoy  # noqa: E402
import suelo_lejos  # noqa: E402

leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
rng = np.random.default_rng(2026)
D = np.load(R / 'datos/suelo/tipos.npz')
T, X0, Y1, RES, NOM = D['t'], float(D['x0']), float(D['y1']), float(D['res']), [str(n) for n in D['nombres']]
HH, W = T.shape
X1, Y0 = X0 + W * RES, Y1 - HH * RES
L = np.load(R / 'datos/base/superficie_2018.npz')
LX, LY = float(L['x0']), float(L['y1'])
AL, AN = L['arriba'].shape
zlejos = suelo_lejos.altura()
gx, gy = np.meshgrid(LX + np.arange(AN) + .5, LY - np.arange(AL) - .5)
H = np.where(L['arriba'] > -90, L['arriba'] - zlejos(gx, gy), 0).astype(np.float32)

# ---- verde de 2022 a 1 m y huellas de los edificios
rgb, ir = mapa_hoy.foto()
ir = ir if ir.ndim == 2 else ir[..., 0]
red = lambda a: cv2.resize(a.astype(np.float32), (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA)
rojo, inf = red(rgb[..., 0]), red(ir)
F = np.zeros((AL, AN), np.float32)
n = (inf - rojo) / (inf + rojo + 1)
F[:min(AL, n.shape[0]), :min(AN, n.shape[1])] = n[:AL, :AN]
casa = np.zeros((AL, AN), np.uint8)
for e in leer('salida/edificios/edificios.json'):
    q = np.asarray(e['p'], float)
    cv2.fillPoly(casa, [np.round(np.c_[q[:, 0] - LX, LY - q[:, 1]] * 16 - 8).astype(np.int32)], 1, shift=4)
muro = cv2.dilate(casa, np.ones((3, 3), np.uint8)) > 0
umbral = float(cv2.threshold(np.clip((F[~muro] + .3) * 255 / 1.0, 0, 255).astype(np.uint8), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0]) / 255 - .3
print('umbral de verde', round(umbral, 3))
verde = F > umbral
copa = np.where((H > 2.6) & (H < 42) & verde & ~muro & (L['clase'] != 17), H, 0).astype(np.float32)
copa = cv2.morphologyEx(copa, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
g = cv2.GaussianBlur(copa, (0, 0), 1.3)

# ---- cimas: la ventana crece con la altura del árbol
radios = {4: g < 7, 6: (g >= 7) & (g < 12), 7: (g >= 12) & (g < 18), 9: g >= 18}
cima = np.zeros_like(verde)
for r, m in radios.items():
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)) > 0
    cima |= m & (maximum_filter(g, footprint=k) == g)
cima &= g > 2.4
i, j = np.nonzero(cima)
q = cKDTree(np.c_[j, i])
orden, vivo = np.argsort(-g[i, j]), np.ones(len(i), bool)
for a in orden:                                             # mesetas y cimas gemelas: manda la más alta
    if vivo[a]:
        for b in q.query_ball_point((j[a], i[a]), 2.6 + .09 * g[i[a], j[a]]):
            if b != a:
                vivo[b] = False
i, j = i[vivo], j[vivo]
# copa de cada uno: su parte del suelo tapado
cc = np.zeros((AL, AN), np.int32)
cc[i, j] = np.arange(1, len(i) + 1)
tapado = g > 2
_, et = cv2.distanceTransformWithLabels((cc == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
due = np.zeros(et.max() + 1, np.int32)
due[et[i, j]] = np.arange(1, len(i) + 1)
area = np.bincount(due[et][tapado], minlength=len(i) + 1)[1:]
alto = np.array([copa[max(a - 1, 0):a + 2, max(b - 1, 0):b + 2].max() for a, b in zip(i, j)])
radio = np.clip(np.sqrt(area / np.pi), 1.2, 11)
P = np.c_[LX + j + .5, LY - i - .5]
ok = (alto > 3) & (area > 5)
P, alto, radio = P[ok], alto[ok], radio[ok]
crece = np.where(alto < 12, 1.12, 1.03)                     # cuatro años más, de 2018 a la aérea de 2022
alto = alto * crece
print(len(P), 'copas en el láser de 2018 que siguen verdes en 2022')

dentro = (P[:, 0] > X0 + 2) & (P[:, 0] < X1 - 2) & (P[:, 1] > Y0 + 2) & (P[:, 1] < Y1 - 2)
FUERA_P, FUERA_H, FUERA_R = P[~dentro], alto[~dentro], radio[~dentro]
P, alto, radio = P[dentro], alto[dentro], radio[dentro]


def tipo(x, y):
    return T[np.clip(((Y1 - y) / RES).astype(int), 0, HH - 1), np.clip(((x - X0) / RES).astype(int), 0, W - 1)]


# ---- el tronco, fuera del agua, de los muros, de la calzada, de las sendas y de la vía
VETO = np.isin(np.arange(len(NOM)), [NOM.index(n) for n in ('agua', 'edificio', 'asfalto', 'canal', 'senda', 'plaza', 'green', 'arena')])
via = np.concatenate([np.asarray(v['puntos'], float)[:, :2] for v in leer('datos/trafico.json')['trenes']]) if leer('datos/trafico.json').get('trenes') else np.zeros((1, 2)) + 1e6
VIA = cKDTree(via)
an = np.linspace(0, 2 * np.pi, 17)[:-1]
bien = lambda q: ~VETO[tipo(q[:, 0], q[:, 1])] & (VIA.query(q)[0] > 2.4)
quita = np.zeros(len(P), bool)
for a in np.nonzero(~bien(P))[0]:
    for d in np.arange(.5, max(4., radio[a] * .8), .5):
        q = P[a] + d * np.c_[np.cos(an), np.sin(an)]
        o = bien(q)
        if o.any():
            P[a] = q[o][0]
            break
    else:
        quita[a] = True
P, alto, radio = P[~quita], alto[~quita], radio[~quita]
_, u = np.unique(np.round(P / 1.2), axis=0, return_index=True)
P, alto, radio = P[u], alto[u], radio[u]

# ---- especie
meta = json.loads((AQUI / '_trabajo/meta.json').read_text(encoding='utf-8'))
FAM = {'vivo': ['vivo_a', 'vivo_b', 'vivo_c'], 'taeda': ['taeda_a', 'taeda_b', 'taeda_c'], 'nigra': ['nigra_a', 'nigra_b'], 'olmo': ['olmo_a', 'olmo_b'], 'pacana': ['pacana'],
       'calvo': ['calvo_a', 'calvo_b', 'calvo_c'], 'sicomoro': ['sicomoro'], 'ambar': ['ambar']}
NOMBRE = {'vivo': 'Quercus virginiana', 'taeda': 'Pinus taeda', 'nigra': 'Quercus nigra', 'olmo': 'Ulmus crassifolia', 'pacana': 'Carya illinoinensis'}
V = json.loads(Path('D:/dev/hermann-park-1994/salida/arboles/especies.json').read_text(encoding='utf-8'))
VP = cKDTree(np.array([(a['x'], a['y']) for a in V]))
dv, kv = VP.query(P)
_l = leer('datos/liquidambar.json')
hoy = [m for m in _l['marcas'] if m['color'] != 'amarillo'] + _l['sin_arbol']           # los que constan hoy, también los dos de los aparcamientos
AM = cKDTree(np.array([(m['x'], m['y']) for m in hoy]))
caduca = cipreses.asigna(P, alto, (dv > 4))
filas = [p['linea'] for p in mapa_hoy.piezas() if p['tags'].get('natural') == 'tree_row' and len(p['linea']) > 1]
calles = [p['linea'] for p in mapa_hoy.piezas() if p['tags'].get('highway') in ('primary', 'secondary', 'tertiary', 'residential') and len(p['linea']) > 1]


def cerca(P, lineas, r):
    q = np.concatenate([np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 2)))[:, None] for a, b in zip(l[:-1], l[1:])]) for l in lineas])
    return cKDTree(q).query(P)[0] < r


enfila = cerca(P, filas, 5) if filas else np.zeros(len(P), bool)
encalle = cerca(P, calles, 14)
inst, lista = {}, []
z = cota(P[:, 0], P[:, 1])


def modelo(f, h, r, p):
    if f == 'joven':
        return 'joven', float(np.clip(h / meta['joven']['alto'], .5, 1.25))
    k = {'taeda': .15, 'vivo': .55}.get(f, .35)
    n = min(FAM[f], key=lambda q: abs(np.log(h / meta[q]['alto'])) * (1 - k) + abs(np.log(r / meta[q]['radio'])) * k + cipreses.azar(3, p).random() * .12)
    if f == 'taeda' and h < 13:
        return 'taeda_j', float(np.clip(h / meta['taeda_j']['alto'], .5, 1.3))
    return n, float(np.clip(np.exp(np.log(h / meta[n]['alto']) * (1 - k) + np.log(r / meta[n]['radio']) * k), .5, 1.35))


cuenta = {}
da, ka = AM.query(P)
usado = set()
for k in np.argsort(da):                                   # cada liquidámbar identificado hoy, en la copa más cercana
    if da[k] < 12 and int(ka[k]) not in usado:
        usado.add(int(ka[k]))
        caduca[int(k)] = ('Liquidambar styraciflua', 'ejemplar')
for a in range(len(P)):
    h, r, u = alto[a], radio[a], cipreses.azar(2022, P[a]).random()
    if a in caduca and caduca[a][1] == 'ejemplar':
        e, prueba = caduca[a][0], 'identificado hoy en este sitio (iNaturalist)'
        f = cipreses.FAMILIA[e]
    elif dv[a] < 4 and V[kv[a]]['alto_m'] > 6 and V[kv[a]].get('modelo', 'joven') != 'joven':
        e, m = V[kv[a]]['especie'], V[kv[a]]['modelo']
        f, prueba = next((q for q, x in FAM.items() if m in x or m.startswith(q)), 'vivo'), 'el mismo árbol del escenario de 1981'
    elif (enfila[a] or encalle[a]) and r > .28 * h and h < 20:
        f, prueba = 'vivo', 'alineación de calle o paseo'
        e = NOMBRE[f]
    elif a in caduca and h >= 6.5 and u < .35:              # iNaturalist recoge más lo llamativo que lo corriente
        e, prueba = caduca[a][0], 'especie supuesta por las identificadas hoy alrededor'
        f = cipreses.FAMILIA[e]
    elif h < 5:
        f, e, prueba = 'joven', 'sin determinar, joven', 'plantado hace poco'
    else:
        f = 'taeda' if h > 15 and r / h < .24 else 'vivo' if r / h > .36 or u < .72 else 'nigra' if u < .9 else 'olmo'
        e, prueba = NOMBRE[f], 'especie supuesta por su porte'
    n, s = modelo(f, h, r, P[a])
    cuenta[prueba] = cuenta.get(prueba, 0) + 1
    inst.setdefault(n, []).append([round(float(P[a, 0]), 2), round(float(P[a, 1]), 2), round(float(z[a]) - .04, 2), round(float(cipreses.azar(5, P[a]).uniform(0, 360)), 1), round(s, 3)])
    lista.append({'x': round(float(P[a, 0]), 1), 'y': round(float(P[a, 1]), 1), 'alto_m': round(float(h), 1), 'especie': e, 'modelo': n, 'prueba': prueba})

# ---- monte bajo de los bosques y arbolado de alrededor
j, i = np.nonzero(T[::12, ::12] == NOM.index('bosque'))
q = np.c_[X0 + (i * 12 + 6) * RES, Y1 - (j * 12 + 6) * RES]
for x, y in q[rng.random(len(q)) < .06]:
    for _ in range(int(rng.integers(1, 4))):
        a, b = x + rng.normal(0, 1.6), y + rng.normal(0, 1.6)
        if NOM[tipo(np.array([a]), np.array([b]))[0]] == 'bosque':
            inst.setdefault('mata_g' if rng.random() < .35 else 'mata_m', []).append([round(a, 2), round(b, 2), round(float(cota(a, b)) - .04, 2), round(float(rng.uniform(0, 360)), 1), round(float(rng.uniform(.6, 1.15)), 3)])
zf = zlejos(FUERA_P[:, 0], FUERA_P[:, 1])
for p, h, r, zz in zip(FUERA_P, FUERA_H, FUERA_R, zf):
    if h > 5:
        n, s = modelo('taeda' if h > 16 and r / h < .24 else 'vivo' if h < 14 else 'nigra', h, r, p)
        inst.setdefault(n, []).append([round(float(p[0]), 1), round(float(p[1]), 1), round(float(zz), 2), round(float(rng.uniform(0, 360)), 1), round(s, 3)])

mallas = {n: {'lods': 2 if n.startswith('mata') else 3, 'colision': 'ninguna' if n.startswith('mata') else 'caja', 'sombra': True,
              'distancia_max': 90 if n.startswith('mata') else 0, 'pantallas': [.5, .12] if n.startswith('mata') else [.5, .16, .05]} for n in inst}
viejo = json.loads(Path('D:/dev/hermann-park-1994/salida/arboles/instancias.json').read_text(encoding='utf-8'))['mallas']
mallas = {n: viejo.get(n, m) for n, m in mallas.items()}
(AQUI / 'instancias.json').write_text(json.dumps({'mallas': mallas, 'instancias': inst}, ensure_ascii=False), encoding='utf-8')
(AQUI / 'especies.json').write_text(json.dumps(lista, ensure_ascii=False), encoding='utf-8')
(AQUI / 'ESTADO.txt').write_text('v1\n', encoding='utf-8')
print(len(P), 'árboles en el parque,', len(FUERA_P), 'alrededor; quitados por no caber', int(quita.sum()))
print(cuenta, {n: len(a) for n, a in inst.items()}, 'liquidámbares de hoy colocados', len(usado), 'de', len(hoy))
