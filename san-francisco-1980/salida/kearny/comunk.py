"""Utilidades de la pieza «kearny»: marcos en (s, t) con la cota b = altitud real, y paños que se repiten."""
import sys

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
from kit import *  # noqa: E402,F403
import cota  # noqa: E402


def W(s, t, z=0.0):
    x, y = geo.de_calle(s, t)
    return np.array([float(x), float(y), float(z)])


def suelo(s, t):
    return float(cota.cota(*geo.de_calle(s, t)))


def poli(st):
    return [tuple(W(s, t)[:2]) for s, t in st]


def rect(s0, s1, t0, t1):
    return poli([(s0, t0), (s1, t0), (s1, t1), (s0, t1)])


def caras(s0, s1, t0, t1):
    """Los cuatro lados de un rectángulo en (s, t): marco (b = altitud) y largo. a de izquierda a derecha visto desde fuera."""
    return {"S": (Marco.calle(s0, t0, 0, "sur"), s1 - s0), "N": (Marco.calle(s1, t1, 0, "norte"), s1 - s0),
            "O": (Marco.calle(s0, t1, 0, "oeste"), t1 - t0), "E": (Marco.calle(s1, t0, 0, "este"), t1 - t0)}


def pie(f, a0, a1, fuera=.5):
    """Cota de la acera a lo largo de un tramo de fachada: (mínima, máxima)."""
    z = [float(cota.cota(*f.p(a, 0, fuera)[:2])) for a in np.linspace(a0, a1, max(2, int((a1 - a0) / 2)))]
    return min(z), max(z)


def vidrio(m, f, a0, a1, b0, b1, c, slot="c_ventana", cortina=None):
    m.cristal(f, a0, a1, b0, b1, c, (a0, a1, b0, b1), slot, cortina)


def marco_vidrio(m, f, a0, a1, b0, b1, c, montantes=0, travesanos=(), g=.05, color="#8d9091", slot="c_acero", cortina=None, vslot="c_ventana", cada=True):
    """Carpintería metálica: cerco, montantes repartidos y travesaños, con una luna (y su cortina) por paño."""
    n = montantes + 1
    x = np.linspace(a0, a1, n + 1)
    with m.en(0):
        L = [(a0, a1, b0, b0 + g, c - .03, c + .03), (a0, a1, b1 - g, b1, c - .03, c + .03)]
        L += [(max(a0, v - g / 2), min(a1, v + g / 2), b0 + g, b1 - g, c - .03, c + .035) for v in x]
        L += [(a0, a1, v - g / 2, v + g / 2, c - .03, c + .025) for v in travesanos]
        for a0_, a1_, b0_, b1_, _, c1_ in L:
            m.plano(f, a0_, a1_, b0_, b1_, c1_, slot, color)
        for l, r in zip(x[:-1], x[1:]):
            vidrio(m, f, l, r, b0, b1, c - .02, vslot, cortina)
    with m.en(1):
        vidrio(m, f, a0, a1, b0, b1, c - .01, vslot, cortina)
    with m.en(2):
        vidrio(m, f, a0, a1, b0, b1, c, vslot, cortina)


def jambas_rect(m, f, a0, a1, b0, b1, c0, c1, slot, color):
    """Las cuatro caras del grueso de un hueco, de la profundidad c0 (fuera) a c1 (dentro)."""
    with m.en(0, 1):
        m.jambas(f, Hueco((a0 + a1) / 2, b0, a1 - a0, b1 - b0, prof=c0 - c1), slot, color, c0)
