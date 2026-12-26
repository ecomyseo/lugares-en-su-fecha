"""Lámina de comprobación: la ortofoto de 1995 con lo que se quiera encima.

    python -X utf8 tools/lamina.py x0 x1 y0 y1 salida.png [px por metro] [capas]

capas: letras de i (inventario), l (lago de 1995), t (tren), o (OSM de hoy), a (árboles), s (suelo construido).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import geo

R = Path(__file__).resolve().parents[1]


def leer(n):
    return json.loads((R / 'datos' / n).read_text(encoding='utf-8'))


def base(x0, x1, y0, y1, e, nombre='orto_1995.png'):
    im = cv2.imread(str(R / 'datos/base' / nombre))
    M = np.float32([[1 / e, 0, x0 + 1068 - .5 + .5 / e], [0, 1 / e, 600 - y1 - .5 + .5 / e]])
    return cv2.warpAffine(im, M, (int((x1 - x0) * e), int((y1 - y0) * e)), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)


COL = {'calle': (0, 255, 255), 'camino': (0, 200, 255), 'edificio': (255, 0, 255), 'via_tren': (0, 0, 255), 'recinto_animal': (255, 160, 0),
       'bunker': (255, 255, 255), 'green': (0, 255, 0), 'aparcamiento': (255, 255, 0), 'acequia': (255, 100, 0)}


def main():
    x0, x1, y0, y1 = map(float, sys.argv[1:5])
    e = float(sys.argv[6]) if len(sys.argv) > 6 else 2
    capas = sys.argv[7] if len(sys.argv) > 7 else 'il'
    im = base(x0, x1, y0, y1, e)

    def P(q):
        q = np.asarray(q, float)[:, :2]
        return np.round(np.c_[(q[:, 0] - x0) * e, (y1 - q[:, 1]) * e] * 8).astype(np.int32)

    def traza(q, c, cerr, g=1):
        cv2.polylines(im, [P(q)], cerr, c, g, cv2.LINE_AA, 3)

    def rotulo(x, y, t):
        if x0 < x < x1 and y0 < y < y1:
            cv2.putText(im, t, (int((x - x0) * e), int((y1 - y) * e)), 0, .4, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(im, t, (int((x - x0) * e), int((y1 - y) * e)), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)

    if 'o' in capas:
        for d in leer('base/vectores_hoy_local.json')['elementos']:
            q = d.get('puntos') or d.get('xy') or d.get('local')
            if q and len(q) > 1 and d.get('capa') == 'highway':
                traza(q, (0, 255, 255), False)
    if 'i' in capas:
        for d in leer('inventario.json')['elementos']:
            c = COL.get(d['tipo'], (120, 120, 255))
            for k, cerr in (('poligono_local', True), ('linea_local', False)):
                if d.get(k):
                    traza(d[k], c, cerr)
            if d.get('x') is not None and d['tipo'] not in ('calle', 'bunker', 'camino', 'via_tren'):
                rotulo(d['x'], d['y'], d['id'][:26])
    if 'l' in capas:
        for k, d in leer('lago_1995.json')['elementos'].items():
            traza([geo.a_local(*p) for p in d['puntos']], (255, 120, 0), d.get('cerrado', False))
    if 't' in capas:
        for d in leer('tren_1994.json')['tramos']:
            traza(d['xy'], (0, 0, 255), False, 2)
    if 'a' in capas:
        d = leer('arboles_1995.json')
        for a in d['arboles'] if isinstance(d, dict) else d:
            cv2.circle(im, (int((a[0] - x0) * e), int((y1 - a[1]) * e)), max(1, int(a[3] * e)), (0, 255, 0), 1, cv2.LINE_AA)
    if 'c' in capas:
        d = leer('suelo/calco_1995.json')
        for l in d['lineas']:
            q = np.asarray(l['puntos'])
            n = np.gradient(q, axis=0)
            n = np.c_[-n[:, 1], n[:, 0]] / np.maximum(np.hypot(*n.T), 1e-6)[:, None] * l['ancho'] / 2
            for g in (n, -n):
                traza(q + g, {'asfalto': (0, 255, 255), 'hormigon': (255, 255, 255), 'senda': (0, 160, 255), 'tierra': (80, 120, 200)}[l['clase']], False)
        for z in d['zonas']:
            traza(z['poligono'], (255, 0, 255), True)
    paso = 50
    for x in np.arange(np.ceil(x0 / paso) * paso, x1, paso):
        cv2.line(im, (int((x - x0) * e), 0), (int((x - x0) * e), 8), (255, 255, 255), 2)
        cv2.putText(im, f'{x:.0f}', (int((x - x0) * e) + 2, 18), 0, .4, (255, 255, 255), 1)
    for y in np.arange(np.ceil(y0 / paso) * paso, y1, paso):
        cv2.line(im, (0, int((y1 - y) * e)), (8, int((y1 - y) * e)), (255, 255, 255), 2)
        cv2.putText(im, f'{y:.0f}', (10, int((y1 - y) * e) + 4), 0, .4, (255, 255, 255), 1)
    cv2.imwrite(sys.argv[5], im)
    print(im.shape)


if __name__ == '__main__':
    main()
