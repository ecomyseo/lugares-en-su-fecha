"""Geometría común de las calles para mobiliario, vehiculos y calle_1981: dónde hay calzada, acera, casas y cruces."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely import prepared
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

R = Path("D:/dev/boston-1981")
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
import geo  # noqa: E402
from cota import cota  # noqa: E402
from edificios import BARRIO  # noqa: E402
sys.path.insert(0, str(R / "salida/calle_1981"))
from suelo_real import PEATON, RODADA, suelo  # noqa: E402

SAL = R / "salida"
VISTAS = ((-60.0, -56.6), (0.0, -77.4))     # huecos sin coches en Commercial, para ver el campo y el barco
HUNDE = .12                                            # la calzada va 12 cm por debajo de la acera (tools/suelo_malla.py)
ZONA = BARRIO.buffer(8)


def lee(f):
    return json.loads(Path(f).read_text(encoding="utf-8"))


def _une(capa):
    return unary_union([Polygon(p[0], p[1:]).buffer(0) for p in capa])


_c = lee(R / "datos/suelo/capas.json")
VIA = _une(_c["calzada"] + _c["adoquin"])              # donde ruedan los coches
ACERA = _une(_c["acera"] + _c["ladrillo"])
_via, _acera = prepared.prep(VIA), prepared.prep(ACERA)

E = lee(R / "datos/edificios.json")
E = [e for e in E if e.get("existia_1981") is not False]
CASAS = [Polygon(e["p"]).buffer(0) for e in E]
_casas = STRtree(CASAS)

OSM = lee(R / "datos/base/osm_hoy.json")["elements"]


def loc(v):
    return tuple(float(t) for t in geo.a_local(v["lat"], v["lon"]))


def nodos(clave, valor):
    return [loc(x) for x in OSM if x.get("type") == "node" and x.get("tags", {}).get(clave) == valor]


_sentido = {}
for w in OSM:
    t = w.get("tags", {})
    if w.get("type") == "way" and "highway" in t and "geometry" in w and t.get("oneway") == "yes":
        p = loc(w["geometry"][0])
        _sentido[(round(p[0], 1), round(p[1], 1))] = True

CALLES = []
for c in lee(R / "datos/suelo/calles.json"):
    if c["tipo"] in ("service", "pedestrian", "trunk"):
        continue
    L = LineString(c["eje"])
    if not ZONA.intersects(L):
        continue
    c = dict(c, L=L, sentido_unico=(round(c["eje"][0][0], 1), round(c["eje"][0][1], 1)) in _sentido)
    CALLES.append(c)


def cruces():
    """[(x, y, [calle, calle...])] donde se juntan calles de nombre distinto."""
    out = []
    for i, a in enumerate(CALLES):
        for b in CALLES[i + 1:]:
            if not a["nombre"] or not b["nombre"] or a["nombre"] == b["nombre"]:
                continue
            g = a["L"].intersection(b["L"])
            for p in ([g] if isinstance(g, Point) else getattr(g, "geoms", [])):
                if not isinstance(p, Point) or not ZONA.contains(p):
                    continue
                for o in out:
                    if math.dist((o[0], o[1]), (p.x, p.y)) < 14:
                        o[2].update({a["nombre"]: a, b["nombre"]: b})
                        break
                else:
                    out.append([p.x, p.y, {a["nombre"]: a, b["nombre"]: b}])
    return out


def en_via(x, y):
    return _via.contains(Point(x, y))


def en_acera(x, y):
    return _acera.contains(Point(x, y))


def en_casa(x, y, margen=0.0):
    p = Point(x, y)
    g = p.buffer(margen) if margen else p
    return bool(len(_casas.query(g, predicate="intersects")))


def choca_casa(g):
    return bool(len(_casas.query(g, predicate="intersects")))


def a_lo_largo(L, paso, fase=0.0, borde=4.0):
    """(punto, dirección unitaria) cada `paso` metros del eje."""
    s = borde + fase
    while s < L.length - borde:
        p = np.array(L.interpolate(s).coords[0])
        q = np.array(L.interpolate(min(s + .6, L.length)).coords[0])
        yield p, (q - p) / (np.linalg.norm(q - p) + 1e-9)
        s += paso


def rumbo(v):
    """Giro antihorario desde el este, en grados."""
    return math.degrees(math.atan2(v[1], v[0]))


class Reparto:
    """Sitios ya ocupados, para no poner dos cosas una encima de otra."""

    def __init__(self):
        self.p = []

    def libre(self, x, y, r):
        return all((x - a) ** 2 + (y - b) ** 2 > (r + s) ** 2 for a, b, s in self.p)

    def ocupa(self, x, y, r=.4):
        self.p.append((x, y, r))


def hasta_calzada(x, y, tope=1.0):
    """Distancia al asfalto (o adoquín de calzada) más cercano del suelo pintado, hasta `tope`."""
    for r in np.arange(0, tope + .001, .05):
        for a in np.linspace(0, 2 * math.pi, max(int(r * 40), 1), endpoint=False):
            if suelo(float(x + r * math.cos(a)), float(y + r * math.sin(a)))[0] in RODADA:
                return float(r)
    return tope


def bordillo(c, p, u, lado, dentro=.5):
    """Punto de la acera a 50 cm del bordillo de la calle c, al lado +1 (izquierda) o -1, según el suelo pintado; None si no cabe."""
    n = np.array([-u[1], u[0]]) * lado
    antes = False
    for d in np.arange(max(c["ancho"] / 2 - 2.5, 0), c["ancho"] / 2 + 3.0, .05):
        capa = suelo(float(p[0] + n[0] * d), float(p[1] + n[1] * d))[0]
        if capa in RODADA:
            antes = True
        elif antes:
            x, y = (float(v) for v in p + n * (d + .48))
            if (suelo(x, y)[0] in PEATON and .4 <= hasta_calzada(x, y) <= .6 and not en_casa(x, y, .22) and ZONA.contains(Point(x, y))
                    and float(cota(x, y)) > 1.0):
                return x, y, rumbo(-n)                  # el giro mira a la calzada
            return None
    return None


def fila(x, y, giro, z=None, escala=1.0):
    x, y = round(float(x), 2), round(float(y), 2)
    if z is None:
        z = suelo(x, y)[1]
        z = cota(x, y) if z is None else z
    return [x, y, round(float(z), 3), round(float(giro) % 360, 1), round(float(escala), 3)]
