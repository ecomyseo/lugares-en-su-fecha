"""Eje, rasantes y acumulador de geometría del puente: lo comparten gen.py (accesos) y obra80.py (puente colgante)."""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo  # noqa: E402

AQUI = Path(__file__).parent
TRA = AQUI / "_trabajo"
TRA.mkdir(exist_ok=True)

# ---------------------------------------------------------------- eje y rasante
T1 = np.array([-369.9, -264.3])                      # centro de la torre de Brooklyn (cajón en foto1996)
D = np.array([0.91651272, 0.40000555])
D /= np.linalg.norm(D)                               # hacia Brooklyn
N = np.array([-D[1], D[0]])                          # lateral (norte)
ANG = math.degrees(math.atan2(D[1], D[0]))
VANO, LATERAL = 1298.45, 370.33
UM = -VANO / 2                                       # centro del vano
U_AN = 362.0                                         # cara del anclaje: aquí entran los cables
U_FIN = 372.0                                        # fin del tablero del eje; empiezan los ramales
Z_TOP = 212.0                                        # 211,2 m sobre pleamar
# tablero superior: cotas oficiales (cotas.geojson) sobre el vano lateral y el central
_RU = [-649.2, -520, -398, -338, -216, -33, 149, 332, 454]
_RZ = [79.6, 78.7, 77.3, 76.2, 72.5, 66.2, 58.8, 51.9, 47.3]
T2 = T1 - D * VANO


_ZU = PchipInterpolator(_RU, _RZ)


def zu(u):
    u = np.where(np.asarray(u, float) < UM, 2 * UM - np.asarray(u, float), u)
    return _ZU(np.clip(u, _RU[0], _RU[-1]))


def sep(u):
    """Separación entre las dos calzadas: 7,4 m en la celosía (24 pies de canto) y 8,6 pasado el anclaje (cotas oficiales)."""
    u = np.where(np.asarray(u, float) < UM, 2 * UM - np.asarray(u, float), u)
    return np.interp(u, [300, 385], [7.4, 8.55])


def zl(u):
    return zu(u) - sep(u)


def P(u, t, z):
    v = T1 + D * u + N * t
    return np.array([v[0], v[1], z], float)


def uv_de(p):
    v = np.asarray(p[:2]) - T1
    return float(v @ D), float(v @ N)


TERR = geo.Terreno()
TERR_L = geo.Terreno("terreno_lejos", 6000.0)


def suelo(x, y):
    if abs(x) < 990 and abs(y) < 990:
        return max(0.0, float(TERR(x, y)[0]))
    v = float(TERR_L(x, y)[0])
    return v if 0.0 < v < 135 else 0.0            # fuera del mapa cercano hay ruido sobre el agua


# ---------------------------------------------------------------- acumulador de geometría
class Obra:
    def __init__(self):
        self.g = {}

    def cara(self, grupo, mat, pts, uvs=None, suave=False, esc=None, local=False):
        pts = [np.asarray(p, float) for p in pts]
        if local:
            nombre, o = grupo, np.zeros(3)
        else:
            c = sum(pts) / len(pts)
            cx, cy = int(math.floor(c[0] / 200)), int(math.floor(c[1] / 200))
            nombre = f"{grupo}_{cx + 20:02d}_{cy + 20:02d}"
            o = np.array([cx * 200 + 100.0, cy * 200 + 100.0, 0.0])
        m = self.g.setdefault(nombre, {"o": o, "v": [], "f": [], "uv": [], "m": [], "s": []})
        if uvs is None:
            s = esc or {"acero": 8.0, "hormigon": 4.8, "escollera": 7.0}.get(mat, 4.0)
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            n = n / (np.linalg.norm(n) + 1e-12)
            if abs(n[2]) > 0.7:
                uvs = [(p[0] / s, p[1] / s) for p in pts]
            else:
                tg = np.array([-n[1], n[0]])
                tg = tg / (np.linalg.norm(tg) + 1e-12)
                uvs = [((p[0] * tg[0] + p[1] * tg[1]) / s, p[2] / s) for p in pts]
        base = len(m["v"])
        m["v"] += [p - o for p in pts]
        m["f"].append(list(range(base, base + len(pts))))
        m["uv"] += [tuple(map(float, q)) for q in uvs]
        m["m"].append(mat)
        m["s"].append(suave)

    def caja(self, grupo, mat, c, ex, ey, ez, sin=(), **k):
        """Caja de centro c y semiejes ex, ey, ez (terna dextrógira)."""
        c, ex, ey, ez = (np.asarray(a, float) for a in (c, ex, ey, ez))
        if np.dot(np.cross(ex, ey), ez) < 0:
            ey = -ey
        for i, (n, a, b) in enumerate([(ex, ey, ez), (-ex, ez, ey), (ey, ez, ex), (-ey, ex, ez), (ez, ex, ey), (-ez, ey, ex)]):
            if i in sin:
                continue
            o = c + n
            self.cara(grupo, mat, [o - a - b, o + a - b, o + a + b, o - a + b], **k)

    def viga(self, grupo, mat, p, q, ancho, alto, tapas=False, **k):
        p, q = np.asarray(p, float), np.asarray(q, float)
        d = q - p
        L = np.linalg.norm(d)
        if L < 1e-4:
            return
        d /= L
        lat = np.cross([0, 0, 1], d)
        if np.linalg.norm(lat) < 1e-4:
            lat = np.cross([D[0], D[1], 0], d)
        lat /= np.linalg.norm(lat)
        arr = np.cross(d, lat)
        self.caja(grupo, mat, (p + q) / 2, d * L / 2, lat * ancho / 2, arr * alto / 2, sin=() if tapas else (0, 1), **k)

    def cinta(self, grupo, mat, p, q, ancho, **k):
        """Dos planos cruzados de doble cara: péndolas y barras lejanas."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        for e in (np.array([D[0], D[1], 0.0]), np.array([N[0], N[1], 0.0])):
            h = e * ancho / 2
            a = [p - h, p + h, q + h, q - h]
            self.cara(grupo, mat, a, **k)
            self.cara(grupo, mat, a[::-1], **k)

    def tubo(self, grupo, mat, pts, r, lados=8, suave=True, **k):
        pts = [np.asarray(p, float) for p in pts]
        anillos = []
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            d /= np.linalg.norm(d)
            a = np.cross(d, [0, 0, 1])
            if np.linalg.norm(a) < 1e-3:
                a = np.cross(d, [0, 1, 0])
            a /= np.linalg.norm(a)
            b = np.cross(a, d)
            anillos.append([p + r * (math.cos(w) * a + math.sin(w) * b) for w in np.arange(lados) * 2 * math.pi / lados])
        largo = 0.0
        for i in range(len(pts) - 1):
            l2 = largo + np.linalg.norm(pts[i + 1] - pts[i])
            for j in range(lados):
                j2 = (j + 1) % lados
                q = [anillos[i][j], anillos[i][j2], anillos[i + 1][j2], anillos[i + 1][j]]
                uv = [(j / lados, largo / 4), ((j + 1) / lados, largo / 4), ((j + 1) / lados, l2 / 4), (j / lados, l2 / 4)]
                c = sum(q) / 4
                nn = np.cross(q[1] - q[0], q[2] - q[0])
                if np.dot(nn, c - (pts[i] + pts[i + 1]) / 2) < 0:
                    q, uv = q[::-1], uv[::-1]
                self.cara(grupo, mat, q, uvs=uv, suave=suave, **k)
            largo = l2


