"""Sistema de medidas común a todas las piezas. Todo en metros.

Origen: 37.79200 N, 122.40920 O (California con Powell). x = este, y = norte (UTM 10N, EPSG:26910),
z = altitud real sobre el nivel del mar (NAVD88).

Además hay un sistema de calle para colocar cosas a lo largo de California:
    s = metros desde el eje de Taylor hacia el este (Taylor 0, Kearny unos 700),
    t = metros desde el eje de la calzada de California (+ acera norte, - acera sur).
El eje sale de datos/base/ejes.geojson (ver `eje_california`).
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from pyproj import Transformer

LAT, LON = 37.79200, -122.40920
RAIZ = Path("D:/dev/san-francisco-1980")
DL = Path("D:/dev/san-francisco-1980_dl")
BASE = RAIZ / "datos" / "base"
_utm = Transformer.from_crs("EPSG:4326", "EPSG:26910", always_xy=True)
_inv = Transformer.from_crs("EPSG:26910", "EPSG:4326", always_xy=True)
OX, OY = _utm.transform(LON, LAT)
PIE = 0.3048


def a_local(lon, lat):
    """Grados (número o vector) -> metros locales (x este, y norte)."""
    x, y = _utm.transform(lon, lat)
    return np.asarray(x) - OX, np.asarray(y) - OY


def a_grados(x, y):
    """Metros locales -> (lon, lat)."""
    return _inv.transform(np.asarray(x) + OX, np.asarray(y) + OY)


def anillos(geom):
    """GeoJSON Polygon o MultiPolygon en grados -> lista de polígonos [exterior, hueco, ...] en metros locales (N,2)."""
    partes = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    out = []
    for p in partes:
        poli = []
        for an in p:
            a = np.asarray(an, float)
            x, y = a_local(a[:, 0], a[:, 1])
            poli.append(np.column_stack([x, y]))
        out.append(poli)
    return out


def lineas(geom):
    partes = geom["coordinates"] if geom["type"].startswith("Multi") else [geom["coordinates"]]
    out = []
    for p in partes:
        a = np.asarray(p, float)
        x, y = a_local(a[:, 0], a[:, 1])
        out.append(np.column_stack([x, y]))
    return out


def capa(nombre):
    """(propiedades, geometría) de datos/base/<nombre>.geojson"""
    d = json.loads((BASE / f"{nombre}.geojson").read_text(encoding="utf-8"))
    return [(f.get("properties") or {}, f["geometry"]) for f in d["features"] if f.get("geometry")]


@lru_cache(1)
def eje_california():
    """Recta del eje de California entre Taylor y Kearny: (origen en Taylor, vector unitario hacia el este, normal hacia el norte, largo)."""
    d = json.loads((RAIZ / "datos" / "eje.json").read_text(encoding="utf-8"))
    o, u = np.array(d["origen"]), np.array(d["u"])
    return o, u, np.array([-u[1], u[0]]), d["largo"]


def a_calle(x, y):
    """Metros locales -> (s, t)."""
    o, u, n, _ = eje_california()
    d = np.stack([np.asarray(x, float) - o[0], np.asarray(y, float) - o[1]], -1)
    return d @ u, d @ n


def de_calle(s, t):
    """(s, t) -> metros locales (x, y)."""
    o, u, n, _ = eje_california()
    s, t = np.asarray(s, float), np.asarray(t, float)
    return o[0] + s * u[0] + t * n[0], o[1] + s * u[1] + t * n[1]


class Malla:
    """Ráster regular en metros locales guardado en .npz (a, x0, y1, paso): fila 0 = norte."""

    def __init__(self, fichero):
        with np.load(fichero) as f:
            self.a, self.x0, self.y1, self.paso = f["a"], float(f["x0"]), float(f["y1"]), float(f["paso"])

    def __call__(self, x, y):
        from scipy.ndimage import map_coordinates
        c = np.atleast_1d((np.asarray(x, float) - self.x0) / self.paso - .5)
        f = np.atleast_1d((self.y1 - np.asarray(y, float)) / self.paso - .5)
        z = map_coordinates(self.a, [f, c], order=1, mode="nearest")
        return z if np.ndim(x) else float(z[0])


@lru_cache(4)
def terreno(nombre="terreno"):
    return Malla(BASE / f"{nombre}.npz")


def dentro(poli, x, y):
    """¿Está (x, y) dentro del polígono (N,2)?"""
    c = False
    for (x1, y1), (x2, y2) in zip(poli, np.roll(poli, -1, 0)):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def area(p):
    x, y = p[:, 0], p[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def largo(p):
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


if __name__ == "__main__":
    print("origen UTM", OX, OY)
    for n, la, lo in (("Huntington Park", 37.79215, -122.41215), ("St. Mary's Square", 37.79200, -122.40525), ("Old St. Mary's", 37.79283, -122.40577)):
        print(n, [round(float(v), 1) for v in a_local(lo, la)], math.hypot(*a_local(lo, la)))
