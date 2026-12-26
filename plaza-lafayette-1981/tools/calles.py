"""Bordillos de la plaza y eje de la vía del tranvía, medidos en datos/suelo/tipos.npz (para vehículos y mobiliario)."""
import math
from pathlib import Path

import numpy as np

_d = np.load(Path(__file__).resolve().parents[1] / "datos/suelo/tipos.npz")
_T, _X0, _Y1, _R = _d["t"], float(_d["x0"]), float(_d["y1"]), float(_d["res"])
NOMBRES = [str(a) for a in _d["nombres"]]
ASFALTO, VIA = NOMBRES.index("asfalto"), NOMBRES.index("via")

# esquinas del borde de ladrillo de la plaza (NO, NE, SE, SO), leídas en tipos.npz
ESQUINAS = [np.array(p, float) for p in ((-40, 66), (66, 42.5), (41, -66), (-65.5, -41))]
# lado -> (esquina inicial, esquina final) en sentido horario
LADOS = {"norte": (0, 1), "este": (1, 2), "sur": (2, 3), "oeste": (3, 0)}


def tipo(x, y):
    return int(_T[int((_Y1 - y) / _R), int((x - _X0) / _R)])


def lado(nombre):
    """-> (inicio, vector unitario a lo largo, normal hacia fuera de la plaza, largo)."""
    a, b = (ESQUINAS[i] for i in LADOS[nombre])
    u = (b - a) / np.linalg.norm(b - a)
    return a, u, np.array((-u[1], u[0])), float(np.linalg.norm(b - a))


def bordillo(nombre, s):
    """Punto del bordillo del lado de la plaza, a `s` metros de su esquina inicial; y la normal hacia la calzada."""
    a, u, n, _ = lado(nombre)
    p = a + u * s - n * 3
    for _ in range(80):
        if tipo(*p) in (ASFALTO, VIA):
            return p, n
        p = p + n * .25
    return None, n


def via(y):
    """x del eje de la vía de St. Charles a la altura y."""
    fila = _T[int((_Y1 - y) / _R)]
    xs = _X0 + (np.nonzero(fila == VIA)[0] + .5) * _R
    xs = xs[np.abs(xs - (-66 + .225 * y)) < 14]                 # solo St. Charles: hay otras vias
    return float(xs.mean())


def rumbo(v):
    """Giro antihorario desde el este, en grados."""
    return math.degrees(math.atan2(v[1], v[0]))
