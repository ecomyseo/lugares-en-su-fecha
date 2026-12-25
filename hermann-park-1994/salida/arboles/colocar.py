"""python -X utf8 salida/arboles/colocar.py : cada árbol de la aérea de enero de 1995, con su especie -> instancias.json, especies.json, ESTADO.txt

Sitio, altura y copa: datos/arboles_1995.json (copas contadas en la ortofoto del 23/01/1995, altura del láser de 2001; tools/arboles_1995b.py). Especie, por este orden:
1. alineaciones documentadas de roble vivo (estanque largo, Fannin, Main, MacGregor, paseos): Quercus virginiana;
2. grupo de color del censo de enero: frondosa perenne -> roble vivo; perenne oscura y alta -> pino taeda; sin hoja -> la caduca identificada hoy
   en ese sitio o, si no hay, una de las identificadas alrededor (tools/cipreses.py: ciprés calvo, olmo de cedro, almez, sicómoro, liquidámbar...).
Lo segundo es una deducción por color y porte, no una prueba: va contado en especies.json.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
R = AQUI.parents[1]
sys.path.insert(0, str(R / 'tools'))
from cota import cota  # noqa: E402
import cipreses  # noqa: E402

rng = np.random.default_rng(1994)
leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
M = np.asarray(leer('datos/arboles_1995.json')['arboles'], float)                # x, y, alto, radio, ndvi, luz
c = leer('datos/base/arboles_1995.json')['arboles']
C = np.array([[a['x'], a['y']] for a in c])
GR = np.array([a['grupo_1995'] for a in c])
D = np.load(R / 'datos/suelo/tipos.npz')
T, X0, Y1, RES, NOM = D['t'], float(D['x0']), float(D['y1']), float(D['res']), [str(n) for n in D['nombres']]
HH, W = T.shape
X1, Y0 = X0 + W * RES, Y1 - HH * RES


def tipo(x, y):
    return T[np.clip(((Y1 - y) / RES).astype(int), 0, HH - 1), np.clip(((x - X0) / RES).astype(int), 0, W - 1)]


meta = json.loads((AQUI / '_trabajo/meta.json').read_text(encoding='utf-8'))
FAM = {'vivo': ['vivo_a', 'vivo_b', 'vivo_c'], 'taeda': ['taeda_a', 'taeda_b', 'taeda_c'], 'nigra': ['nigra_a', 'nigra_b'], 'olmo': ['olmo_a', 'olmo_b'], 'pacana': ['pacana'],
       'calvo': ['calvo_a', 'calvo_b', 'calvo_c'], 'sicomoro': ['sicomoro'], 'ambar': ['ambar']}
NOMBRE = {'vivo': 'Quercus virginiana', 'taeda': 'Pinus taeda', 'nigra': 'Quercus nigra', 'olmo': 'Ulmus sp. (supuesta)', 'pacana': 'Carya illinoinensis (supuesta)', 'joven': 'sin determinar, joven'}

calco = {l['id']: np.asarray(l['puntos']) for l in leer('datos/suelo/calco_1995.json')['lineas']}
FILAS = [(np.array([[-26.5, -50], [-26.5, -300]]), 7), (np.array([[31, -50], [31, -300]]), 7), (calco['fannin'], 19), (calco['main_norte'], 15), (calco['main_sur'], 15), (calco['macgregor_n'], 16),
         (calco['loop_oeste'], 11), (calco['cambridge'], 14), (calco['golf_course_dr_b'], 12), (calco['hermann_dr'], 13), (calco['zoo_circle'], 11)]


def distancia(P, q):
    d = np.full(len(P), 1e9)
    for a, b in zip(q[:-1], q[1:]):
        u = b - a
        t = np.clip(((P - a) @ u) / max(u @ u, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(*(P - a - t[:, None] * u).T))
    return d


# los que caían sobre la vía del tren: en claros de la ortofoto de 02/1983 no hay copa y se quitan; los demás se separan a 1,8 m del eje
M = M[[not any(np.hypot(a[0] - x, a[1] - y) < .6 for x, y in ((-162.5, -372.5), (-111.5, -364.5))) for a in M]]
via = cKDTree(np.array(leer('salida/tren/recorrido.json')['puntos'])[:, :2])
d, k = via.query(M[:, :2])
for i in np.nonzero(d < 1.8)[0]:
    q = via.data[k[i]]
    n = via.data[(k[i] + 1) % via.n] - via.data[k[i] - 1]
    n = np.array([-n[1], n[0]]) / np.hypot(*n)
    M[i, :2] = q + n * (1.8 if (M[i, :2] - q) @ n >= 0 else -1.8)

P = M[:, :2]
m = (P[:, 0] > X0 + 2) & (P[:, 0] < X1 - 2) & (P[:, 1] > Y0 + 2) & (P[:, 1] < Y1 - 2) & (M[:, 2] > 3)
M, P = M[m], P[m]
# el tronco no puede caer en agua, edificio o calzada: se corre hasta 3 m al borde; si no cabe, no era un árbol de ahí
VETO = np.isin(np.arange(len(NOM)), [NOM.index(n) for n in ('agua', 'edificio', 'asfalto', 'canal', 'senda', 'hormigon', 'plaza', 'green', 'arena')])
an = np.linspace(0, 2 * np.pi, 17)[:-1]
quita = np.zeros(len(P), bool)
for i in np.nonzero(VETO[tipo(P[:, 0], P[:, 1])])[0]:
    casa = NOM[tipo(P[i:i + 1, 0], P[i:i + 1, 1])[0]] == 'edificio'              # sobre una cubierta no es copa que se asome, es la cubierta
    for d in (1,) if casa else (1, 2, 3, 4):
        q = P[i] + d * np.c_[np.cos(an), np.sin(an)]
        ok = ~VETO[tipo(q[:, 0], q[:, 1])]
        if ok.any():
            P[i] = q[ok][0]
            break
    else:
        quita[i] = NOM[tipo(P[i:i + 1, 0], P[i:i + 1, 1])[0]] in ('agua', 'edificio', 'asfalto', 'canal')
M, P = M[~quita], P[~quita]
sobre_via = via.query(P)[0] < .9                                            # el ajuste al borde pudo devolver alguno a la vía
M, P = M[~sobre_via], P[~sobre_via]
# los edificios de alrededor (salida/entorno) no están en el plano de tipos: ningún tronco dentro ni a menos de 1,5 m de sus muros
MURO = np.zeros((int((Y1 - Y0) * 2), int((X1 - X0) * 2)), np.uint8)
for e in [e for k in ('nombrados', 'resto') for e in leer('salida/entorno/edificios.json')[k]] + leer('datos/suelo/obras_1995.json')['huellas']:
    q = np.asarray(e['p'], float)
    cv2.fillPoly(MURO, [np.round(np.c_[(q[:, 0] - X0) * 2, (Y1 - q[:, 1]) * 2]).astype(np.int32)], 1)
MURO = cv2.dilate(MURO, np.ones((7, 7), np.uint8))
en = MURO[np.clip(((Y1 - P[:, 1]) * 2).astype(int), 0, MURO.shape[0] - 1), np.clip(((P[:, 0] - X0) * 2).astype(int), 0, MURO.shape[1] - 1)] > 0
print('árboles quitados por caer en edificios de alrededor:', int(en.sum()))
M, P = M[~en], P[~en]
# ---- octubre de 1981: se contrasta con la ortofoto de 17/02/1983 (catorce años menos de crecimiento que el láser de 2001)
o83 = cv2.imread(str(R / 'datos/base/orto_1983.png')).astype(np.float32)
rojo83 = cv2.blur(o83[..., 2] - o83[..., 1], (5, 5))
gris83 = o83.mean(2)
textura = np.sqrt(np.maximum(cv2.blur(gris83 ** 2, (7, 7)) - cv2.blur(gris83, (7, 7)) ** 2, 0))
claro83 = cv2.blur(gris83, (5, 5))
ci, cj = np.clip((600 - P[:, 1]).astype(int), 0, o83.shape[0] - 1), np.clip((P[:, 0] + 1068).astype(int), 0, o83.shape[1] - 1)
pavimento = (rojo83[ci, cj] < 12) & (claro83[ci, cj] > 150)                      # calzada, aparcamiento, patio o cubierta
joven = (M[:, 2] < 9) & (textura[ci, cj] < 7) & (rojo83[ci, cj] > 22)            # césped liso en 1983: aún no estaba
print('árboles quitados por la aérea de 1983: en pavimento', int(pavimento.sum()), '; en césped liso', int((joven & ~pavimento).sum()))
M, P = M[~(pavimento | joven)].copy(), P[~(pavimento | joven)]
M[:, 2:4] *= np.where(M[:, 2:3] < 15, .85, .93)
# arboleda que ocupaba en 1983 el sitio del abanico, el cine y el mariposario del museo
ZONA = np.array([(48, 30), (78, 8), (103, 6), (118, 22), (106, 40), (126, 66), (108, 92), (78, 96), (58, 80)], np.float32)
nuevos = []
for gx in np.arange(50, 126, 7.5):
    for gy in np.arange(8, 96, 7.5):
        q = np.array([gx, gy]) + rng.uniform(-2.5, 2.5, 2)
        if cv2.pointPolygonTest(ZONA.reshape(-1, 1, 2), (float(q[0]), float(q[1])), False) < 0:
            continue
        nuevos.append([q[0], q[1], rng.uniform(9, 15), rng.uniform(3.2, 5), .03, 80])
print('árboles repuestos junto al museo:', len(nuevos))
if nuevos:
    M = np.vstack([M, np.asarray(nuevos, float)[:, :M.shape[1]]])
    P = np.vstack([P, np.asarray(nuevos, float)[:, :2]])

# orilla del lago, árbol a árbol, con la ortofoto de 1983 (datos/arboles_orilla_1983.json)
OR = leer('datos/arboles_orilla_1983.json')
for q in OR['quita']:
    k = np.hypot(P[:, 0] - q['x'], P[:, 1] - q['y']) < 1.5
    assert k.any(), ('no está el árbol que se quita', q)
    M, P = M[~k], P[~k]
# auditoría del 25/12/2026 (tools/fuera_1983.py): copas de 1983 que faltaban en el censo
AN = [q for q in leer('datos/arboles_anadidos_1983.json')['nuevos'] if X0 + 2 < q['x'] < X1 - 2 and Y0 + 2 < q['y'] < Y1 - 2]
FUERA = cKDTree(np.array(leer('datos/arboles_fuera_1983.json')['fuera']))
q = np.array([(a['x'], a['y']) for a in AN])
libre = ~VETO[tipo(q[:, 0], q[:, 1])] & (MURO[((Y1 - q[:, 1]) * 2).astype(int), ((q[:, 0] - X0) * 2).astype(int)] == 0) & (cKDTree(P[FUERA.query(P)[0] > .12]).query(q)[0] > 4)
libre &= cKDTree(np.array([(a['x'], a['y']) for a in OR['nuevos']])).query(q)[0] > 4
AN = [a for a, k in zip(AN, libre) if k]
SUMA = q[libre]
b = np.zeros((len(AN), M.shape[1]))
b[:, :6] = [[a['x'], a['y'], a['alto'], a['radio'], .1 if a['con_hoja'] else 0, 80] for a in AN]
M, P = np.vstack([M, b]), np.vstack([P, SUMA])
print('copas de 1983 añadidas', len(AN))
otra, fijo = {}, []                                                                       # (x, y, especie)
for q in OR['cambios']:
    k = int(np.hypot(P[:, 0] - q['x'], P[:, 1] - q['y']).argmin())
    assert np.hypot(P[k, 0] - q['x'], P[k, 1] - q['y']) < 1.5, ('no está el árbol que se cambia', q)
    M[k, 2] = q['alto']
    fijo.append((k, q['especie']))
    if 'prueba' in q:
        otra[k] = q['prueba']
for q in OR['nuevos']:
    a = np.array([[q['x'], q['y']]])
    for d in (0, 1, 2, 3, 4, 5):                                                # el pie, fuera del paseo y del agua
        c_ = a + d * np.c_[np.cos(an), np.sin(an)]
        ti = tipo(c_[:, 0], c_[:, 1])
        ok = ~VETO[ti] | (q.get('alcorque', False) & np.isin(ti, [NOM.index('hormigon'), NOM.index('plaza')]))
        if ok.any():
            a = c_[ok][:1]
            break
    else:
        raise SystemExit(f'sin sitio para {q}')
    fila_ = np.zeros((1, M.shape[1]))
    fila_[0, :6] = [a[0, 0], a[0, 1], q['alto'], q['radio'], 0, 80]
    M, P = np.vstack([M, fila_]), np.vstack([P, a])
    fijo.append((len(P) - 1, q['especie']))
    if 'prueba' in q:
        otra[len(P) - 1] = q['prueba']
fijo = dict(fijo)
print('orilla de 1983: nuevos', len(OR['nuevos']), 'cambiados', len(OR['cambios']), 'quitados', len(OR['quita']))

# nueve troncos salen dentro del gálibo del tren (error del láser): se apartan a 2,6 m del eje por su lado
VIA = np.concatenate([np.asarray(v['puntos'], float)[:, :2] for v in leer('datos/trafico.json')['trenes']])
dv, iv = cKDTree(VIA).query(P)
for i in np.nonzero(dv < 2.4)[0]:
    a = P[i] - VIA[iv[i]]
    if dv[i] < .1:
        g = VIA[(iv[i] + 1) % len(VIA)] - VIA[iv[i]]
        a = np.array([-g[1], g[0]])
    P[i] = VIA[iv[i]] + a / np.hypot(*a) * 2.6

# los que no tienen copa en la aérea de 1983: plantados después, o edificios de 2001 que el censo tomó por árboles
sigue = FUERA.query(np.round(P, 1))[0] > .12
sigue |= cKDTree(np.array([(m['x'], m['y']) for m in leer('datos/liquidambar.json')['marcas']])).query(P)[0] < .3          # los liquidámbares de hoy que pidió el usuario se quedan, con su círculo
print('fuera por la aérea de 1983', int((~sigue).sum()))
nuevo_i = np.cumsum(sigue) - 1
assert all(sigue[k] for k in fijo), 'un árbol comprobado en la foto de 1982 sale fuera'
fijo, otra = {int(nuevo_i[k]): e for k, e in fijo.items()}, {int(nuevo_i[k]): e for k, e in otra.items()}
M, P = M[sigue], P[sigue]

d, ix = cKDTree(C).query(P, k=5, distance_upper_bound=9)
votos = {g: np.zeros(len(P)) for g in set(GR)}
for k in range(5):
    ok = np.isfinite(d[:, k])
    for g in votos:
        votos[g][ok] += (GR[ix[ok, k]] == g) / (1.5 + d[ok, k])
G = np.array(list(votos))
v = np.stack([votos[g] for g in G], 1)
grupo = np.where(v.sum(1) > 0, G[v.argmax(1)], np.where(M[:, 4] > .06, 'perenne_frondosa', np.where(M[:, 5] < 72, 'perenne_oscura', 'sin_hoja')))
fila = np.zeros(len(P), bool)
for q, a in FILAS:
    fila |= distancia(P, q) < a

alto, radio = M[:, 2], np.clip(M[:, 3], 1.2, 10)
fam, prueba, nombre = [], [], {}
caduca = cipreses.asigna(P, alto / np.where(alto < 15 * .85, .85, .93), (grupo == 'sin_hoja') & ~(fila & (alto < 19)))
for i in range(len(P)):
    h, r, g = alto[i], radio[i], grupo[i]
    u = cipreses.azar(1994, P[i]).random()
    if i in fijo:
        nombre[i] = fijo[i]
        f, p = cipreses.FAMILIA.get(fijo[i], 'vivo'), otra.get(i, 'copa vista en la aérea de febrero de 1983; especie supuesta')
    elif i in caduca and (h >= 6.5 or caduca[i][0] == cipreses.CIPRES or caduca[i][1] == 'ejemplar'):
        nombre[i], q = caduca[i]
        f = cipreses.FAMILIA[nombre[i]]
        p = 'identificado hoy en el mismo sitio y ya crecido en 2001' if q == 'ejemplar' else 'sin hoja en enero; especie supuesta por las identificadas hoy alrededor'
    elif h < 6.5:
        f, p = 'joven', 'sin determinar'
    elif fila[i] and h < 19:
        f, p = 'vivo', 'alineación de la aérea'
    elif g == 'perenne_frondosa':
        f, p = ('vivo' if h < 17 else 'nigra' if u < .6 else 'taeda'), 'color de enero'
    else:                                                                       # perenne oscura
        f, p = ('taeda' if h > 13.5 or r / h < .38 else 'vivo'), 'color y porte'
    if len(SUMA) and np.hypot(*(SUMA - P[i]).T).min() < .3:
        p = 'copa vista en la aérea de febrero de 1983; especie supuesta por su color y porte'
    fam.append(f), prueba.append(p)
fam = np.array(fam)

inst, lista = {}, []
z = cota(P[:, 0], P[:, 1])
for i in range(len(P)):
    f, h, r = fam[i], alto[i], radio[i]
    rng = cipreses.azar(1995, P[i])
    if f == 'joven':
        n, e = 'joven', np.clip(h / meta['joven']['alto'], .6, 1.25)
    else:
        # las copas del láser se solapan: el radio pesa menos que la altura en los pinos, más en los robles vivos
        k = {'taeda': .15, 'vivo': .55}.get(f, .35)
        mejor = min(FAM[f], key=lambda q: abs(np.log(h / meta[q]['alto'])) * (1 - k) + abs(np.log(r / meta[q]['radio'])) * k + rng.random() * .12)
        n = mejor
        e = float(np.exp(np.log(h / meta[n]['alto']) * (1 - k) + np.log(r / meta[n]['radio']) * k))
        if f == 'taeda' and h < 13:
            n, e = 'taeda_j', h / meta['taeda_j']['alto']
        e = np.clip(e, .6, 1.3)
    inst.setdefault(n, []).append([round(float(P[i, 0]), 2), round(float(P[i, 1]), 2), round(float(z[i]) - .04, 2), round(float(rng.uniform(0, 360)), 1), round(float(e), 3)])
    lista.append({'x': round(float(P[i, 0]), 1), 'y': round(float(P[i, 1]), 1), 'alto_m': round(float(h), 1), 'especie': nombre[i] + (' (supuesta)' if 'supuesta' in prueba[i] else '') if i in nombre else NOMBRE[f], 'modelo': n, 'prueba': prueba[i]})

rng = np.random.default_rng(1996)
# monte bajo: donde el arbolado cierra (tipo «bosque»), claro y en grupos
j, i = np.nonzero(T[::12, ::12] == NOM.index('bosque'))
q = np.c_[X0 + (i * 12 + 6) * RES, Y1 - (j * 12 + 6) * RES]
q = q[rng.random(len(q)) < .045]
for x, y in q:
    for _ in range(int(rng.integers(1, 4))):
        a, b = x + rng.normal(0, 1.6), y + rng.normal(0, 1.6)
        if NOM[tipo(np.array([a]), np.array([b]))[0]] == 'bosque':
            n = 'mata_g' if rng.random() < .35 else 'mata_m'
            inst.setdefault(n, []).append([round(a, 2), round(b, 2), round(cota(a, b) - .04, 2), round(float(rng.uniform(0, 360)), 1), round(float(rng.uniform(.6, 1.15)), 3)])

# los de alrededor del parque (tools/suelo_lejos.py): solo paisaje, no van a especies.json
lejos = R / 'datos/arboles_lejos.json'
for n, a in (json.loads(lejos.read_text(encoding='utf-8')) if lejos.exists() else {}).items():
    inst.setdefault(n, []).extend(a)

mallas = {n: {'lods': 2 if n in ('mata_g', 'mata_m') else 3, 'colision': 'ninguna' if n.startswith('mata') else 'caja', 'sombra': True, 'distancia_max': 90 if n.startswith('mata') else 0, 'pantallas': [1.0, .3, .1]} for n in inst}
(AQUI / 'instancias.json').write_text(json.dumps({'mallas': mallas, 'instancias': inst}, ensure_ascii=False), encoding='utf-8')
(AQUI / 'especies.json').write_text(json.dumps(lista, ensure_ascii=False), encoding='utf-8')
(AQUI / 'ESTADO.txt').write_text('v1\n', encoding='utf-8')
u, k = np.unique(fam, return_counts=True)
print(len(P), 'árboles;', dict(zip(u.tolist(), k.tolist())), '; quitados', int(quita.sum()), {n: len(a) for n, a in inst.items()})
