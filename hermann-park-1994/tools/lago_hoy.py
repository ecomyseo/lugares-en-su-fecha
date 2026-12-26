"""python -X utf8 tools/lago_hoy.py : web/lago_hoy.json, el lago McGovern de hoy encima del de 1981 (motor-web/src/mandos/lago_hoy.js, tecla O).

El de hoy, de OpenStreetMap (ODbL): lago, laguna de las barcas e islas. El de 1981, de datos/lago_1995.json. Sirve para comparar, no como prueba de cómo era.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import geo  # noqa: E402
from cota import cota  # noqa: E402
import arboles_hoy  # noqa: E402

leer = lambda n: json.loads((R / n).read_text(encoding='utf-8'))
E = 4                                                   # píxeles por metro de las máscaras
X0, X1, Y0, Y1 = -330, 230, -680, -280
LAGO, LAGUNA = 1516138, 1431071329


def anillos(g):
    """Une los tramos de una relación en anillos cerrados."""
    g, sal = [list(map(tuple, q)) for q in g], []
    while g:
        a = g.pop()
        while a[0] != a[-1]:
            k = next((i for i, q in enumerate(g) if a[-1] in (q[0], q[-1])), None)
            assert k is not None, 'tramo suelto en el contorno del lago'
            q = g.pop(k)
            a += (q if q[0] == a[-1] else q[::-1])[1:]
        sal.append(np.array(a))
    return sal


def mascara(polis, menos=()):
    m = np.zeros(((Y1 - Y0) * E, (X1 - X0) * E), np.uint8)
    for c, v in ((polis, 255), (menos, 0)):
        for p in c:
            cv2.fillPoly(m, [np.round(np.c_[(p[:, 0] - X0) * E, (Y1 - p[:, 1]) * E]).astype(np.int32)], v)
    return m


def contornos(m, minimo=0):
    c, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return [np.c_[X0 + (q[:, 0, 0] + .5) / E, Y1 - (q[:, 0, 1] + .5) / E] for q in c if cv2.contourArea(q) > minimo * E * E]


def suave(P, paso):
    """Contorno sin los dientes del píxel, con un punto cada «paso» metros."""
    k = int(1.6 * E) | 1
    Q = np.c_[[np.convolve(np.r_[P[-k:, i], P[:, i], P[:k, i]], np.ones(k) / k, 'same')[k:-k] for i in (0, 1)]].T
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([Q, Q[:1]]), axis=0).T))]
    u = np.linspace(0, s[-1], max(8, int(s[-1] / paso)) + 1)[:-1]
    V = np.vstack([Q, Q[:1]])
    return np.c_[np.interp(u, s, V[:, 0]), np.interp(u, s, V[:, 1])]


def main():
    el = {(e['type'], e['id']): e for e in leer('datos/base/lago_osm_actual.json')['elements']}
    loc = lambda g: [tuple(geo.a_local(p['lat'], p['lon'])) for p in g]
    m = el['relation', LAGO]['members']
    fuera = anillos([loc(q['geometry']) for q in m if q['role'] == 'outer'])
    islas = anillos([loc(q['geometry']) for q in m if q['role'] == 'inner'])
    w = el['way', LAGUNA]
    N = {e['id']: e for e in el.values() if e['type'] == 'node'}
    fuera.append(np.array(loc(w['geometry'] if 'geometry' in w else [N[n] for n in w['nodes']])))
    hoy = mascara(fuera, islas)
    antes = mascara([np.array([geo.a_local(*c) for c in leer('datos/lago_1995.json')['elementos']['lago_mcgovern']['puntos']])])
    agua = float(leer('datos/suelo/aguas.json')['lago']['nivel'])

    def alto(P):
        z = np.asarray(cota(P[:, 0], P[:, 1]), float)
        i = np.clip(((Y1 - P[:, 1]) * E).astype(int), 0, antes.shape[0] - 1), np.clip(((P[:, 0] - X0) * E).astype(int), 0, antes.shape[1] - 1)
        return np.where(antes[i] > 0, np.maximum(z, agua), z)

    def tela(mask):
        """La zona vestida sobre el suelo: rejilla de 1 m con el borde llevado al contorno."""
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        C = [suave(c, .25) for c in contornos(mask, 12)]
        if not C:
            return {'p': [], 't': []}
        d = cv2.blur(mask, (E, E))[E // 2::E, E // 2::E] > 127                                      # celdas de 1 m
        j, i = np.nonzero(d)
        V, ind = np.unique(np.concatenate([np.c_[i + a, j + b] for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]), axis=0, return_inverse=True)
        q = ind.reshape(4, -1).T
        P = np.c_[X0 + V[:, 0], Y1 - V[:, 1]].astype(float)
        borde = np.zeros(len(V), int)
        np.add.at(borde, q.ravel(), 1)
        dist, k = cKDTree(np.vstack(C)).query(P)
        lleva = (borde < 4) & (dist < 1.1)
        P[lleva] = np.vstack(C)[k[lleva]]
        z = alto(P)
        T = np.vstack([q[:, [0, 2, 1]], q[:, [0, 3, 2]]])
        return {'p': np.round(np.c_[P, z], 2).ravel().tolist(), 't': T.ravel().tolist()}

    linea = []
    for c in contornos(hoy, 12):
        P = suave(c, 1.2)
        linea.append(np.round(np.c_[P, alto(P)], 2).tolist())
    m2 = lambda x: int(np.count_nonzero(x)) // E ** 2
    gana, pierde = cv2.bitwise_and(hoy, cv2.bitwise_not(antes)), cv2.bitwise_and(antes, cv2.bitwise_not(hoy))
    areas = {'antes': m2(antes), 'hoy': m2(hoy), 'gana': m2(gana), 'pierde': m2(pierde)}
    arboles = arboles_hoy.nuevos()
    ha = lambda v: f'{v / 10000:.1f}'.replace('.', ',')
    sal = {'fuente': 'OpenStreetMap (ODbL), consulta del 24/12/2026', 'm2': areas, 'linea': linea, 'gana': tela(gana), 'pierde': tela(pierde), 'arboles': arboles,
           'leyenda': [['#ff3fb4', f'Orilla del lago hoy ({ha(areas["hoy"])} ha; en 1981, {ha(areas["antes"])} ha)'],
                       ['#38c8ff', 'Hoy es agua; en 1981 era tierra'], ['#ff9a2e', 'Hoy es tierra; en 1981 era agua'],
                       ['#ff8fd0', f'Árboles rosados: identificados hoy, no estaban en 1981 ({len(arboles)})']]}
    f = R / 'web/lago_hoy.json'
    f.write_text(json.dumps(sal, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(areas, 'árboles nuevos', len(arboles), 'contornos', len(linea), 'triángulos', len(sal['gana']['t']) // 3, len(sal['pierde']['t']) // 3, f.stat().st_size // 1024, 'KB')
    # lámina de comprobación
    im = cv2.cvtColor(cv2.addWeighted(hoy, .5, antes, .3, 0), cv2.COLOR_GRAY2BGR)
    for P in linea:
        cv2.polylines(im, [np.array([((x - X0) * E, (Y1 - y) * E) for x, y, _ in P], np.int32)], True, (180, 63, 255), 3, cv2.LINE_AA)
    if len(sys.argv) > 1:
        cv2.imwrite(sys.argv[1], cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))


if __name__ == '__main__':
    main()
