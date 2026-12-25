"""Cota del suelo de Hermann Park en metros (NAVD88), la misma para todas las piezas.

    from cota import cota, agua
    cota(x, y)          suelo andable (números o matrices); dentro del agua, el fondo
    agua('lago')        nivel de la lámina: lago, largo, golf_norte, golf_central, golf_sur, jardin, bayou

Sale de datos/suelo/altura.npz, que escribe tools/suelo_plano.py; mientras no exista, del lidar de 2001 alisado.
Línea de órdenes:  python -X utf8 tools/cota.py x y [x y ...]
"""
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[1]
_c = {}


def _cargar():
    if _c:
        return _c
    f = R / 'datos/suelo/altura.npz'
    if f.exists():
        d = np.load(f)
        _c.update(z=d['z'].astype(np.float32), x0=float(d['x0']), y1=float(d['y1']), res=float(d['res']))
    else:
        import cv2
        z = cv2.imread(str(R / 'datos/base/terreno.tif'), cv2.IMREAD_UNCHANGED)
        _c.update(z=cv2.GaussianBlur(z, (0, 0), 1.5), x0=-1068.0, y1=600.0, res=1.0)
    return _c


def cota(x, y):
    c = _cargar()
    z = c['z']
    x, y = np.asarray(x, float), np.asarray(y, float)
    a = np.clip((x - c['x0']) / c['res'] - .5, 0, z.shape[1] - 1.001)
    b = np.clip((c['y1'] - y) / c['res'] - .5, 0, z.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    u, v = a - i, b - j
    r = (z[j, i] * (1 - u) + z[j, i + 1] * u) * (1 - v) + (z[j + 1, i] * (1 - u) + z[j + 1, i + 1] * u) * v
    return float(r) if r.ndim == 0 else r


def agua(nombre):
    return json.loads((R / 'datos/suelo/aguas.json').read_text(encoding='utf-8'))[nombre]['nivel']


if __name__ == '__main__':
    n = list(map(float, sys.argv[1:]))
    for x, y in zip(n[::2], n[1::2]):
        print(x, y, round(cota(x, y), 2))
