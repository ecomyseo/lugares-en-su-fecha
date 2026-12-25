"""Medidas y ayudas comunes de la pieza «plaza». Todo en (s, t) de calle y altitud real."""
import sys

import numpy as np

R = "D:/dev/san-francisco-1980"
for p in (R + "/blender", R + "/tools", R + "/salida/suelo/_lib"):
    if p not in sys.path:
        sys.path.insert(0, p)
import shapely  # noqa: E402
from shapely.geometry import LineString, Polygon, box  # noqa: E402

from kit import Marco, Hueco, hexa, varia, triangular, IMPOSTA, CORDON, CORNISA, ALBARDILLA  # noqa: E402,F401
import geo  # noqa: E402
import cota as _cota  # noqa: E402

LOSA = 30.0
SOLAR = 20.0


def P(s, t, z):
    x, y = geo.de_calle(s, t)
    return np.array([float(x), float(y), float(z)])


def acera(s, t):
    return float(_cota.cota(*geo.de_calle(s, t)))


_PINE = None


def pine(s):
    """Cota de la acera de Pine: la del bordillo (cota de calzada + 15 cm), suavizada. Junto al muro, el láser está ensuciado por árboles."""
    global _PINE
    if _PINE is None:
        xs = np.arange(600.0, 715.1, 1.0)
        z = np.array([acera(x, -99.9) for x in xs])
        k = np.ones(9) / 9
        z = np.convolve(np.pad(z, 4, mode="edge"), k, "valid")
        _PINE = (xs, z)
    return float(np.interp(s, *_PINE))


def _suave(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def H(s, t):
    """Cota de la losa: 30 m; sube con Quincy en el canto oeste y 0,92 m en el cuadrante sureste (láser; los coches de
    «vehiculos» apoyan a 30,9)."""
    z = LOSA + .92 * _suave((s - 642) / 11) * _suave((-44 - t) / 8)
    if s < 616:
        q = max(LOSA, acera(609.2, max(t, -94)) + .03)
        z = z + (q - z) * _suave((616 - s) / 5)
    return z


# Escalera de California (PZ-102): en chaflán desde la esquina de Quincy, curva, según la aérea de 1956 (datos/revision/plaza_1956.json)
def _spline(P4, n=40):
    """Catmull-Rom que pasa por todos los puntos."""
    Q = [2 * P4[0] - P4[1], *P4, 2 * P4[-1] - P4[-2]]
    out = []
    for p0, p1, p2, p3 in zip(Q, Q[1:], Q[2:], Q[3:]):
        for u in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    return np.array(out + [P4[-1]])


# el eje leído en la aérea nace en el pico del bordillo (608,7, -10,2); los peldaños, en el chaflán de la parcela, detrás de la acera de Quincy (bordillo en s 608,87)
_EJE = _spline([np.array(v) for v in ((611.3, -12.4), (612.6, -15.3), (616.0, -19.6), (619.6, -21.9))])
_D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_EJE, axis=0), axis=1))])
_T = np.gradient(_EJE, axis=0)
_T /= np.linalg.norm(_T, axis=1, keepdims=True)
EANCHO = 4.0
ELARGO = float(_D[-1])


def eje_esc(d, lado=0.0):
    """Punto (s, t) a `d` metros del arranque (medidos por el eje curvo) y `lado` metros al nordeste del eje."""
    x = min(ELARGO, max(0.0, d))
    p = np.array([np.interp(x, _D, _EJE[:, 0]), np.interp(x, _D, _EJE[:, 1])])
    u = np.array([np.interp(x, _D, _T[:, 0]), np.interp(x, _D, _T[:, 1])])
    u /= np.linalg.norm(u)
    return p + u * (d - x) + np.array([-u[1], u[0]]) * lado


def _borde_esc(lado, d0=-.8):
    return [eje_esc(d, lado) for d in np.linspace(d0, ELARGO, 40)]


CAJA_ESC = Polygon(_borde_esc(-EANCHO / 2 - .25) + _borde_esc(EANCHO / 2 + .25)[::-1]).buffer(0)
# contorno de la losa: la de PZ-001, sin el cuerpo bajo del International Building (lo hace «kearny»)
CONTORNO = Polygon([(610.0, -11.1), (647.0, -11.3), (647.0, -45.0), (671.7, -45.0), (671.7, -95.0), (610.0, -94.6)])
# esquina de acera entre el bordillo y el primer peldaño: la pavimenta «suelo», que la lee de este fichero
_IZ, _DE = eje_esc(.3, -EANCHO / 2 - .27), eje_esc(.3, EANCHO / 2 + .27)
FRENTE = Polygon([(608.95, -10.0), (608.95, float(_IZ[1]) - .1), tuple(_IZ), tuple(_DE), (float(_DE[0]) + .3, -11.0), (float(_DE[0]) + .3, -10.0)]).buffer(0)
LOSA_P = CONTORNO.difference(CAJA_ESC).difference(FRENTE)

OBJ = None


def objetos():
    global OBJ
    if OBJ is None:
        import json
        d = json.load(open(R + "/datos/objetos.json", encoding="utf-8"))
        d = d if isinstance(d, list) else d["objetos"]
        OBJ = {o["id"]: o for o in d if o.get("pieza") == "plaza"}
    return OBJ


def st(o):
    """Puntos (s, t) de la línea o el polígono de un objeto."""
    q = np.array(o.get("linea") or o.get("poligono"), float)
    s, t = geo.a_calle(q[:, 0], q[:, 1])
    return np.column_stack([s, t])


def trozos(g):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > .02]


def superficie(m, g, z, slot, color=None, celda=None):
    """Polígono (s, t) relleno, cara arriba. z: número o función (s, t). celda: lado de la retícula con que se trocea."""
    zf = z if callable(z) else (lambda s, t: z)
    celdas = [g]
    if celda:
        x0, y0, x1, y1 = g.bounds
        celdas = [g.intersection(box(a, b, a + celda, b + celda)) for a in np.arange(x0, x1, celda) for b in np.arange(y0, y1, celda)]
    T = []
    for c in celdas:
        for q in trozos(c):
            for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(q)):
                a = np.array(tri.exterior.coords)[:3]
                u, v = a[1] - a[0], a[2] - a[0]
                if u[0] * v[1] - u[1] * v[0] < 0:
                    a = a[::-1]
                T.append([P(s, t, zf(s, t)) for s, t in a])
    if T:
        m.tri(np.array(T), slot, color)


def faja(m, puntos, z0, z1, slot, color=None, paso=1.5):
    """Paño vertical a lo largo de una polilínea (s, t), visto desde la derecha del recorrido... a la izquierda queda el interior.
    z0 y z1 son funciones (s, t). La cara mira a la izquierda del avance si se recorre en sentido horario."""
    for a, b in zip(puntos[:-1], puntos[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / paso)))
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            m.cuad([[P(*p, z0(*p)), P(*q, z0(*q)), P(*q, z1(*q)), P(*p, z1(*p))]], slot, color)


def camino3(puntos, zf, paso=1.0):
    """Polilínea (s, t) -> puntos del mundo cada `paso` metros."""
    out = []
    for a, b in zip(puntos[:-1], puntos[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / paso)))
        out += [P(*(a + (b - a) * i / n), zf(*(a + (b - a) * i / n))) for i in range(n)]
    out.append(P(*puntos[-1], zf(*puntos[-1])))
    return np.array(out)


def verja(m, puntos, zf, alto=1.05, paso=.13, color="#22402f", postes=2.0, barrotes=True):
    """Barandilla de hierro a lo largo de una polilínea (s, t) que sigue la cota."""
    Q = camino3(puntos, zf, paso)
    arriba = np.array([0, 0, 1.0])
    if barrotes:
        with m.en(0):
            m.barras(Q + arriba * .08, Q + arriba * alto, .018, "c_hierro", color)
        with m.en(1):
            m.barras(Q[::3] + arriba * .08, Q[::3] + arriba * alto, .03, "c_hierro", color)
    cada = max(1, int(round(postes / paso)))
    K = np.concatenate([Q[::cada], Q[-1:]])
    m.barras(K, K + arriba * (alto + .06), .06, "c_hierro", color)
    for h in ((alto, .12) if barrotes else (alto, alto * .55)):
        m.barras(K[:-1] + arriba * h, K[1:] + arriba * h, .05, "c_hierro", color)
