"""Cota del suelo del North End en metros (NAVD88), la misma para todas las piezas.

    from cota import cota, agua
    cota(x, y)          suelo andable (números o matrices); en el agua, el fondo (-4)
    agua('puerto')      nivel de la lámina del puerto

Sale de datos/suelo/altura.npz, que escribe tools/suelo_plano.py. Línea de órdenes:  python -X utf8 tools/cota.py x y [x y ...]
"""
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[1]
_c = {}


def _cargar():
    if not _c:
        d = np.load(R / 'datos/suelo/altura.npz')
        _c.update(z=d['z'].astype(np.float32), x0=float(d['x0']), y1=float(d['y1']), res=float(d['res']))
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


def agua(nombre='puerto'):
    return json.loads((R / 'datos/suelo/aguas.json').read_text(encoding='utf-8'))[nombre]['nivel']


if __name__ == '__main__':
    n = list(map(float, sys.argv[1:]))
    for x, y in zip(n[::2], n[1::2]):
        print(x, y, round(cota(x, y), 2))
