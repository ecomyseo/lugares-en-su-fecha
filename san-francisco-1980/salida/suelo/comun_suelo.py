"""Geometría común de la pieza «suelo», en coordenadas de calle (s, t)."""
import json
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
sys.path.append("D:/dev/san-francisco-1980/salida/suelo/_lib")
import geo  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box  # noqa: E402
from shapely.ops import polygonize, unary_union  # noqa: E402

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
BANDA = box(-140, -104, 800, 108)


def st(a):
    s, t = geo.a_calle(a[:, 0], a[:, 1])
    return np.column_stack([s, t])


def polis(capa, filtro=None):
    out = []
    for p, g in geo.capa(capa):
        if filtro and not filtro(p):
            continue
        for poli in geo.anillos(g):
            a = st(poli[0])
            if a[:, 0].max() < -160 or a[:, 0].min() > 820 or a[:, 1].max() < -125 or a[:, 1].min() > 130:
                continue
            q = Polygon(a, [st(h) for h in poli[1:]]).buffer(0)
            if not q.is_empty:
                out.append((p, q))
    return out


@lru_cache(1)
def manzanas():
    """Polígonos encerrados por los bordillos (cada manzana con sus aceras)."""
    lins = []
    for p, g in geo.capa("bordillos"):
        for l in geo.lineas(g):
            a = st(l)
            if a[:, 0].max() < -220 or a[:, 0].min() > 880 or np.abs(a[:, 1]).min() > 190:
                continue
            lins.append(a)
    for l in lins:
        if np.hypot(*(l[0] - l[-1])) < 4.5 or (len(l) > 250 and np.hypot(*(l[0] - l[-1])) < 70):
            l[-1] = l[0]
    # se cierran los extremos sueltos que casi se tocan
    ext = np.array([l[i] for l in lins for i in (0, -1)])
    for i in range(len(ext)):
        d = np.hypot(*(ext - ext[i]).T)
        for j in np.where(d < 1.5)[0]:
            ext[j] = ext[i]
    for k, l in enumerate(lins):
        l[0], l[-1] = ext[2 * k], ext[2 * k + 1]
    red = unary_union([LineString(l) for l in lins])
    ed = unary_union([q for _, q in polis("edificios")])
    pa = unary_union([q for _, q in polis("parcelas")])
    out = []
    for q in polygonize(red):
        if q.area > 30 and q.intersection(pa).area > .3 * q.area:
            out.append(q)
    return unary_union(out), ed, pa
