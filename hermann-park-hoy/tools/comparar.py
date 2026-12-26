"""Suelo del juego (con edificios, árboles y mobiliario) al lado de la ortofoto de 1995, con la misma rejilla.

    python -X utf8 tools/comparar.py x0 x1 y0 y1 salida.png [px por metro] [paso de rejilla]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
from lamina import base  # noqa: E402

COL = dict(cesped=(60, 120, 60), pradera=(80, 150, 80), bosque=(40, 70, 90), asfalto=(110, 110, 110), hormigon=(220, 220, 220), senda=(170, 200, 220), tierra=(80, 120, 170), agua=(160, 90, 30),
           canal=(200, 160, 120), edificio=(200, 60, 200), plaza=(190, 190, 240), green=(60, 230, 60), arena=(150, 230, 240))


def main():
    x0, x1, y0, y1 = (int(float(v)) for v in sys.argv[1:5])
    e = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    paso = int(sys.argv[7]) if len(sys.argv) > 7 else 20
    d = np.load(R / 'datos/suelo/tipos.npz')
    n = [str(x) for x in d['nombres']]
    t, r = d['t'], 1 / float(d['res'])
    X0, Y1 = float(d['x0']), float(d['y1'])
    k = t[max(0, int((Y1 - y1) * r)):int((Y1 - y0) * r), max(0, int((x0 - X0) * r)):int((x1 - X0) * r)]
    pal = np.array([COL[x] for x in n], np.uint8)
    b = cv2.resize(pal[k], ((x1 - x0) * e, (y1 - y0) * e), interpolation=cv2.INTER_NEAREST)
    P = lambda q: np.round(np.c_[(np.asarray(q, float)[:, 0] - x0) * e, (y1 - np.asarray(q, float)[:, 1]) * e]).astype(np.int32)
    ed = json.loads((R / 'salida/entorno/edificios.json').read_text(encoding='utf-8'))
    for h in ed['nombrados'] + ed['resto']:
        cv2.fillPoly(b, [P(h['p'])], (170, 90, 170))
    capa = b.copy()
    for a in json.loads((R / 'salida/arboles/especies.json').read_text(encoding='utf-8')):
        if x0 < a['x'] < x1 and y0 < a['y'] < y1:
            cv2.circle(capa, tuple(int(v) for v in P([(a['x'], a['y'])])[0]), int(a['alto_m'] * .28 * e), (30, 90, 20), -1)
    b = cv2.addWeighted(b, .72, capa, .28, 0)
    a = cv2.convertScaleAbs(base(x0, x1, y0, y1, e), alpha=1.25)
    for im in (b, a):
        for x in range(-(-x0 // paso) * paso, x1, paso):
            cv2.line(im, ((x - x0) * e, 0), ((x - x0) * e, im.shape[0]), (0, 200, 255), 1)
            cv2.putText(im, str(x), ((x - x0) * e + 2, 12), 0, .4, (255, 255, 255), 1)
        for y in range(-(-y0 // paso) * paso, y1, paso):
            cv2.line(im, (0, (y1 - y) * e), (im.shape[1], (y1 - y) * e), (0, 200, 255), 1)
            cv2.putText(im, str(y), (2, (y1 - y) * e - 2), 0, .4, (255, 255, 255), 1)
    cv2.imwrite(sys.argv[5], np.hstack([b, np.zeros((b.shape[0], 6, 3), np.uint8), a]))


main()
