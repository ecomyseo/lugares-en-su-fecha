"""Suelo, paso 2: mallas del terreno de Hermann Park a partir de datos/suelo/tipos.npz y altura.npz (sin Blender).

    python -X utf8 tools/suelo_malla.py      -> salida/suelo/*.glb, instancias.json, materiales.json, ESTADO.txt

Celdas de 200 m con tres niveles. Los contornos entre tipos se suavizan y se vuelven aristas de la triangulación, así que el lago y las sendas
salen con su curva y no con dientes. Las calzadas van 12 cm hundidas con su bordillo; el agua es una lámina aparte por vaso.
"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.spatial import Delaunay, cKDTree

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
import geo  # noqa: E402
from cota import cota  # noqa: E402
import suelo_1981  # noqa: E402
from kit import escribir_glb  # noqa: E402

SAL = R / 'salida/suelo'
CELDA = 200
D = np.load(R / 'datos/suelo/tipos.npz')
T, X0, Y1, RES = D['t'], float(D['x0']), float(D['y1']), float(D['res'])
NOM = [str(n) for n in D['nombres']]
K = {n: i for i, n in enumerate(NOM)}
HH, W = T.shape
X1, Y0 = X0 + W * RES, Y1 - HH * RES
HUNDE = .12
# tipo: (grupo de malla, ranura, metros por repetición)
DE = {'cesped': ('verde', 'suelo_cesped', 3.0), 'pradera': ('verde', 'suelo_pradera', 2.5), 'green': ('verde', 'suelo_green', 2.0), 'bosque': ('verde', 'suelo_bosque', 3.0), 'tierra': ('verde', 'suelo_tierra', 3.0),
      'arena': ('verde', 'suelo_arena', 2.5), 'senda': ('firme', 'suelo_hormigon_senda', 3.0), 'hormigon': ('firme', 'suelo_hormigon', 3.0), 'asfalto': ('firme', 'suelo_asfalto', 4.0), 'plaza': ('firme', 'suelo_hormigon', 3.0),
      'edificio': ('firme', 'suelo_hormigon', 3.0), 'agua': ('verde', 'suelo_tierra', 3.0), 'canal': ('firme', 'suelo_hormigon', 3.0)}
TINTE = {'cesped': (.46, .96, .43), 'pradera': (.47, .98, .45), 'green': (.43, .98, .45), 'bosque': (1, .97, .92), 'tierra': (1, .96, .9), 'arena': (1.0, .99, .95), 'senda': (.93, .90, .84), 'hormigon': (1, .985, .95),
         'asfalto': (1.05, 1.04, 1.02), 'plaza': (.96, .90, .84), 'edificio': (.9, .9, .9), 'agua': (.45, .43, .36), 'canal': (.92, .90, .85)}


def contornos(t, eps, suave):
    """Bordes entre tipos -> lista de cadenas (n, 2) en metros, suavizadas entre nudos (los nudos, donde se juntan tres tipos, no se mueven)."""
    h, w = t.shape
    w1 = w + 1
    i, j = np.nonzero(t[:, 1:] != t[:, :-1])
    k, l = np.nonzero(t[1:, :] != t[:-1, :])
    e0 = np.concatenate([i * w1 + j + 1, (k + 1) * w1 + l])
    e1 = np.concatenate([(i + 1) * w1 + j + 1, (k + 1) * w1 + l + 1])
    ady = {}
    for a, b in zip(e0.tolist(), e1.tolist()):
        ady.setdefault(a, []).append(b)
        ady.setdefault(b, []).append(a)
    visto, sal = set(), []

    def anda(ini, sig):
        ch = [ini, sig]
        visto.add((min(ini, sig), max(ini, sig)))
        while len(ady[ch[-1]]) == 2 and ch[-1] != ini:
            a0, a1 = ady[ch[-1]]
            s = a1 if a0 == ch[-2] else a0
            q = (min(ch[-1], s), max(ch[-1], s))
            if q in visto:
                break
            visto.add(q)
            ch.append(s)
        return ch
    for nudos in (True, False):
        for v, vs in ady.items():
            if nudos and len(vs) == 2:
                continue
            for s in vs:
                if (min(v, s), max(v, s)) not in visto:
                    c = np.asarray(anda(v, s))
                    p = np.c_[c % w1, c // w1].astype(float)
                    cerr = c[0] == c[-1]
                    if len(p) < 6:
                        if cerr:
                            continue
                        sal.append(p[[0, -1]])
                        continue
                    if cerr:
                        q = p[:-1]
                        if len(q) < 24:
                            continue
                        q = np.c_[gaussian_filter1d(q[:, 0], suave, mode='wrap'), gaussian_filter1d(q[:, 1], suave, mode='wrap')]
                        q = np.vstack([q, q[:1]])
                    else:
                        q = np.c_[gaussian_filter1d(p[:, 0], suave, mode='nearest'), gaussian_filter1d(p[:, 1], suave, mode='nearest')]
                        m = np.minimum(np.arange(len(p)), np.arange(len(p))[::-1]) / (2 * suave)
                        m = np.clip(m * 2 * suave / 3, 0, 1)[:, None]
                        q = p * (1 - m) + q * m
                    a = cv2.approxPolyDP(np.round(q * 64).astype(np.int32)[:, None], eps / RES * 64, False)[:, 0] / 64
                    sal.append(a)
    return [np.c_[X0 + c[:, 0] * RES, Y1 - c[:, 1] * RES] for c in sal]


def parte(c, paso):
    """Corta los lados largos."""
    out = [c[:1]]
    for a, b in zip(c[:-1], c[1:]):
        n = max(1, int(np.ceil(np.hypot(*(b - a)) / paso)))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.vstack(out)


def malla(nivel):
    T_ = time.time()
    eps, suave, paso, rej = [(.05, 5, 5, 6.0), (.25, 5, 14, 14.0), (.9, 6, 40, 34.0)][nivel]
    t = T
    if nivel == 2:                                      # de lejos, sin los detalles menudos
        t = cv2.medianBlur(T, 5)
    cad = [parte(c, paso) for c in contornos(t, eps, suave)]
    pts = np.vstack(cad)
    print('  contornos', len(cad), round(time.time() - T_, 1), flush=True)
    # rejilla de relleno, más tupida donde el terreno tiene forma
    gx, gy = np.meshgrid(np.arange(X0, X1 + .1, rej), np.arange(Y0, Y1 + .1, rej))
    g = np.c_[gx.ravel(), gy.ravel()]
    fx, fy = np.meshgrid(np.arange(X0, X1 + .1, rej / 2), np.arange(Y0, Y1 + .1, rej / 2))
    f = np.c_[fx.ravel(), fy.ravel()]
    e = rej / 2
    z = cota(f[:, 0], f[:, 1])
    curva = np.abs(cota(f[:, 0] + e, f[:, 1]) + cota(f[:, 0] - e, f[:, 1]) + cota(f[:, 0], f[:, 1] + e) + cota(f[:, 0], f[:, 1] - e) - 4 * z)
    f = f[curva > [.10, .22, .8][nivel]]
    marco = np.vstack([np.c_[np.arange(X0, X1 + .1, rej), np.full(int((X1 - X0) / rej + .1 / rej) + 1, y)] for y in (Y0, Y1)] + [np.c_[np.full(int((Y1 - Y0) / rej + .1 / rej) + 1, x), np.arange(Y0, Y1 + .1, rej)] for x in (X0, X1)]
                      + [[[X0, Y0], [X1, Y0], [X0, Y1], [X1, Y1]]])
    r = np.unique(np.round(np.vstack([g, f]), 3), axis=0)
    r = r[cKDTree(pts).query(r)[0] > rej * .3]
    s_ = suelo_1981.muestras_paseo()[:, :2]
    s_ = s_ if len(s_) else np.array([[0., -5000.]])             # sin losa de 1981 no hay nada que afinar
    gx_, gy_ = np.meshgrid(np.arange(s_[:, 0].min() - 2, s_[:, 0].max() + 2), np.arange(s_[:, 1].min() - 2, s_[:, 1].max() + 2))
    g_ = np.c_[gx_.ravel(), gy_.ravel()]
    g_ = g_[(cKDTree(s_).query(g_)[0] < 2.0) & (cKDTree(pts).query(g_)[0] > .3)]
    P = np.unique(np.round(np.vstack([pts, r, marco, g_]), 3), axis=0)
    # que cada lado de contorno sea arista: si no, se le mete el punto medio y se repite
    print('  puntos', len(pts), len(r), len(P), flush=True)
    for v in range(5):
        tri = Delaunay(P)
        print('  vuelta', v, len(P), round(time.time() - T_, 1), flush=True)
        s = tri.simplices
        ar = np.vstack([s[:, [0, 1]], s[:, [1, 2]], s[:, [2, 0]]])
        ar.sort(1)
        claves = np.unique(ar[:, 0].astype(np.int64) * len(P) + ar[:, 1])
        arb = cKDTree(P)
        falta, nc = [], []
        for c in cad:
            i = arb.query(np.round(c, 3))[1]
            a, b = np.minimum(i[:-1], i[1:]), np.maximum(i[:-1], i[1:])
            k_ = a.astype(np.int64) * len(P) + b
            mal = (a != b) & (claves[np.minimum(np.searchsorted(claves, k_), len(claves) - 1)] != k_)
            if mal.any():
                m = (c[:-1] + c[1:]) / 2
                falta.append(m[mal])
                j = np.nonzero(mal)[0]
                c = np.insert(c, j + 1, m[mal], axis=0)
            nc.append(c)
        cad = nc
        if not falta:
            break
        P = np.unique(np.round(np.vstack([P] + falta), 3), axis=0)
    tri = Delaunay(P)
    s = tri.simplices
    u, w = P[s[:, 1]] - P[s[:, 0]], P[s[:, 2]] - P[s[:, 0]]
    cr = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
    s = np.where((cr < 0)[:, None], s[:, [0, 2, 1]], s)[np.abs(cr) > 1e-4]
    c = P[s].mean(1)
    tipo = t[np.clip(((Y1 - c[:, 1]) / RES).astype(int), 0, HH - 1), np.clip(((c[:, 0] - X0) / RES).astype(int), 0, W - 1)]
    return P, s, tipo, len(falta)


def ruido(x, y, semilla, metros):
    g = np.random.default_rng(semilla).random((64, 64), np.float32)
    g = cv2.GaussianBlur(np.tile(g, (3, 3)), (0, 0), 1.0)[64:128, 64:128]
    g = (g - g.mean()) / g.std()
    u = np.mod(x / metros, 64).astype(np.float32)
    v = np.mod(y / metros, 64).astype(np.float32)
    g = np.pad(g, ((0, 1), (0, 1)), mode='wrap')
    return map_coordinates(g, [v, u], order=1)


def main():
    global SAL
    t0 = time.time()
    (SAL / 'tex').mkdir(parents=True, exist_ok=True)
    final, SAL = SAL, Path(tempfile.mkdtemp(prefix='suelo_'))
    (SAL / 'tex').mkdir()
    mallas, inst = {}, {}
    asf = K['asfalto']
    # el lago y el estanque largo llevan muro: ahí el fondo cae a plomo tras el paramento, sin cuña de tierra asomando
    con_muro = []
    coron = None
    f_ = R / 'salida/lago/orilla.json'
    if f_.exists():
        o_ = json.loads(f_.read_text(encoding='utf-8'))
        pts_ = []
        for q_ in (o_['contorno_lago'], o_['contorno_estanque_largo']):
            q_ = np.asarray(q_ + q_[:1], float)
            for u_ in np.linspace(0, 1, 6)[:-1]:
                pts_.append(q_[:-1] * (1 - u_) + q_[1:] * u_)
        pts_ = np.vstack(pts_)
        coron = (cKDTree(pts_[:, :2]), pts_[:, 2] - .03)
    lago_ = json.loads((R / 'datos/lago_1995.json').read_text(encoding='utf-8'))['elementos']
    for n_, a_ in json.loads((R / 'datos/suelo/aguas.json').read_text(encoding='utf-8')).items():
        if n_ in ('lago', 'largo'):
            con_muro.append((np.array([geo.a_local(*q_) for q_ in lago_[a_['poligono']]['puntos']], np.float32), a_['nivel']))
    for nivel in range(3):
        P, s, tipo, falta = malla(nivel)
        z = cota(P[:, 0], P[:, 1])
        dx = .5
        N = np.c_[cota(P[:, 0] - dx, P[:, 1]) - cota(P[:, 0] + dx, P[:, 1]), cota(P[:, 0], P[:, 1] - dx) - cota(P[:, 0], P[:, 1] + dx), np.full(len(P), 2 * dx)]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        # manchas suaves de color, iguales en los tres niveles
        man = 1 + .045 * ruido(P[:, 0], P[:, 1], 1, 9) + .05 * ruido(P[:, 0], P[:, 1], 2, 31)
        amar = .5 + .5 * np.clip(ruido(P[:, 0], P[:, 1], 3, 22) * .6, -1, 1)
        celda = (np.floor((P[s].mean(1)[:, 0] - X0) / CELDA)).astype(int) * 100 + (np.floor((P[s].mean(1)[:, 1] - Y0) / CELDA)).astype(int)
        # bordillo: aristas entre calzada y lo demás
        ar = np.vstack([s[:, [0, 1]], s[:, [1, 2]], s[:, [2, 0]]])
        de = np.tile(np.arange(len(s)), 3)
        o = np.sort(ar, 1)
        cl = o[:, 0].astype(np.int64) * len(P) + o[:, 1]
        orden = np.argsort(cl, kind='stable')
        ig = np.nonzero(cl[orden][1:] == cl[orden][:-1])[0]
        a_, b_ = orden[ig], orden[ig + 1]
        pares = np.r_[np.c_[a_, b_], np.c_[b_, a_]]
        # faldón: el lado que da a otra losa baja a plomo, que entre dos losas de distinto detalle se abría una rendija
        borde = np.zeros(len(ar), bool)
        borde[pares[celda[de[pares[:, 0]]] != celda[de[pares[:, 1]]], 0]] = True
        borde = borde.reshape(3, -1).T
        # lo mismo en la orilla: el fondo se hunde bajo la lámina y, donde el muro no tapa el escalón, se veía el cielo
        orilla = np.zeros(len(ar), bool)
        orilla[pares[(tipo[de[pares[:, 0]]] != K['agua']) & (tipo[de[pares[:, 1]]] == K['agua']), 0]] = True
        orilla = orilla.reshape(3, -1).T
        borde |= orilla
        esc = pares[(tipo[de[pares[:, 0]]] == asf) & (tipo[de[pares[:, 1]]] != asf)]
        total = 0
        for c in np.unique(celda):
            cual = np.nonzero(celda == c)[0]
            cx, cy = X0 + (c // 100 + .5) * CELDA, Y0 + (c % 100 + .5) * CELDA
            grupos = {}
            for k in np.unique(tipo[cual]):
                n = NOM[k]
                gr, slot, m = DE[n]
                de_k = cual[tipo[cual] == k]
                q = s[de_k]
                V = np.c_[P[q.ravel()], z[q.ravel()] - (HUNDE if k == asf else 0)]
                if n != 'agua' and coron is not None:          # la hierba llega a ras de la coronación del muro, sin caer hacia el fondo
                    d_, i_ = coron[0].query(V[:, :2])
                    V[:, 2] = np.where(d_ < .3, coron[1][i_], np.where(d_ < 1.0, np.maximum(V[:, 2], coron[1][i_]), V[:, 2]))
                V[:, 2] = suelo_1981.rebaja_paseo(V[:, :2], V[:, 2], 1.2)
                if n == 'agua':
                    centro = V.reshape(-1, 3, 3).mean(1)
                    for con_, niv_ in con_muro:
                        en_ = np.repeat([cv2.pointPolygonTest(con_, (float(c_[0]), float(c_[1])), False) >= 0 for c_ in centro], 3)
                        V[en_, 2] = np.minimum(V[en_, 2], niv_ - .55)
                col = np.asarray(TINTE[n])[None] * man[q.ravel()][:, None]
                if n in ('cesped', 'pradera'):                 # octubre en Houston: verde, con calvas pajizas
                    col = col * (1 - .20 * amar[q.ravel()][:, None] * np.array([-.45, .02, .30]))
                uv = V[:, :2] / m
                uv = uv - np.floor(uv.min(0))
                Nq, col = N[q.ravel()], np.clip(col, 0, 1)
                ft, fl = np.nonzero(borde[de_k])
                if len(ft):
                    ia, ib = ft * 3 + fl, ft * 3 + (fl + 1) % 3
                    idx = np.stack([ia, ia, ib, ia, ib, ib], 1).ravel()
                    baja = np.tile([0, 1, 1, 0, 1, 0], len(ft)) * np.repeat(np.where(orilla[de_k][ft, fl], 1.5, [.3, .5, 1.5][nivel]), 6)
                    V, Nq, uv, col = np.vstack([V, V[idx] - baja[:, None] * [0, 0, 1]]), np.vstack([Nq, Nq[idx]]), np.vstack([uv, uv[idx]]), np.vstack([col, col[idx]])
                grupos.setdefault(gr, {}).setdefault(slot, []).append((V - [cx, cy, 0], Nq, uv, col))
            e = esc[celda[de[esc[:, 0]]] == c]
            if len(e) and nivel < 2:
                a, b = P[ar[e[:, 0], 0]], P[ar[e[:, 0], 1]]        # la calzada queda a la izquierda de a->b
                za, zb = z[ar[e[:, 0], 0]], z[ar[e[:, 0], 1]]
                n2 = np.c_[-(b - a)[:, 1], (b - a)[:, 0]]
                L_ = np.maximum(np.hypot(*n2.T), 1e-6)
                n2 = n2 / L_[:, None]
                an = .15
                A0, B0 = np.c_[a, za - HUNDE - .02], np.c_[b, zb - HUNDE - .02]
                A1, B1 = np.c_[a, za + .012], np.c_[b, zb + .012]
                A2, B2 = np.c_[a - n2 * an, za + .012], np.c_[b - n2 * an, zb + .012]
                cara = np.stack([B0, A0, A1, B0, A1, B1], 1)
                tapa = np.stack([B1, A1, A2, B1, A2, B2], 1)
                VV = np.concatenate([cara, tapa]).reshape(-1, 3)
                NN = np.concatenate([np.repeat(np.c_[n2, np.zeros(len(n2))], 6, 0), np.tile([0., 0, 1], (len(n2) * 6, 1))])
                lar = np.stack([np.where(np.arange(6)[None] % 1 == 0, 0, 0)] * 1)
                uv = np.c_[(VV[:, 0] + VV[:, 1]) / 1.3, (VV[:, 2] + (VV[:, 0] - VV[:, 1]) * .15) / 1.3]
                grupos.setdefault('firme', {}).setdefault('suelo_hormigon', []).append((VV - [cx, cy, 0], NN, uv - np.floor(uv.min(0)), np.full((len(VV), 3), .86)))
            for gr, pr in grupos.items():
                nom = f'suelo_{gr}_{c // 100:02d}_{c % 100:02d}'
                pr = {k_: tuple(np.concatenate([w_[i] for w_ in v_]) for i in range(4)) for k_, v_ in pr.items()}
                total += sum(len(v_[0]) // 3 for v_ in pr.values())
                escribir_glb(SAL / (nom + ('' if nivel == 0 else f'_lod{nivel}') + '.glb'), pr)
                mallas.setdefault(nom, {'lods': 3, 'colision': 'compleja', 'sombra': False, 'distancia_max': 0, 'pantallas': [1.0, .25, .08]})
                inst[nom] = [[round(cx, 3), round(cy, 3), 0.0, 0.0, 1.0]]
        print(f'nivel {nivel}: {len(P)} puntos, {total} triángulos, lados sin arista {falta}, {time.time() - t0:.0f} s', flush=True)
    for n in list(mallas):                                  # niveles que no salieron (celda sin ese grupo de lejos)
        for q in ('_lod1', '_lod2'):
            if not (SAL / f'{n}{q}.glb').exists():
                shutil.copy(SAL / f'{n}.glb', SAL / f'{n}{q}.glb')

    # ---- agua: una lámina por vaso con el contorno exacto
    from kit import triangular
    lago = json.loads((R / 'datos/lago_1995.json').read_text(encoding='utf-8'))['elementos']
    aguas = json.loads((R / 'datos/suelo/aguas.json').read_text(encoding='utf-8'))
    byu = json.loads((R / 'datos/suelo/bayou.json').read_text(encoding='utf-8'))

    def lamina(nom, p, tr, nivel):
        cx, cy = p.mean(0)
        V = np.c_[p - [cx, cy], np.full(len(p), nivel)][tr.ravel()]
        pr = {'suelo_agua': (V, np.tile([0., 0, 1], (len(V), 1)), V[:, :2] / 4, np.ones((len(V), 3)))}
        for q in ('', '_lod1', '_lod2'):
            escribir_glb(SAL / f'{nom}{q}.glb', pr)
        mallas[nom] = {'lods': 3, 'colision': 'ninguna', 'sombra': False, 'distancia_max': 0, 'pantallas': [1.0, .25, .08]}
        inst[nom] = [[round(float(cx), 3), round(float(cy), 3), 0.0, 0.0, 1.0]]
    for n, a in aguas.items():
        if isinstance(a, dict) and a.get('poligono') and n not in suelo_1981.FUERA_AGUAS:
            p = np.array([geo.a_local(*q) for q in lago[a['poligono']]['puntos']])
            if geo.area(p) < 0:
                p = p[::-1]
            if np.allclose(p[0], p[-1]):
                p = p[:-1]
            lamina(f'suelo_agua_{n}', p, np.asarray(triangular(p)), a['nivel'])
    for n_, a in suelo_1981.AGUAS_1981.items():
        p = np.array(a['puntos'], float)
        p = p[::-1] if geo.area(p) < 0 else p
        lamina(f'suelo_agua_{n_}', p, np.asarray(triangular(p)), a['nivel'])
    f = R / 'salida/zoo/caminos.json'
    if f.exists():
        c = json.loads(f.read_text(encoding='utf-8'))
        for i, e in enumerate(x for x in (c if isinstance(c, list) else c['poligonos']) if x['tipo'] == 'agua'):
            p = np.asarray(e['poligono'], float)
            p = p[::-1] if geo.area(p) < 0 else p
            p = p[:-1] if np.allclose(p[0], p[-1]) else p
            zz = float(np.min(cota(p[:, 0], p[:, 1]))) - .12
            lamina(f'suelo_agua_zoo_{i}', p, np.asarray(triangular(p)), zz)
    q = np.asarray(byu['eje'])
    q = q[(q[:, 0] > X0 - 60) & (q[:, 0] < X1 + 60) & (q[:, 1] > Y0 - 60)]
    g = np.gradient(q, axis=0)
    n = np.c_[-g[:, 1], g[:, 0]] / np.hypot(*g.T)[:, None] * (byu['media_anchura'] + .3)
    p = np.vstack([q + n, q - n])
    k = len(q)
    i = np.arange(k - 1)
    lamina('suelo_agua_bayou', p, np.vstack([np.c_[i + k, i + k + 1, i], np.c_[i + k + 1, i + 1, i]]), byu['nivel'])

    # ---- fichas: las del suelo de Central Park, con sus texturas CC0
    cp = Path('D:/dev/central-park-1981/salida/suelo')
    m0 = json.loads((cp / 'materiales.json').read_text(encoding='utf-8'))
    mt = {k_: dict(m0[k_]) for k_ in ('suelo_cesped', 'suelo_pradera', 'suelo_tierra', 'suelo_bosque', 'suelo_asfalto', 'suelo_hormigon', 'suelo_arena')}
    mt['suelo_green'] = dict(m0['suelo_pradera'], macro=.25, me=.1)
    mt['suelo_hormigon_senda'] = dict(m0['suelo_hormigon'], grietas=.6, hojas=.6)
    mt['suelo_agua'] = {'tipo': 'agua', 'color': [.010, .046, .092]}            # azul: ortofoto de 1995 y vídeo de 1989
    for v in mt.values():                                   # octubre en Houston: apenas hay hoja caída
        if 'hojas' in v:
            v['hojas'] = round(v['hojas'] * .3, 2)
        for c in ('a', 'b'):
            if c in v:
                for x in ('', '_n', '_r'):
                    o_ = cp / f'tex/{v[c]}{x}.png'
                    if o_.exists() and not (SAL / 'tex' / o_.name).exists():
                        shutil.copy(o_, SAL / 'tex' / o_.name)
    (SAL / 'materiales.json').write_text(json.dumps(mt, ensure_ascii=False, indent=1), encoding='utf-8')
    (SAL / 'instancias.json').write_text(json.dumps({'mallas': mallas, 'instancias': inst}, ensure_ascii=False, indent=1), encoding='utf-8')
    (SAL / 'ESTADO.txt').write_text('v1\n', encoding='utf-8')
    nuevas = {f.name for f in SAL.glob('*.glb')}
    for f in [*SAL.glob('*.glb'), *SAL.glob('*.json'), *SAL.glob('*.txt'), *SAL.glob('tex/*')]:
        shutil.move(str(f), str(final / f.relative_to(SAL)))
    for f in final.glob('*.glb'):
        if f.name not in nuevas:
            f.unlink()
    shutil.rmtree(SAL, ignore_errors=True)
    print(len(mallas), 'mallas', sum(f.stat().st_size for f in final.glob('*.glb')) // 2**20, 'MB', f'{time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
