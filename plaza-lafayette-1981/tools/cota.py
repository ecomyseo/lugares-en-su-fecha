"""Cota del suelo de Lafayette Square, en metros relativos a la base de la estatua de Clay.

    from cota import cota
    z = cota(x, y)          # números o matrices (x este, y norte, metros de tools/geo.py)

La calzada va BORDILLO metros por debajo de las aceras (según datos/suelo/tipos.npz).
Sale de datos/suelo/cota.npz (modelo del terreno USGS 3DEP a 1 m, escribe tools/terreno.py). Fuera de ±600 m repite el borde.
"""
from pathlib import Path

import numpy as np

_D = np.load(Path(__file__).resolve().parents[1] / 'datos' / 'suelo' / 'cota.npz')
_Z, _X0, _Y1, _R = _D['z'], float(_D['x0']), float(_D['y1']), float(_D['res'])

BORDILLO = 0.12
_F = Path(__file__).resolve().parents[1] / 'datos' / 'suelo' / 'tipos.npz'
_T = np.load(_F) if _F.exists() else None
if _T is not None:
    _BAJA = np.isin(_T['t'], [list(_T['nombres']).index(n) for n in ('asfalto', 'via')])


def llano(x, y):
    """Interpolación bilineal entre los centros de celda (fila 0 al norte)."""
    escalar = np.isscalar(x) and np.isscalar(y)
    u = np.clip((np.asarray(x, float) - _X0) / _R - .5, 0, _Z.shape[1] - 1.001)
    v = np.clip((_Y1 - np.asarray(y, float)) / _R - .5, 0, _Z.shape[0] - 1.001)
    j, i = u.astype(int), v.astype(int)
    a, b = u - j, v - i
    z = ((_Z[i, j] * (1 - a) + _Z[i, j + 1] * a) * (1 - b) + (_Z[i + 1, j] * (1 - a) + _Z[i + 1, j + 1] * a) * b)
    return float(z) if escalar else z


def calzada(x, y):
    """True donde el punto cae en la calzada."""
    if _T is None:
        return np.zeros(np.shape(x), bool)
    j = ((np.asarray(x, float) - _T['x0']) / _T['res']).astype(int)
    i = ((_T['y1'] - np.asarray(y, float)) / _T['res']).astype(int)
    dentro = (i >= 0) & (j >= 0) & (i < _BAJA.shape[0]) & (j < _BAJA.shape[1])
    return dentro & _BAJA[np.clip(i, 0, _BAJA.shape[0] - 1), np.clip(j, 0, _BAJA.shape[1] - 1)]


def cota(x, y):
    z = llano(x, y) - BORDILLO * calzada(x, y)
    return float(z) if np.isscalar(x) and np.isscalar(y) else z


if __name__ == '__main__':
    for p in ((0, 0), (80, 0), (0, 80), (-80, 0), (0, -80), (300, 300)):
        print(p, round(cota(*p), 3))
