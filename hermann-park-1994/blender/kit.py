"""Constructor de mallas (copiado de San Francisco 1980; en Hermann Park s = x y t = y). Python normal (numpy y numba), sin abrir Blender: escribe los GLB directamente.

    import sys; sys.path.insert(0, "D:/dev/hermann-park-1994/blender")
    from kit import *

    pz = Pieza("powell_stockton")
    m = pz.malla("university_club")                         # un edificio = una malla con sus tres niveles
    f = Marco.calle(301.6, 13.1, 73.2, "sur")               # fachada: arranca en (s, t), cota 73,2, y mira al sur
    h = rejilla(f_ancho=19.8, n=6, pisos=[4.2, 8.1, 12.0], ancho=1.2, alto=2.1)          # [Hueco, ...]
    m.muro(f, 0, 19.8, -1.5, 16.0, h, "c_ladrillo_klinker")
    for x in h:
        m.ventana(f, x, "guillotina", color="#e6dfd0"); m.alfeizar(f, x, "c_piedra", "#cfc6b4")
    m.cornisa(f, 0, 19.8, 15.2, CORNISA, 1.1, .9, "c_pintura", "#d8d0bf", vueltas=(1, 1))
    pz.guardar()                                            # GLB, instancias.json, materiales.json, comprobaciones y tabla de triángulos

EJES. Un `Marco` es un plano de trabajo: a = a lo largo de la fachada, de izquierda a derecha VISTA DESDE FUERA; b = altura; c = hacia fuera. Todo en metros. Las cotas b son relativas al origen del marco.
    Marco.calle(s, t, z, mira)   mira: "sur" (acera norte: a crece hacia el este), "norte" (acera sur: a crece hacia el oeste), "este" o "oeste" (calles que cruzan)
    Marco.entre(p0, p1, z)       entre dos puntos (x, y) del mundo, de izquierda a derecha visto desde fuera
    marcos_de(poligono, z)       un marco por lado de una huella: [(Marco, largo), ...]
    f.mueve(a, b, c, giro)       otro marco dentro de este; giro en grados alrededor de la vertical (positivo: el extremo derecho sale hacia fuera)

NIVELES DE DETALLE. Todo se añade a los tres niveles salvo que se diga: `with m.en(0): ...` (solo de cerca), `with m.en(0, 1): ...`, `with m.en(2): ...` (solo de lejos). `ventana`, `muro`, `cornisa`,
    `columna`, `balaustrada` y compañía ya se simplifican solas. Lo menudo (tiradores, dentellones, tornillos) siempre dentro de `m.en(0)`.

COLOR. `slot` es una ranura de salida/comun/materiales.json o una propia dada de alta con pz.material(...). `color` es el color que se quiere ver ("#rrggbb"); None deja el de la textura. Va en el color de vértice, junto con la
    oclusión que se calcula al guardar. `m.manchas(...)` ensucia por zonas.

FUNCIONES de Malla (todas con el marco delante): muro, ventana, puerta, escaparate, alfeizar, dintel, recercado, caja, cajas, sillares, esquinas, cornisa, moldura, dentellones, mensulas, fronton, columna, pilastra, torno,
    balaustrada, barras, verja, escalera_incendios, escalones, mirador, prisma, tapa, toldo, cubierta_laser, bajante, malla_suelta.
"""
import json
import math
import struct
import sys
from contextlib import contextmanager
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/hermann-park-1994/tools")
import geo  # noqa: E402

RAIZ = Path("D:/dev/hermann-park-1994")
TODOS = 0b111


# ============================================================ colores y materiales

def _lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def hexa(h):
    return _lin([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


@lru_cache(1)
def comunes():
    f = RAIZ / "salida" / "comun" / "materiales.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def varia(color, cuanto=.05, azar=None):
    """El mismo color, un poco más claro u oscuro: para que dos piezas iguales no salgan clavadas."""
    r = azar or np.random.default_rng()
    c = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], float) * (1 + (r.random() - .5) * 2 * cuanto)
    return "#" + "".join(f"{int(min(255, max(0, round(v)))):02x}" for v in c)


# ============================================================ marcos

class Marco:
    def __init__(self, origen, u):
        self.o = np.asarray(origen, float).copy()
        u = np.array([u[0], u[1], 0.0], float)
        self.u = u / np.linalg.norm(u)
        self.k = np.array([0.0, 0.0, 1.0])
        self.n = np.cross(self.u, self.k)

    @classmethod
    def calle(cls, s, t, z, mira="sur"):
        _, us, nt, _ = geo.eje_california()
        x, y = geo.de_calle(s, t)
        u = {"sur": us, "norte": -us, "este": nt, "oeste": -nt}[mira]
        return cls((float(x), float(y), z), u)

    @classmethod
    def entre(cls, p0, p1, z):
        return cls((p0[0], p0[1], z), np.subtract(p1[:2], p0[:2]))

    def p(self, a, b, c=0.0):
        a, b, c = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float), np.asarray(c, float))
        return self.o + a[..., None] * self.u + b[..., None] * self.k + c[..., None] * self.n

    def local(self, P):
        d = np.asarray(P, float) - self.o
        return np.stack([d @ self.u, d @ self.k, d @ self.n], -1)

    def mueve(self, a=0.0, b=0.0, c=0.0, giro=0.0):
        g = math.radians(giro)
        return Marco(self.p(a, b, c), self.u * math.cos(g) + self.n * math.sin(g))


def marcos_de(poligono, z):
    """Un marco por lado de la huella (x, y), mirando hacia fuera."""
    p = np.asarray(poligono, float)[:, :2]
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    if geo.area(p) < 0:
        p = p[::-1]
    q = np.roll(p, -1, 0)
    return [(Marco.entre(a, b, z), float(np.hypot(*(b - a)))) for a, b in zip(p, q) if np.hypot(*(b - a)) > .02]


def huella(bldgid):
    """Contorno (x, y) de un edificio oficial por el final de su sf16_bldgid; el mayor si trae varios."""
    for pr, g in geo.capa("edificios"):
        if str(pr.get("sf16_bldgid")).endswith(str(bldgid)):
            return max((a[0] for a in geo.anillos(g)), key=lambda q: abs(geo.area(q)))
    raise KeyError(bldgid)


# ============================================================ huecos

@dataclass
class Hueco:
    """a = eje del hueco, b = su base, w x h = ancho y alto totales. flecha: lo que sube el arco (0 recto, w/2 medio punto). prof: del paño al marco."""
    a: float
    b: float
    w: float
    h: float
    flecha: float = 0.0
    prof: float = .18
    jamba: str | None = None                                         # ranura y color de las jambas; si no, los del muro
    color_jamba: str | None = None

    def arco(self, n=14):
        """Puntos (a, b) del contorno de arriba, de izquierda a derecha."""
        w, f = self.w / 2, self.flecha
        if f < 1e-4:
            return np.array([[self.a - w, self.b + self.h], [self.a + w, self.b + self.h]])
        r = (w * w + f * f) / (2 * f)
        t = np.linspace(-math.asin(min(1, w / r)) if f <= w else -(math.pi - math.asin(w / r)), 0, n // 2 + 1)
        t = np.concatenate([t, -t[-2::-1]])
        return np.column_stack([self.a + r * np.sin(t), self.b + self.h - r + r * np.cos(t)])


def rejilla(f_ancho, n, pisos, ancho, alto, a0=0.0, **k):
    """Huecos iguales en n calles repartidas por el ancho y una fila por piso (cota b de la base)."""
    p = f_ancho / n
    return [Hueco(a0 + p * (i + .5), b, ancho, alto, **k) for b in pisos for i in range(n)]


# ============================================================ perfiles: puntos (vuelo, alto), de abajo arriba y de 0 a 1

def _arco(p, q, cx, cy, n=5):
    a0, a1 = math.atan2(p[1] - cy, p[0] - cx), math.atan2(q[1] - cy, q[0] - cx)
    if a1 - a0 > math.pi:
        a1 -= 2 * math.pi
    if a0 - a1 > math.pi:
        a1 += 2 * math.pi
    r0, r1 = math.hypot(p[0] - cx, p[1] - cy), math.hypot(q[0] - cx, q[1] - cy)
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(a0 + (a1 - a0) * i / n), cy + (r0 + (r1 - r0) * i / n) * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def gola(x0, y0, x1, y1, n=5, recta=True):
    """Moldura en S entre dos puntos (recta: cóncava arriba)."""
    t = np.linspace(0, 1, 2 * n + 1)
    s = t - np.sin(2 * np.pi * t) / (2 * np.pi) * (1 if recta else -1) * .9
    return [(x0 + (x1 - x0) * a, y0 + (y1 - y0) * b) for a, b in zip(s, t)]


CORNISA = [(0, 0), (.06, 0), (.06, .10)] + gola(.06, .10, .22, .26, 4, False) + [(.22, .34), (.74, .34), (.74, .38), (.78, .38), (.78, .62), (.80, .62), (.80, .66)] + gola(.80, .66, 1, .94, 5) + [(1, 1), (0, 1.03)]
IMPOSTA = [(0, 0), (.25, 0), (.25, .22)] + gola(.25, .22, .85, .62, 4, False) + [(1, .62), (1, .92), (0, 1)]
CORDON = [(0, 0), (.55, .08)] + _arco((.55, .08), (.55, .92), .55, .5, 8)[1:-1] + [(.55, .92), (0, 1)]
ALBARDILLA = [(0, 0), (.6, 0), (.6, .12), (1, .12), (1, .62), (0, 1)]
ZOCALO = [(1, 0), (1, .82)] + gola(1, .82, 0, 1, 3, True)
ALFEIZAR = [(0, 0), (1, 0), (1, .62), (0, 1)]
ARQUITRABE = [(1, 0), (1, .55), (.92, .70), (.92, 1), (.60, 1), (.60, .72), (.30, .72), (.30, .50), (0, .50), (0, 0)]       # recercado: de fuera a dentro
LISO = [(1, 0), (1, 1), (0, 1), (0, 0)]
BASA = [(1, 0), (1, .28)] + _arco((1, .28), (.96, .56), .96, .42, 5)[1:] + _arco((.90, .58), (.90, .78), .98, .68, 4) + _arco((.90, .80), (.88, .98), .88, .89, 5) + [(.84, 1)]


def escala(perfil, vuelo, alto):
    return [(x * vuelo, y * alto) for x, y in perfil]


def triangular(p):
    """Triángulos de un polígono simple (N,2) en sentido antihorario, por orejas."""
    p = np.asarray(p, float)
    i = list(range(len(p)))
    if geo.area(p) < 0:
        i.reverse()
    out = []

    def cr(a, b, c):
        return (p[b, 0] - p[a, 0]) * (p[c, 1] - p[a, 1]) - (p[b, 1] - p[a, 1]) * (p[c, 0] - p[a, 0])
    vueltas = 0
    while len(i) > 3 and vueltas < 4 * len(p) + 50:
        vueltas += 1
        mejor = None
        for k in range(len(i)):
            a, b, c = i[k - 1], i[k], i[(k + 1) % len(i)]
            if cr(a, b, c) <= 1e-12:
                continue
            q = p[[j for j in i if j not in (a, b, c)]]
            if len(q):
                d1 = (p[b, 0] - p[a, 0]) * (q[:, 1] - p[a, 1]) - (p[b, 1] - p[a, 1]) * (q[:, 0] - p[a, 0])
                d2 = (p[c, 0] - p[b, 0]) * (q[:, 1] - p[b, 1]) - (p[c, 1] - p[b, 1]) * (q[:, 0] - p[b, 0])
                d3 = (p[a, 0] - p[c, 0]) * (q[:, 1] - p[c, 1]) - (p[a, 1] - p[c, 1]) * (q[:, 0] - p[c, 0])
                if ((d1 > -1e-12) & (d2 > -1e-12) & (d3 > -1e-12)).any():
                    continue
            mejor = k
            break
        if mejor is None:                                            # puntos en línea: se quita el más plano
            mejor = min(range(len(i)), key=lambda k: abs(cr(i[k - 1], i[k], i[(k + 1) % len(i)])))
            i.pop(mejor)
            continue
        out.append((i[mejor - 1], i[mejor], i[(mejor + 1) % len(i)]))
        i.pop(mejor)
    if len(i) == 3:
        out.append(tuple(i))
    return np.array(out, int).reshape(-1, 3)


# ============================================================ malla

class Malla:
    def __init__(self, nombre, pieza=None):
        self.nombre, self.pieza = nombre, pieza
        self.trozos = []                                             # (niveles, ranura, P, N, UV, C) en triángulos sueltos: P (n,3,3)
        self.niveles = TODOS
        self.azar = np.random.default_rng(abs(hash_(nombre)))
        self._manchas = []

    @contextmanager
    def en(self, *niv):
        antes = self.niveles
        self.niveles = antes & sum(1 << n for n in niv)
        try:
            yield self
        finally:
            self.niveles = antes

    # ---------------------------------------------------------- base
    def ficha(self, slot):
        f = (self.pieza.propios if self.pieza else {}).get(slot) or comunes().get(slot)
        if f is None:
            raise KeyError(f"no hay material «{slot}»: usa uno de salida/comun/materiales.json o pz.material(...)")
        return f

    def tinte(self, slot, color):
        if color is None:
            return np.ones(3)
        t = (hexa(color) if isinstance(color, str) else np.asarray(color, float)) / np.maximum(self.ficha(slot).get("media", [1, 1, 1]), 1e-3)
        return t / max(1.0, t.max())

    def tri(self, P, slot, color=None, N=None, UV=None, marco=None, C=None):
        """Añade triángulos sueltos: P (n,3,3) en el mundo, antihorarios vistos desde fuera."""
        P = np.asarray(P, float).reshape(-1, 3, 3)
        if not len(P) or not self.niveles:
            return
        cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        area = np.linalg.norm(cr, axis=1)
        ok = area > 1e-9
        if not ok.all():
            P, cr, area = P[ok], cr[ok], area[ok]
            N = None if N is None else np.asarray(N, float).reshape(-1, 3, 3)[ok]
            UV = None if UV is None else np.asarray(UV, float).reshape(-1, 3, 2)[ok]
            C = None if C is None else np.asarray(C, float).reshape(-1, 3, 3)[ok]
            if not len(P):
                return
        plana = cr / area[:, None]
        N = np.repeat(plana[:, None], 3, 1) if N is None else np.asarray(N, float).reshape(-1, 3, 3)
        if UV is None:
            m = marco or Marco((0, 0, 0), (1, 0, 0))
            q, nl = m.local(P), np.abs(np.stack([plana @ m.u, plana @ m.k, plana @ m.n], -1))
            techo = (nl[:, 1] > .7)[:, None]
            frente = (nl[:, 2] >= nl[:, 0])[:, None]
            u = np.where(techo | frente, q[..., 0], q[..., 2])
            v = np.where(techo, q[..., 2], q[..., 1])
            UV = np.stack([u, -v], -1) / self.ficha(slot).get("lado_m", 1.0)
        c = np.broadcast_to(self.tinte(slot, color), P.shape) if C is None else np.asarray(C, float).reshape(-1, 3, 3)
        self.trozos.append((self.niveles, slot, P, N, np.asarray(UV, float).reshape(-1, 3, 2), np.array(c, float)))

    def cuad(self, Q, slot, color=None, N=None, UV=None, marco=None, C=None):
        """Cuadriláteros (n,4,3) antihorarios vistos desde fuera."""
        Q = np.asarray(Q, float).reshape(-1, 4, 3)
        i = [0, 1, 2, 0, 2, 3]
        f = lambda A, d: None if A is None else np.asarray(A, float).reshape(-1, 4, d)[:, i].reshape(-1, 3, d)
        self.tri(Q[:, i].reshape(-1, 3, 3), slot, color, f(N, 3), f(UV, 2), marco, f(C, 3))

    def plano(self, f, a0, a1, b0, b1, c, slot, color=None, C=None, UV=None):
        """Rectángulo paralelo a la fachada."""
        self.cuad([f.p([a0, a1, a1, a0], [b0, b0, b1, b1], c)], slot, color, marco=f, C=C, UV=UV)

    def malla_suelta(self, V, F, slot, color=None, suave=40, UV=None, marco=None):
        """Vértices y triángulos cualesquiera (de otro modelo, de una fórmula...). suave: ángulo hasta el que se redondean las normales; 0, facetado."""
        V, F = np.asarray(V, float), np.asarray(F, int)
        P = V[F]
        N = None
        if suave:
            n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            ac = np.zeros_like(V)
            for k in range(3):
                np.add.at(ac, F[:, k], n)
            m = ac / (np.linalg.norm(ac, axis=1, keepdims=True) + 1e-12)
            n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
            N = m[F]
            N = np.where((np.einsum("ijk,ik->ij", N, n) > math.cos(math.radians(suave)))[..., None], N, n[:, None])
        self.tri(P, slot, color, N, None if UV is None else np.asarray(UV, float)[F], marco)

    # ---------------------------------------------------------- cajas
    def cajas(self, f, L, slot, color=None, sin="atras", bisel=0.0, colores=None):
        """Cajas (a0, a1, b0, b1, c0, c1). sin: caras que no se ven (atras, abajo, arriba, lados, delante). bisel: chaflán de las aristas de delante."""
        L = np.asarray(L, float).reshape(-1, 6)
        if not len(L):
            return
        a0, a1, b0, b1, c0, c1 = L.T
        z = bisel if bisel else 0.0
        caras = []
        q = lambda A, B, C: np.stack([f.p(x, y, w) for x, y, w in zip(A, B, C)], 1)
        if "delante" not in sin:
            caras.append(q((a0 + z, a1 - z, a1 - z, a0 + z), (b0 + z, b0 + z, b1 - z, b1 - z), (c1,) * 4))
        cc = c1 - z
        if bisel:
            caras += [q((a0, a1, a1 - z, a0 + z), (b0, b0, b0 + z, b0 + z), (cc, cc, c1, c1)), q((a1, a1, a1 - z, a1 - z), (b0, b1, b1 - z, b0 + z), (cc, cc, c1, c1)),
                      q((a1, a0, a0 + z, a1 - z), (b1, b1, b1 - z, b1 - z), (cc, cc, c1, c1)), q((a0, a0, a0 + z, a0 + z), (b1, b0, b0 + z, b1 - z), (cc, cc, c1, c1))]
        if "atras" not in sin:
            caras.append(q((a1, a0, a0, a1), (b0, b0, b1, b1), (c0,) * 4))
        if "lados" not in sin:
            caras += [q((a1, a1, a1, a1), (b0, b0, b1, b1), (cc, c0, c0, cc)), q((a0, a0, a0, a0), (b0, b0, b1, b1), (c0, cc, cc, c0))]
        if "arriba" not in sin:
            caras.append(q((a0, a1, a1, a0), (b1,) * 4, (cc, cc, c0, c0)))
        if "abajo" not in sin:
            caras.append(q((a0, a1, a1, a0), (b0,) * 4, (c0, c0, cc, cc)))
        C = None
        if colores is not None:
            C = np.repeat(np.stack([self.tinte(slot, x) for x in colores])[:, None], 4, 1)
        for x in caras:
            self.cuad(x, slot, color, marco=f, C=C)

    def caja(self, f, a0, a1, b0, b1, c0, c1, slot, color=None, sin="atras", bisel=0.0):
        self.cajas(f, [(a0, a1, b0, b1, c0, c1)], slot, color, sin, bisel)

    def barras(self, P0, P1, grueso, slot, color=None, lados=4):
        """Barras rectas entre parejas de puntos del mundo; grueso = diámetro (4 lados: cuadradas)."""
        P0, P1 = np.atleast_2d(np.asarray(P0, float)), np.atleast_2d(np.asarray(P1, float))
        d = P1 - P0
        l = np.linalg.norm(d, axis=1, keepdims=True)
        d = d / np.maximum(l, 1e-9)
        ref = np.where(np.abs(d[:, 2:3]) > .9, [[1.0, 0, 0]], [[0, 0, 1.0]])
        x = np.cross(ref, d)
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        y = np.cross(d, x)
        t = (np.arange(lados) + .5) * 2 * math.pi / lados
        r = np.broadcast_to(np.asarray(grueso, float), (len(P0),))[:, None, None] / 2 / (math.cos(math.pi / lados) if lados == 4 else 1)
        o = x[:, None] * np.cos(t)[None, :, None] + y[:, None] * np.sin(t)[None, :, None]
        A, B = P0[:, None] + o * r, P1[:, None] + o * r
        j = np.roll(np.arange(lados), -1)
        Q = np.stack([A, A[:, j], B[:, j], B], 2).reshape(-1, 4, 3)
        if lados == 4:
            self.cuad(Q, slot, color)
        else:
            self.cuad(Q, slot, color, N=np.stack([o, o[:, j], o[:, j], o], 2).reshape(-1, 4, 3))
        for S, s in ((A, -1), (B, 1)):
            for k in range(1, lados - 1):
                w = [0, k, k + 1] if s > 0 else [0, k + 1, k]
                self.tri(S[:, w], slot, color)

    # ---------------------------------------------------------- muros
    def muro(self, f, a0, a1, b0, b1, huecos=(), slot="c_estuco", color=None, c=0.0, orla=.22, jambas=True, cortes_a=(), cortes_b=(), fondo=None):
        """Paño con huecos (rectos o con arco), sus jambas y sus vueltas. orla: franja más fina alrededor de cada hueco para que la oclusión no se corra por el muro."""
        H = [h for h in huecos if h.a + h.w / 2 > a0 and h.a - h.w / 2 < a1 and h.b + h.h > b0 and h.b < b1]
        base = self.niveles
        for bits, fino in ((base & 1, True), (base & 6, False)):
            if not bits:
                continue
            A, B = {a0, a1, *cortes_a}, {b0, b1, *cortes_b}
            for h in H:
                A |= {h.a - h.w / 2, h.a + h.w / 2}
                B |= {h.b, h.b + h.h, h.b + h.h - h.flecha}
                if fino and orla:
                    A |= {h.a - h.w / 2 - orla, h.a + h.w / 2 + orla}
                    B |= {h.b - orla, h.b + h.h + orla}
            if fino:
                for v, X in ((b1 - .35, B), (b0 + .5, B)):
                    X.add(v)
            A, B = (_limpia(X, x0, x1) for X, x0, x1 in ((A, a0, a1), (B, b0, b1)))
            ca, cb = (A[1:] + A[:-1]) / 2, (B[1:] + B[:-1]) / 2
            vacio = np.zeros((len(cb), len(ca)), bool)
            for h in H:
                vacio |= ((np.abs(ca - h.a) < h.w / 2)[None] & ((cb > h.b) & (cb < h.b + h.h))[:, None])
            j, i = np.nonzero(~vacio)
            self.niveles = bits
            self.cuad(f.p(np.stack([A[i], A[i + 1], A[i + 1], A[i]], 1), np.stack([B[j], B[j], B[j + 1], B[j + 1]], 1), c), slot, color, marco=f)
            for h in H:
                if h.flecha > 1e-4:                                  # enjutas del arco
                    q = h.arco(20 if fino else 8)
                    x = np.unique(np.round(np.concatenate([q[:, 0], A[(A > h.a - h.w / 2) & (A < h.a + h.w / 2)]]), 6))
                    y = np.interp(x, q[:, 0], q[:, 1]) if h.flecha <= h.w / 2 + 1e-6 else np.interp(x, *_sube(q))
                    arr = h.b + h.h
                    self.cuad(f.p(np.stack([x[:-1], x[1:], x[1:], x[:-1]], 1), np.stack([y[:-1], y[1:], np.full(len(x) - 1, arr), np.full(len(x) - 1, arr)], 1), c), slot, color, marco=f)
            self.niveles = base
        if jambas:
            with self.en(0, 1):
                for h in H:
                    self.jambas(f, h, slot, color, c)
        if fondo:
            for h in H:
                self.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, c - h.prof, fondo)

    def jambas(self, f, h, slot, color=None, c=0.0):
        """Las caras del grueso del muro alrededor de un hueco."""
        s, col = h.jamba or slot, h.color_jamba or color
        w, p, y = h.w / 2, c - h.prof, h.b + h.h - h.flecha
        L, R = h.a - w, h.a + w
        self.cuad([f.p([L, L, L, L], [h.b, h.b, y, y], [p, c, c, p])[[1, 0, 3, 2]], f.p([R, R, R, R], [h.b, h.b, y, y], [c, p, p, c])[[1, 0, 3, 2]], f.p([L, R, R, L], [h.b] * 4, [c, c, p, p])], s, col, marco=f)
        q = h.arco(14)
        P = f.p(np.stack([q[1:, 0], q[:-1, 0], q[:-1, 0], q[1:, 0]], 1), np.stack([q[1:, 1], q[:-1, 1], q[:-1, 1], q[1:, 1]], 1), np.array([c, c, p, p]))
        self.cuad(P, s, col, marco=f)

    # ---------------------------------------------------------- ventanas
    def cristal(self, f, a0, a1, b0, b1, c, caja, slot="c_ventana", cortina=None, contorno=None):
        """Una luna. caja = (a0, a1, b0, b1) de la ventana entera, para que lo de detrás siga de una hoja a otra. cortina = (tipo, cuánto) o None al azar."""
        t, k = cortina if cortina else self.cortina()
        A0, A1, B0, B1 = caja
        col = np.array([_fijo(f.p((A0 + A1) / 2, B0)), CORTINAS[t], k])
        uv = lambda a, b: np.stack([(a - A0) / max(A1 - A0, 1e-6), 1 - (b - B0) / max(B1 - B0, 1e-6)], -1)
        if contorno is None:
            a, b = np.array([a0, a1, a1, a0]), np.array([b0, b0, b1, b1])
            self.cuad([f.p(a, b, c)], slot, UV=[uv(a, b)], C=np.broadcast_to(col, (4, 3)))
        else:
            q = np.asarray(contorno, float)
            T = triangular(q)
            self.tri(f.p(q[:, 0], q[:, 1], c)[T], slot, UV=uv(q[:, 0], q[:, 1])[T], C=np.broadcast_to(col, (len(T), 3, 3)))

    def cortina(self):
        """Lo que hay detrás del vidrio en 1980, al azar: visillos, cortinas a los lados, persiana de lamas, estor o nada."""
        t = self.azar.choice(["nada", "visillo", "cortinas", "estor", "lamas"], p=[.18, .30, .20, .20, .12])
        return str(t), float({"nada": 0, "visillo": self.azar.uniform(.55, 1), "cortinas": self.azar.uniform(.15, .45), "estor": self.azar.uniform(.12, .75), "lamas": self.azar.uniform(.3, 1)}[str(t)])

    def aro(self, f, a0, a1, b0, b1, g, c0, c1, slot, color, abajo=None, arriba=None):
        """Bastidor rectangular de grueso g entre las profundidades c1 (atrás) y c0 (delante), sin las caras que tapa el muro."""
        ab, ar = g if abajo is None else abajo, g if arriba is None else arriba
        x0, x1, y0, y1 = a0 + g, a1 - g, b0 + ab, b1 - ar
        self.cuad([f.p([a0, a1, x1, x0], [b0, b0, y0, y0], c0), f.p([a1, a1, x1, x1], [b0, b1, y1, y0], c0), f.p([a1, a0, x0, x1], [b1, b1, y1, y1], c0), f.p([a0, a0, x0, x0], [b1, b0, y0, y1], c0),
                   f.p([x0, x1, x1, x0], [y0] * 4, [c0, c0, c1, c1]), f.p([x1, x1, x1, x1], [y0, y1, y1, y0], [c0, c0, c1, c1]), f.p([x1, x0, x0, x1], [y1] * 4, [c0, c0, c1, c1]), f.p([x0, x0, x0, x0], [y1, y0, y0, y1], [c0, c0, c1, c1])],
                  slot, color, marco=f)
        return x0, x1, y0, y1

    def ventana(self, f, h, tipo="guillotina", color="#e4ddcf", slot="c_pintura", paneles=(1, 1), paneles_abajo=None, cuerpos=None, tipos=None, montante=0.0, marco=.055, hoja=.045, cortina=None, c=0.0, reparto=.5, vidrio="c_ventana"):
        """Ventana completa dentro de un hueco.
        tipo: guillotina (dos hojas, la de abajo detrás) | fija | abatible (dos hojas) | corredera (aluminio) | ninguna.  paneles = (columnas, filas) de cada hoja; paneles_abajo, si la de abajo es distinta.
        cuerpos: anchos relativos separados por maineles, p. ej. (1, 2, 1); tipos: el tipo de cada cuerpo.  montante: alto del cristal fijo de arriba.  reparto: parte del alto que ocupa la hoja de abajo."""
        z = c - h.prof
        a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
        caja = (a0, a1, b0, b1)
        cort = cortina or self.cortina()
        with self.en(2):                                             # de lejos: solo la luna, casi a ras
            if h.flecha > 1e-4:
                self.cristal(f, 0, 0, 0, 0, c - .06, caja, vidrio, cort, np.vstack([[a0, b0], [a1, b0], h.arco(6)[::-1]]))
            else:
                self.cristal(f, a0, a1, b0, b1, c - .06, caja, vidrio, cort)
        ar = h.flecha if h.flecha > 1e-4 else 0.0
        if ar:                                                       # tímpano: bastidor curvo y luna de medio punto
            q = h.arco(14)
            w2 = (h.w - 2 * marco) / h.w
            cen = np.array([h.a, b1 - ar])
            qi = cen + (q - cen) * [w2, (ar - marco) / ar]
            with self.en(0, 1):
                self.cuad(f.p(np.stack([q[1:, 0], q[:-1, 0], qi[:-1, 0], qi[1:, 0]], 1), np.stack([q[1:, 1], q[:-1, 1], qi[:-1, 1], qi[1:, 1]], 1), z), slot, color, marco=f)
                self.cristal(f, 0, 0, 0, 0, z - .03, caja, vidrio, cort, np.vstack([[qi[0, 0], b1 - ar], [qi[-1, 0], b1 - ar], qi[::-1][1:-1]]))
            with self.en(0):
                self.cuad(f.p(np.stack([qi[1:, 0], qi[:-1, 0], qi[:-1, 0], qi[1:, 0]], 1), np.stack([qi[1:, 1], qi[:-1, 1], qi[:-1, 1], qi[1:, 1]], 1), np.array([z, z, z - .05, z - .05])), slot, color, marco=f)
                self.caja(f, a0, a1, b1 - ar - marco / 2, b1 - ar + marco / 2, z - .05, z + .01, slot, color)
            b1 -= ar
        with self.en(0, 1):
            x0, x1, y0, y1 = self.aro(f, a0, a1, b0, b1, marco, z, z - .09, slot, color)
            if montante:
                y1 -= montante
                self.caja(f, x0, x1, y1, y1 + marco * .8, z - .06, z + .004, slot, color)
                self._hoja(f, x0, x1, y1 + marco * .8, b1 - marco, z - .03, hoja * .6, (max(1, paneles[0]), 1), slot, color, caja, cort, vidrio)
            cu = np.asarray(cuerpos or (1,), float)
            lim = x0 + (x1 - x0) * np.concatenate([[0], np.cumsum(cu)]) / cu.sum()
            for i in range(len(cu)):
                l, r = lim[i] + (.035 if i else 0), lim[i + 1] - (.035 if i < len(cu) - 1 else 0)
                if i:
                    self.caja(f, lim[i] - .035, lim[i] + .035, y0, y1, z - .08, z + .008, slot, color)
                t = tipos[i] if tipos else tipo
                pa = paneles if not isinstance(paneles[0], (tuple, list)) else paneles[i]
                if t == "guillotina":
                    ym = y0 + (y1 - y0) * reparto
                    self._hoja(f, l, r, ym - .02, y1, z - .012, hoja, pa, slot, color, caja, cort, vidrio)
                    self._hoja(f, l, r, y0, ym + .02, z - .050, hoja, paneles_abajo or pa, slot, color, caja, cort, vidrio, abajo=hoja * 1.6)
                elif t == "abatible":
                    mi = (l + r) / 2
                    self._hoja(f, l, mi - .004, y0, y1, z - .015, hoja, pa, slot, color, caja, cort, vidrio, abajo=hoja * 1.5)
                    self._hoja(f, mi + .004, r, y0, y1, z - .015, hoja, pa, slot, color, caja, cort, vidrio, abajo=hoja * 1.5)
                elif t == "corredera":
                    mi = (l + r) / 2
                    self._hoja(f, l, mi + .02, y0, y1, z - .02, hoja * .7, (1, 1), slot, color, caja, cort, vidrio)
                    self._hoja(f, mi - .02, r, y0, y1, z - .05, hoja * .7, (1, 1), slot, color, caja, cort, vidrio)
                elif t == "fija":
                    self._hoja(f, l, r, y0, y1, z - .02, hoja * .5, pa, slot, color, caja, cort, vidrio)

    def _hoja(self, f, a0, a1, b0, b1, c, g, paneles, slot, color, caja, cort, vidrio, abajo=None):
        with self.en(0):
            x0, x1, y0, y1 = self.aro(f, a0, a1, b0, b1, g, c, c - .035, slot, color, abajo=abajo)
            nx, ny = paneles
            L = [(x0 + (x1 - x0) * i / nx - .010, x0 + (x1 - x0) * i / nx + .010, y0, y1, c - .03, c - .006) for i in range(1, nx)]
            L += [(x0, x1, y0 + (y1 - y0) * j / ny - .010, y0 + (y1 - y0) * j / ny + .010, c - .03, c - .008) for j in range(1, ny)]
            self.cajas(f, L, slot, color)
            self.cristal(f, x0, x1, y0, y1, c - .022, caja, vidrio, cort)
        with self.en(1):
            self.cristal(f, a0 + g, a1 - g, b0 + g, b1 - g, c - .02, caja, vidrio, cort)
            z = c - .004
            self.cuad([f.p([a0, a1, a1 - g, a0 + g], [b0, b0, b0 + g, b0 + g], z), f.p([a1, a1, a1 - g, a1 - g], [b0, b1, b1 - g, b0 + g], z), f.p([a1, a0, a0 + g, a1 - g], [b1, b1, b1 - g, b1 - g], z), f.p([a0, a0, a0 + g, a0 + g], [b1, b0, b0 + g, b1 - g], z)], slot, color, marco=f)

    def puerta(self, f, h, hojas=1, color="#4a3222", slot="c_madera", paneles=((.12, .42, 0), (.50, .94, 1)), montante=0.0, marco=.07, color_marco=None, slot_marco=None, tirador="c_bronce", c=0.0, hoja_g=.10):
        """Puerta de cuarterones dentro de un hueco. paneles: (de, a, vidrio) en fracción del alto de la hoja, de abajo arriba. montante: alto del cristal de arriba."""
        z = c - h.prof
        a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h - h.flecha
        sm, cm = slot_marco or slot, color_marco or color
        if h.flecha > 1e-4:
            q = h.arco(14)
            self.cristal(f, 0, 0, 0, 0, z - .02, (a0, a1, b1, b1 + h.flecha), cortina=("nada", 0), contorno=np.vstack([[a0, b1], [a1, b1], q[::-1][1:-1]]))
            self.caja(f, a0, a1, b1 - marco, b1, z - .05, z + .01, sm, cm)
        with self.en(2):
            self.plano(f, a0, a1, b0, b1, c - .06, slot, color)
        with self.en(0, 1):
            x0, x1, _, y1 = self.aro(f, a0, a1, b0, b1, marco, z, z - .09, sm, cm, abajo=.02)
            y0 = b0 + .02
            if montante:
                y1 -= montante
                self.caja(f, x0, x1, y1, y1 + marco, z - .06, z + .005, sm, cm)
                self.cristal(f, x0, x1, y1 + marco, b1 - marco, z - .03, (x0, x1, y1, b1), cortina=("nada", 0))
            an = (x1 - x0) / hojas
            for i in range(hojas):
                l, r = x0 + an * i + .004, x0 + an * (i + 1) - .004
                zc = z - .02
                H = y1 - y0
                hu = [Hueco((l + r) / 2, y0 + H * p, r - l - 2 * hoja_g, H * (q_ - p), prof=.018) for p, q_, _ in paneles]
                self.muro(f, l, r, y0, y1, hu, slot, color, c=zc, orla=0)
                for x, (_, _, v) in zip(hu, paneles):
                    L, R = x.a - x.w / 2, x.a + x.w / 2
                    if v:
                        self.cristal(f, L, R, x.b, x.b + x.h, zc - .018, (L, R, x.b, x.b + x.h), cortina=("visillo", .9) if v == 2 else ("nada", 0))
                    else:
                        g = min(.045, x.w * .2)
                        with self.en(0):
                            self.plano(f, L, R, x.b, x.b + x.h, zc - .018, slot, color)
                            self.cajas(f, [(L + .012, R - .012, x.b + .012, x.b + x.h - .012, zc - .018, zc - .002)], slot, color, bisel=min(.014, g / 3))
                        with self.en(1):
                            self.plano(f, L, R, x.b, x.b + x.h, zc - .018, slot, color)
                if tirador:
                    with self.en(0):
                        lado = r - hoja_g * .5 if (i == 0) else l + hoja_g * .5
                        p = f.p(lado, y0 + 1.02, zc)
                        self.barras([p, p + f.n * .045], [p + f.n * .045, p + f.n * .062], [.018, .055], tirador, lados=8)
                        self.cajas(f, [(lado - .022, lado + .022, y0 + .92, y0 + 1.12, zc, zc + .006)], tirador)
                        self.cajas(f, [(l + .02, r - .02, y0 + .02, y0 + .20, zc, zc + .004)], tirador)

    def escaparate(self, f, h, color="#3a3632", slot="c_pintura", lunas=1, zocalo=.5, slot_zocalo="c_azulejo", color_zocalo="#3d4a44", montante=.5, marco=.05, c=0.0, cortina=("nada", 0)):
        """Escaparate de tienda: zócalo, lunas grandes y banda de cristal alta."""
        a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
        z = c - h.prof
        if zocalo:
            self.caja(f, a0, a1, b0, b0 + zocalo, z - .1, z + .02, slot_zocalo, color_zocalo)
            with self.en(0, 1):
                self.caja(f, a0, a1, b0 + zocalo, b0 + zocalo + .05, z - .1, z + .05, slot, color)
        y0, y1 = b0 + zocalo + (.05 if zocalo else 0), b1 - (montante + marco if montante else 0)
        an = (a1 - a0) / lunas
        L = [(a0, a1, b1 - marco, b1, z - .06, z)] + [(a0 + an * i - marco / 2, a0 + an * i + marco / 2, y0, b1, z - .06, z + .004) for i in range(1, lunas)] + [(a0, a0 + marco, y0, b1, z - .06, z), (a1 - marco, a1, y0, b1, z - .06, z), (a0, a1, y0, y0 + marco, z - .06, z)]
        if montante:
            L.append((a0, a1, y1, y1 + marco, z - .06, z + .006))
        with self.en(0, 1):
            self.cajas(f, L, slot, color)
        for i in range(lunas):
            l, r = a0 + an * i, a0 + an * (i + 1)
            self.cristal(f, l, r, y0, y1, z - .03, (l, r, y0, y1), "c_escaparate", cortina)
            if montante:
                self.cristal(f, l, r, y1 + marco, b1, z - .03, (l, r, y1, b1), "c_ventana", ("visillo", .4))

    # ---------------------------------------------------------- molduras
    def barrido(self, Q, eje, perfil, slot, color=None, cerrado=False, tapas=True, suave=38, marco=None):
        """Perfil (lateral, eje) llevado por un camino con ingletes. El lateral es camino x eje: hacia fuera si el camino va de izquierda a derecha y eje es la vertical."""
        Q, eje, perfil = np.asarray(Q, float), np.asarray(eje, float), np.asarray(perfil, float)
        S = np.roll(Q, -1, 0) - Q if cerrado else np.diff(Q, axis=0)
        l = np.linalg.norm(S, axis=1)
        d = S / l[:, None]
        lat = np.cross(d, eje)
        lat /= np.linalg.norm(lat, axis=1, keepdims=True)
        n = len(Q)
        ant = np.roll(lat, 1, 0) if cerrado else np.vstack([lat[:1], lat])[:n]
        sig = lat if cerrado else np.vstack([lat, lat[-1:]])[:n]
        co = np.einsum("ij,ij->i", ant, sig)
        mit = (ant + sig) / np.maximum(1 + co, .12)[:, None]
        V = Q[:, None] + mit[:, None] * perfil[None, :, :1] + eje * perfil[None, :, 1:2]                       # (n, k, 3)
        dp = np.diff(perfil, axis=0)
        lp = np.linalg.norm(dp, axis=1)
        np_ = np.stack([dp[:, 1], -dp[:, 0]], 1) / np.maximum(lp, 1e-9)[:, None]                                # normal de cada tramo del perfil
        ini, fin = np_.copy(), np_.copy()
        cs = math.cos(math.radians(suave))
        for j in range(1, len(np_)):
            if np_[j - 1] @ np_[j] > cs:
                m = np_[j - 1] + np_[j]
                ini[j] = fin[j - 1] = m / np.linalg.norm(m)
        m = len(S)
        i0, i1 = np.arange(m), (np.arange(m) + 1) % n
        blando = co > math.cos(math.radians(32))
        med = (ant + sig) / np.linalg.norm(ant + sig, axis=1, keepdims=True)
        L0 = np.where(blando[i0, None], med[i0], lat)
        L1 = np.where(blando[i1, None], med[i1], lat)
        ac, pc = np.concatenate([[0], np.cumsum(l)]), np.concatenate([[0], np.cumsum(lp)])
        lado = self.ficha(slot).get("lado_m", 1.0)
        P, N, UV = [], [], []
        for j in range(len(dp)):
            if lp[j] < 1e-7:
                continue
            P.append(np.stack([V[i0, j], V[i1, j], V[i1, j + 1], V[i0, j + 1]], 1))
            f = lambda L, q: L * q[0] + eje * q[1]
            N.append(np.stack([f(L0, ini[j]), f(L1, ini[j]), f(L1, fin[j]), f(L0, fin[j])], 1))
            UV.append(np.stack([np.stack([ac[:-1], np.full(m, -pc[j])], 1), np.stack([ac[1:], np.full(m, -pc[j])], 1), np.stack([ac[1:], np.full(m, -pc[j + 1])], 1), np.stack([ac[:-1], np.full(m, -pc[j + 1])], 1)], 1) / lado)
        self.cuad(np.concatenate(P), slot, color, N=np.concatenate(N), UV=np.concatenate(UV))
        if tapas and not cerrado:
            T = triangular(perfil)
            for V_, s in ((V[0], 1), (V[-1], -1)):
                X = V_[T]
                nn = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]).sum(0)
                quiero = -d[0] if s == 1 else d[-1]
                self.tri(X if nn @ quiero > 0 else X[:, ::-1], slot, color, marco=marco)

    def moldura(self, f, a0, a1, b, perfil, vuelo, alto, slot, color=None, vueltas=(0, 0), c=0.0, camino=None):
        """Moldura horizontal. vueltas: metros que dobla hacia atrás por la izquierda y la derecha (0: se corta con tapa). camino: puntos (a, c) si no es recta."""
        q = list(camino) if camino is not None else [(a0, c), (a1, c)]
        if vueltas[0]:
            q = [(q[0][0], q[0][1] - vueltas[0])] + q
        if vueltas[1]:
            q = q + [(q[-1][0], q[-1][1] - vueltas[1])]
        q = np.asarray(q, float)
        self.barrido(f.p(q[:, 0], b, q[:, 1]), f.k, escala(perfil, vuelo, alto), slot, color, marco=f)

    def cornisa(self, f, a0, a1, b, perfil=CORNISA, vuelo=.8, alto=.7, slot="c_pintura", color=None, vueltas=(0, 0), c=0.0, camino=None, dentellon=0.0, mensula=0.0):
        """Cornisa con su perfil; de lejos, un prisma. dentellon: ancho de los dientes (0, sin ellos). mensula: separación entre ménsulas."""
        with self.en(0, 1):
            self.moldura(f, a0, a1, b, perfil, vuelo, alto, slot, color, vueltas, c, camino)
        with self.en(2):
            self.moldura(f, a0, a1, b, [(0, 0), (.25, .1), (1, .55), (1, 1), (0, 1)], vuelo, alto, slot, color, vueltas, c, camino)
        if dentellon and camino is None:
            with self.en(0):
                self.dentellones(f, a0, a1, b + alto * .12, dentellon, alto * .18, vuelo * .30, slot, color, c)
        if mensula and camino is None:
            with self.en(0, 1):
                self.mensulas(f, a0, a1, b + alto * .34, mensula, vuelo * .62, alto * .5, slot, color, c)

    def dentellones(self, f, a0, a1, b, ancho, alto, vuelo, slot, color=None, c=0.0, hueco=.6):
        n = max(1, round((a1 - a0) / (ancho * (1 + hueco))))
        x = a0 + (np.arange(n) + .5) * (a1 - a0) / n
        self.cajas(f, np.column_stack([x - ancho / 2, x + ancho / 2, np.full(n, b), np.full(n, b + alto), np.full(n, c), np.full(n, c + vuelo)]), slot, color, sin=("atras", "arriba"))

    def mensulas(self, f, a0, a1, b_arriba, paso, vuelo, alto, slot, color=None, c=0.0, ancho=.14, extremos=True):
        """Ménsulas en S colgadas de b_arriba."""
        n = max(1, round((a1 - a0) / paso))
        x = np.linspace(a0 + ancho, a1 - ancho, n + 1) if extremos else a0 + (np.arange(n) + .5) * (a1 - a0) / n
        t = np.linspace(0, 1, 9)
        per = np.column_stack([vuelo * (.18 + .82 * (.5 - .5 * np.cos(np.pi * t)) ** .8), -alto + alto * t])
        per[-2:, 0] = vuelo
        con = np.vstack([[0, -alto], per, [0, 0]])
        T = triangular(con)
        for a in x:
            L, R = f.p(a - ancho / 2, b_arriba + con[:, 1], c + con[:, 0]), f.p(a + ancho / 2, b_arriba + con[:, 1], c + con[:, 0])
            self.cuad(np.stack([L[1:-2], R[1:-2], R[2:-1], L[2:-1]], 1), slot, color, marco=f)
            self.cuad([[L[0], R[0], R[1], L[1]]], slot, color, marco=f)
            for X, quiero in ((L[T], -f.u), (R[T], f.u)):
                nn = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]).sum(0)
                self.tri(X if nn @ quiero > 0 else X[:, ::-1], slot, color, marco=f)

    def recercado(self, f, h, ancho=.16, vuelo=.05, perfil=ARQUITRABE, slot="c_piedra", color=None, c=0.0, hasta_abajo=True, cerrado=False, separa=0.0):
        """Marco moldurado alrededor de un hueco, con su arco si lo tiene."""
        q = h.arco(24)[::-1]
        w = h.w / 2 + separa
        if separa and h.flecha < 1e-4:
            q = np.array([[h.a + w, h.b + h.h + separa], [h.a - w, h.b + h.h + separa]])
        abajo = [[h.a + w, h.b]], [[h.a - w, h.b]]
        Q = np.vstack([abajo[0], q, abajo[1]]) if hasta_abajo and h.h - h.flecha > 1e-4 else q
        if cerrado:
            Q = np.vstack([q, [[h.a - w, h.b - separa], [h.a + w, h.b - separa]]])
        with self.en(0, 1):
            self.barrido(f.p(Q[:, 0], Q[:, 1], c), f.n, escala(perfil, ancho, vuelo), slot, color, cerrado=cerrado, marco=f)

    def alfeizar(self, f, h, slot="c_piedra", color=None, vuelo=.07, alto=.09, orejas=.08, c=0.0):
        with self.en(0, 1):
            a0, a1 = h.a - h.w / 2 - orejas, h.a + h.w / 2 + orejas
            q = f.p([a0, a1, a1, a0], [h.b - alto, h.b - alto, h.b - alto * .25, h.b - alto * .25], c + vuelo)
            self.cuad([q, f.p([a0, a1, a1, a0], [h.b - alto * .25, h.b - alto * .25, h.b, h.b], [c + vuelo, c + vuelo, c - .02, c - .02]), f.p([a0, a1, a1, a0], [h.b - alto] * 4, [c, c, c + vuelo, c + vuelo])], slot, color, marco=f)
            for a, s in ((a0, 0), (a1, 1)):
                X = f.p([a] * 4, [h.b - alto, h.b - alto, h.b - alto * .25, h.b], [c, c + vuelo, c + vuelo, c])
                self.cuad([X if s == 0 else X[::-1]], slot, color, marco=f)

    def dintel(self, f, h, alto=.22, slot="c_piedra", color=None, vuelo=.03, orejas=.12, clave=0.0, c=0.0):
        """Dintel recto con clave opcional."""
        b = h.b + h.h
        self.caja(f, h.a - h.w / 2 - orejas, h.a + h.w / 2 + orejas, b, b + alto, c, c + vuelo, slot, color, bisel=.008)
        if clave:
            with self.en(0, 1):
                self.caja(f, h.a - clave / 2, h.a + clave / 2, b - .01, b + alto * 1.25, c, c + vuelo * 2.2, slot, color, bisel=.012)

    def fronton(self, f, a0, a1, b, alto, slot="c_piedra", color=None, vuelo=.18, grueso=.16, c=0.0, curvo=False, timpano=None):
        """Frontón triangular o curvo con su cornisa."""
        m = (a0 + a1) / 2
        if curvo:
            q = Hueco(m, b, a1 - a0, alto, flecha=alto).arco(18)
        else:
            q = np.array([[a0, b], [m, b + alto], [a1, b]])
        P = np.vstack([q, [[a1, b], [a0, b]]]) if curvo else q
        T = triangular(q[::-1])
        self.tri(f.p(q[::-1][:, 0], q[::-1][:, 1], c + vuelo * .25)[T], slot, timpano or color, marco=f)
        del P
        per = escala([(0, 0), (.0, .55), (.35, .70), (.35, .85), (1, .95), (1, 1), (0, 1)], 1, 1)
        per = [(x * grueso, y * vuelo) for x, y in per]
        self.barrido(f.p(q[:, 0], q[:, 1], c), -f.n, [(x, -y) for x, y in per][::-1], slot, color, marco=f)
        self.caja(f, a0 - .02, a1 + .02, b - grueso * .8, b, c, c + vuelo, slot, color, bisel=.01)

    # ---------------------------------------------------------- piedra
    def sillares(self, f, a0, a1, b0, b1, hilada, largo, slot, color=None, saliente=.035, junta=.022, bisel=.014, huecos=(), c=0.0, varia_=.05, traba=True):
        """Almohadillado: bloques con chaflán, cortados por los huecos. De lejos se quita (el muro sigue detrás)."""
        n = max(1, round((b1 - b0) / hilada))
        L, C = [], []
        for i in range(n):
            y0, y1 = b0 + (b1 - b0) * i / n, b0 + (b1 - b0) * (i + 1) / n
            tramos = [(a0, a1)]
            for h in huecos:
                if h.b < y1 - 1e-4 and h.b + h.h > y0 + 1e-4:
                    corte = (h.a - h.w / 2, h.a + h.w / 2)
                    if h.flecha > 1e-4 and y0 > h.b + h.h - h.flecha:
                        q = h.arco(24)
                        d = q[q[:, 1] > y0][:, 0]
                        corte = (d.min(), d.max()) if len(d) else (h.a, h.a)
                    tramos = [z for x0, x1 in tramos for z in ((x0, min(x1, corte[0])), (max(x0, corte[1]), x1)) if z[1] - z[0] > junta * 2]
            for x0, x1 in tramos:
                k = max(1, round((x1 - x0) / largo))
                paso = (x1 - x0) / k
                e = x0 + paso * np.arange(k + 1)
                if traba and i % 2 and k > 1:
                    e = np.concatenate([[x0], x0 + paso * (np.arange(k) + .5), [x1]])
                for p, q_ in zip(e[:-1], e[1:]):
                    L.append((p + junta / 2, q_ - junta / 2, y0 + junta / 2, y1 - junta / 2, c, c + saliente))
                    C.append(self.tinte(slot, color) * (1 + (self.azar.random() - .5) * 2 * varia_))
        with self.en(0, 1):
            L = np.asarray(L)
            antes = len(self.trozos)
            self.cajas(f, L, slot, color, bisel=bisel)
            C = np.clip(np.asarray(C), 0, 1)
            for t in range(antes, len(self.trozos)):
                self.trozos[t][5][:] = np.repeat(C, 2, 0)[:, None]

    def esquinas(self, f, a, b0, b1, alto=.38, largos=(.62, .40), slot="c_piedra", color=None, saliente=.03, lado=1, c=0.0, otra=None):
        """Sillares de esquina alternos. lado: 1 si crecen hacia a positivo, -1 hacia el otro. otra: el marco de la fachada contigua, para dar la vuelta."""
        n = max(1, round((b1 - b0) / alto))
        with self.en(0, 1):
            for i in range(n):
                y0, y1 = b0 + (b1 - b0) * i / n + .006, b0 + (b1 - b0) * (i + 1) / n - .006
                l, m = largos[i % 2], largos[(i + 1) % 2]
                self.caja(f, *sorted((a - lado * saliente, a + lado * l)), y0, y1, c, c + saliente, slot, color, bisel=.012)
                if otra is not None:
                    g, a2, lado2 = otra
                    self.caja(g, *sorted((a2 - lado2 * saliente, a2 + lado2 * m)), y0, y1, c, c + saliente, slot, color, bisel=.012)

    # ---------------------------------------------------------- columnas
    def torno(self, centro, perfil, slot, color=None, n=20, arco=(0, 360), marco=None, suave=40):
        """Sólido de revolución: perfil (radio, altura) de abajo arriba alrededor de la vertical que pasa por `centro` (x, y, z)."""
        per = np.asarray(perfil, float)
        f = marco or Marco(centro, (1, 0, 0))
        t = np.radians(np.linspace(arco[0], arco[1], n + 1))
        d = np.sin(t)[:, None] * f.u + np.cos(t)[:, None] * f.n                      # 0 grados: hacia fuera de la fachada
        V = np.asarray(centro, float) + d[:, None] * per[None, :, :1] + f.k * per[None, :, 1:2]
        dp = np.diff(per, axis=0)
        lp = np.linalg.norm(dp, axis=1)
        q = np.stack([dp[:, 1], -dp[:, 0]], 1) / np.maximum(lp, 1e-9)[:, None]
        ini, fin = q.copy(), q.copy()
        for j in range(1, len(q)):
            if q[j - 1] @ q[j] > math.cos(math.radians(suave)):
                m = q[j - 1] + q[j]
                ini[j] = fin[j - 1] = m / np.linalg.norm(m)
        P, N, UV = [], [], []
        L = self.ficha(slot).get("lado_m", 1.0)
        rm = max(per[:, 0].max(), .02)
        pc = np.concatenate([[0], np.cumsum(lp)])
        for j in range(len(dp)):
            if lp[j] < 1e-7:
                continue
            g = lambda D, z: D * z[0] + f.k * z[1]
            P.append(np.stack([V[:-1, j], V[1:, j], V[1:, j + 1], V[:-1, j + 1]], 1))
            N.append(np.stack([g(d[:-1], ini[j]), g(d[1:], ini[j]), g(d[1:], fin[j]), g(d[:-1], fin[j])], 1))
            UV.append(np.stack([np.stack([t[:-1] * rm, np.full(n, -pc[j])], 1), np.stack([t[1:] * rm, np.full(n, -pc[j])], 1), np.stack([t[1:] * rm, np.full(n, -pc[j + 1])], 1), np.stack([t[:-1] * rm, np.full(n, -pc[j + 1])], 1)], 1) / L)
        self.cuad(np.concatenate(P), slot, color, N=np.concatenate(N), UV=np.concatenate(UV))

    def columna(self, f, a, b, alto, radio, orden="toscano", slot="c_piedra", color=None, c=0.0, estrias=0, media=False, basa=True):
        """Columna completa: basa ática, fuste con éntasis (y estrías) y capitel toscano, jónico o corintio. c = eje de la columna respecto a la fachada."""
        arco = (-90, 90) if media else (0, 360)
        R, r = radio, radio * .84
        hb, hc = (R * 1.0 if basa else 0), R * {"toscano": 1.0, "dorico": 1.0, "jonico": 1.0, "corintio": 2.3}[orden]
        ce = f.p(a, b, c)
        with self.en(0, 1):
            if basa:
                self.caja(f, a - R * 1.38, a + R * 1.38, b, b + R * .32, c - (0 if media else R * 1.38), c + R * 1.38, slot, color, sin=("abajo",) + (("atras",) if media else ()))
        s, e = hb, alto - hc
        t = np.linspace(0, 1, 9)
        rad = np.where(t < .33, R, R - (R - r) * ((np.clip(t, .33, 1) - .33) / .67) ** 1.6)
        for niv, n in ((0, 28), (1, 14), (2, 8)):
            with self.en(niv):
                m = n if not media else n // 2
                if basa:
                    self.torno(ce, [(x * R * 1.36, R * .32 + y * R * .68) for x, y in BASA], slot, color, m, arco, f) if niv < 2 else None
                if estrias and niv == 0:
                    self._estriado(f, ce, s, e, rad, t, estrias, slot, color, arco)
                else:
                    self.torno(ce, [(x, s + (e - s) * y) for x, y in zip(rad[::1 if niv < 2 else 4], t[::1 if niv < 2 else 4])], slot, color, m, arco, f)
                if niv < 2:
                    if orden in ("toscano", "dorico"):
                        self.torno(ce, [(r, e), (r * 1.10, e + .02 * R), (r * 1.10, e + .10 * R), (r, e + .12 * R), (r, e + .42 * R), (r * 1.06, e + .44 * R), (r * 1.06, e + .50 * R)] + [(r * (1.06 + .30 * math.sin(k * math.pi / 8)), e + R * (.50 + .20 * (1 - math.cos(k * math.pi / 8)))) for k in range(1, 5)], slot, color, m, arco, f)
                        self.caja(f, a - r * 1.42, a + r * 1.42, b + e + .70 * R, b + alto, c - (0 if media else r * 1.42), c + r * 1.42, slot, color, sin=("atras",) if media else ())
                    elif orden == "jonico":
                        self.torno(ce, [(r, e), (r * 1.10, e + .03 * R), (r * 1.10, e + .12 * R), (r * 1.02, e + .14 * R), (r * 1.30, e + .45 * R)], slot, color, m, arco, f)
                        self._volutas(f, a, b + e + .52 * R, r, c, slot, color, media, niv)
                        self.caja(f, a - r * 1.36, a + r * 1.36, b + e + .82 * R, b + alto, c - (0 if media else r * 1.36), c + r * 1.36, slot, color, sin=("atras",) if media else ())
                    else:
                        self._corintio(f, a, b + e, r, hc, c, slot, color, media, niv, m, arco)
                else:
                    self.caja(f, a - r * 1.3, a + r * 1.3, b + e, b + alto, c - (0 if media else r * 1.3), c + r * 1.3, slot, color, sin=())

    def _estriado(self, f, ce, s, e, rad, t, n, slot, color, arco):
        th = np.radians(np.linspace(arco[0], arco[1], int(n * 6 * (arco[1] - arco[0]) / 360) + 1))
        fase = np.mod(th * n / (2 * math.pi), 1)
        hon = np.clip(np.sin(np.clip((fase - .10) / .80, 0, 1) * math.pi), 0, 1) ** .8
        d = np.sin(th)[:, None] * f.u + np.cos(th)[:, None] * f.n
        T = np.concatenate([[0, .012], t[1:-1], [.988, 1]])
        RR = np.interp(T, t, rad)
        ce_ = np.where((T < .011) | (T > .989), 0, 1.0)
        RT = RR[None] * (1 - .085 * hon[:, None] * ce_[None])
        V = ce + d[:, None] * RT[..., None] + f.k * (s + (e - s) * T)[None, :, None]
        F = []
        m = len(T)
        for i in range(len(th) - 1):
            for j in range(m - 1):
                A, B = i * m + j, (i + 1) * m + j
                F += [(A, B, B + 1), (A, B + 1, A + 1)]
        self.malla_suelta(V.reshape(-1, 3), F, slot, color, suave=55, marco=f)

    def _volutas(self, f, a, b, r, c, slot, color, media, niv):
        """Volutas jónicas: espiral en relieve sobre su rodillo, a los dos lados y por las dos caras."""
        for lado in (-1, 1):
            x = a + lado * r * 1.12
            for cara in ((1,) if media else (1, -1)):
                z = c + cara * r * 1.02
                self.torno(f.p(x, b, z), [(r * .44, 0)], slot, color, 3, (0, 1), f) if False else None
                n = 40 if niv == 0 else 14
                t = np.linspace(0, 2.6 * 2 * math.pi if niv == 0 else 2 * math.pi, n)
                q = (r * .44) * np.exp(-t * (.115 if niv == 0 else 0))
                g = f if cara > 0 else Marco(f.o, -f.u)
                xl, zl = (x, z) if cara > 0 else (-x, -z)
                s = lado * cara
                Q = np.column_stack([xl + s * q * np.sin(t), b + q * np.cos(t)])
                if s < 0:
                    Q = Q[::-1]
                P = g.p(Q[:, 0], Q[:, 1], zl - .02 * r)
                w = r * .075
                self.barrido(P, g.n, [(w, 0), (w, w * 1.2), (w * .4, w * 1.9), (-w * .4, w * 1.9), (-w, w * 1.2), (-w, 0)], slot, color, tapas=False, marco=g)
                T = np.linspace(0, 2 * math.pi, 15)[:-1]
                di = g.p(xl + r * .44 * np.cos(T), b + r * .44 * np.sin(T), zl - .015 * r)
                self.tri(di[triangular(np.column_stack([np.cos(T), np.sin(T)]))], slot, color, marco=g)
            y = f.p(x, b, c - (0 if media else r * 1.02))
            self.barras([y], [f.p(x, b, c + r * 1.02)], r * .84, slot, color, 12)

    def _corintio(self, f, a, b, r, alto, c, slot, color, media, niv, m, arco):
        """Campana, dos coronas de hojas, caulículos y ábaco cóncavo."""
        ce = f.p(a, b, c)
        self.torno(ce, [(r, 0), (r * 1.10, .02 * alto), (r * 1.10, .06 * alto), (r * .98, .08 * alto), (r * .98, .55 * alto), (r * 1.18, .86 * alto)], slot, color, m, arco, f)
        self.caja(f, a - r * 1.42, a + r * 1.42, b + .88 * alto, b + alto, c - (0 if media else r * 1.42), c + r * 1.42, slot, color, sin=("atras",) if media else (), bisel=.02 * alto)
        filas = ((.07, .42, 0, 1.0), (.07, .68, .5, 1.05)) if niv == 0 else ((.07, .55, 0, 1.0),)
        for y0, y1, fase, abre in filas:
            for k in range(8):
                g = math.radians((k + fase) * 45)
                if media and math.cos(g) < -.05:
                    continue
                self.hoja(ce + f.k * y0 * alto, f.u * math.sin(g) + f.n * math.cos(g), r * abre, (y1 - y0) * alto, r * .80, slot, color, fina=niv == 0)
        for k in range(4):
            g = math.radians(45 + 90 * k)
            if media and math.cos(g) < 0:
                continue
            self.hoja(ce + f.k * .5 * alto, f.u * math.sin(g) + f.n * math.cos(g), r * 1.05, .40 * alto, r * .42, slot, color, fina=niv == 0, vuelta=1.9)

    def hoja(self, base, fuera, radio, alto, ancho, slot, color=None, fina=True, vuelta=1.0):
        """Hoja de acanto pegada a un cilindro: sube, se despega y vuelve la punta."""
        ny, nx = (9, 7) if fina else (4, 3)
        v, u = np.linspace(0, 1, ny), np.linspace(-1, 1, nx)
        V_, U = np.meshgrid(v, u, indexing="ij")
        an = ancho * (.78 + .30 * np.sin(np.pi * np.clip(V_ * .9 + .05, 0, 1))) * (1 - .55 * V_ ** 3) * (1 + (.10 * np.cos(V_ * 6 * np.pi) * np.abs(U) if fina else 0))
        sale = radio + alto * (.05 + .42 * vuelta * np.clip(V_ - .55, 0, 1) ** 1.6 * 2.2) + .10 * ancho * (1 - np.abs(U)) * np.abs(np.cos(U * np.pi * 1.5))
        sube = alto * (np.sin(np.clip(V_, 0, .9) / .9 * np.pi / 2 * .98) - np.clip(V_ - .85, 0, 1) * 1.5)
        lat = np.cross(np.array([0, 0, 1.0]), fuera)
        P = np.asarray(base) + fuera * (sale - .10 * ancho * U ** 2)[..., None] + lat * (U * an / 2)[..., None] + np.array([0, 0, 1.0]) * sube[..., None]
        F = [(i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1) for i in range(ny - 1) for j in range(nx - 1)] + [(i * nx + j, (i + 1) * nx + j + 1, (i + 1) * nx + j) for i in range(ny - 1) for j in range(nx - 1)]
        self.malla_suelta(P.reshape(-1, 3), F, slot, color, suave=70)

    def pilastra(self, f, a0, a1, b0, b1, vuelo=.10, slot="c_piedra", color=None, basa=.25, capitel=.30, c=0.0, estrias=0):
        """Pilastra con basa y capitel moldurados."""
        self.caja(f, a0, a1, b0 + basa * .8, b1 - capitel * .8, c, c + vuelo, slot, color, sin=("atras", "arriba", "abajo"))
        cam = lambda e: [(a0 - e, c), (a0 - e, c + vuelo + e), (a1 + e, c + vuelo + e), (a1 + e, c)]
        with self.en(0, 1):
            self.barrido(f.p([q[0] for q in cam(0)], b0, [q[1] for q in cam(0)]), f.k, escala([(1, 0), (1, .35)] + gola(1, .35, .0, 1, 4, True), vuelo * .5, basa), slot, color, tapas=False, marco=f)
            self.barrido(f.p([q[0] for q in cam(0)], b1 - capitel, [q[1] for q in cam(0)]), f.k, escala([(0, 0), (.25, 0), (.25, .15), (0, .18), (0, .40)] + gola(0, .40, .9, .80, 4, False) + [(1, .80), (1, 1), (0, 1)], vuelo * .7, capitel), slot, color, tapas=False, marco=f)
        with self.en(2):
            self.caja(f, a0 - vuelo * .4, a1 + vuelo * .4, b1 - capitel, b1, c, c + vuelo * 1.4, slot, color)
        if estrias:
            with self.en(0):
                w = (a1 - a0) / (estrias * 2 + 1)
                self.cajas(f, [(a0 + w * (2 * i + 1), a0 + w * (2 * i + 2), b0 + basa * 1.3, b1 - capitel * 1.3, c + vuelo - .001, c + vuelo + .012) for i in range(estrias)], slot, color, bisel=.005)

    # ---------------------------------------------------------- barandas, verjas y hierros
    def balaustrada(self, f, a0, a1, b, alto=.95, paso=.20, slot="c_piedra", color=None, c=0.0, grueso=.24, pedestales=0.0, radio=.065):
        """Balaustres torneados entre zócalo y pasamanos. pedestales: separación entre machones (0, solo en los extremos no lleva)."""
        z, p = alto * .14, alto * .14
        with self.en(0, 1, 2):
            self.caja(f, a0, a1, b, b + z, c - grueso / 2, c + grueso / 2, slot, color, sin=("abajo",))
            self.caja(f, a0, a1, b + alto - p, b + alto, c - grueso / 2 - .02, c + grueso / 2 + .02, slot, color, sin=(), bisel=.012)
        mach = np.linspace(a0, a1, max(1, round((a1 - a0) / pedestales)) + 1) if pedestales else np.array([])
        for x in mach:
            self.caja(f, max(a0, x - grueso / 2), min(a1, x + grueso / 2), b, b + alto, c - grueso / 2 - .01, c + grueso / 2 + .01, slot, color, sin=("abajo",))
        n = max(1, round((a1 - a0) / paso))
        xs = a0 + (np.arange(n) + .5) * (a1 - a0) / n
        if len(mach):
            xs = xs[np.min(np.abs(xs[:, None] - mach[None]), 1) > grueso * .75]
        h = alto - z - p
        per = [(.62, 0), (.62, .07), (.40, .10), (.52, .16), (.98, .30), (1, .36), (.86, .46), (.46, .66), (.36, .78), (.50, .84), (.42, .88), (.64, .93), (.64, 1)]
        per1 = [(.6, 0), (1, .34), (.4, .78), (.62, 1)]
        for x in xs:
            ce = f.p(x, b + z, c)
            with self.en(0):
                self.torno(ce, [(r * radio, y * h) for r, y in per], slot, color, 10, marco=f)
            with self.en(1):
                self.torno(ce, [(r * radio, y * h) for r, y in per1], slot, color, 5, marco=f)
        with self.en(2):
            self.plano(f, a0, a1, b + z, b + alto - p, c, slot, "#5c574f")

    def verja(self, f, a0, a1, b, alto, paso=.12, barra=.018, slot="c_hierro", color=None, c=0.0, puntas=True, postes=0.0, travesanos=(.12, .92)):
        n = max(1, round((a1 - a0) / paso))
        x = a0 + (np.arange(n + 1)) * (a1 - a0) / n
        with self.en(0):
            self.barras(f.p(x, b, c), f.p(x, b + alto, c), barra, slot, color)
            if puntas:
                self.barras(f.p(x, b + alto, c), f.p(x, b + alto + .07, c), .010, slot, color)
        with self.en(1):
            self.barras(f.p(x[::2], b, c), f.p(x[::2], b + alto, c), barra * 1.4, slot, color)
        with self.en(2):
            self.barras(f.p(x[::6], b, c), f.p(x[::6], b + alto, c), barra * 2.4, slot, color)
        for t in travesanos:
            self.barras(f.p(a0, b + alto * t, c), f.p(a1, b + alto * t, c), barra * 1.5, slot, color)
        if postes:
            y = np.linspace(a0, a1, max(1, round((a1 - a0) / postes)) + 1)
            self.barras(f.p(y, b, c), f.p(y, b + alto * 1.06, c), barra * 3, slot, color)

    def escalera_incendios(self, f, a0, a1, pisos, vuelo=.95, slot="c_hierro", color="#1d1f1e", baranda=.92, lado=1, suelta=True, c=0.0):
        """Escalera de incendios de San Francisco: plataforma de pletinas en cada piso, baranda, escala inclinada entre pisos y la de caída abajo. pisos = cotas b de las plataformas."""
        with self.en(0, 1):
            for i, b in enumerate(pisos):
                self.cajas(f, [(a0, a1, b - .06, b, c + .02, c + .05), (a0, a1, b - .06, b, c + vuelo - .03, c + vuelo), (a0, a0 + .03, b - .06, b, c, c + vuelo), (a1 - .03, a1, b - .06, b, c, c + vuelo)], slot, color, sin=())
                with self.en(0):
                    y = np.arange(c + .10, c + vuelo - .04, .065)
                    self.cajas(f, np.column_stack([np.full(len(y), a0), np.full(len(y), a1), np.full(len(y), b - .012), np.full(len(y), b), y, y + .032]), slot, color, sin=("lados",))
                    x = np.arange(a0, a1 + .001, .115)
                    self.barras(f.p(x, b, c + vuelo - .015), f.p(x, b + baranda, c + vuelo - .015), .012, slot, color)
                    z = np.arange(c + .1, c + vuelo - .05, .115)
                    for s in (a0 + .015, a1 - .015):
                        self.barras(f.p(s, b, z), f.p(s, b + baranda, z), .012, slot, color)
                with self.en(1):
                    self.cuad([f.p([a0, a1, a1, a0], [b] * 4, [c + vuelo, c + vuelo, c, c]), f.p([a0, a1, a1, a0], [b - .02] * 4, [c, c, c + vuelo, c + vuelo])], slot, "#262827", marco=f)
                for h in (baranda, baranda * .5):
                    p = f.p([a0 + .015, a0 + .015, a1 - .015, a1 - .015], b + h, [c, c + vuelo - .015, c + vuelo - .015, c])
                    self.barras(p[:-1], p[1:], .026 if h == baranda else .016, slot, color)
                self.barras(f.p([a0 + .04, a1 - .04], b - .55, c), f.p([a0 + .04, a1 - .04], b - .05, c + vuelo - .06), .03, slot, color)
                if i + 1 < len(pisos):
                    y0, y1 = b, pisos[i + 1]
                    x0, x1 = (a0 + .35, a1 - .55) if lado > 0 else (a1 - .35, a0 + .55)
                    for w in (c + .30, c + .72):
                        self.barras(f.p(x0, y0, w), f.p(x1, y1, w), .05, slot, color)
                    with self.en(0):
                        t = np.linspace(.04, .98, max(3, round((y1 - y0) / .23)))
                        self.barras(f.p(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, c + .30), f.p(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, c + .72), .05, slot, color)
                    lado = -lado
            if suelta and len(pisos):
                b = pisos[0]
                x = a0 + .30 if lado < 0 else a1 - .30
                for d in (-.2, .2):
                    self.barras(f.p(x + d, b + .9, c + vuelo * .5), f.p(x + d, b - 1.9, c + vuelo * .5), .035, slot, color)
                with self.en(0):
                    y = np.arange(b - 1.8, b + .85, .30)
                    self.barras(f.p(x - .2, y, c + vuelo * .5), f.p(x + .2, y, c + vuelo * .5), .022, slot, color)
        with self.en(2):
            for b in pisos:
                self.caja(f, a0, a1, b - .06, b + .02, c, c + vuelo, slot, color, sin=())
                self.caja(f, a0, a1, b + baranda - .05, b + baranda, c + vuelo - .05, c + vuelo, slot, color, sin=())

    def bajante(self, f, a, b0, b1, slot="c_pintura", color="#8a8478", c=0.0, d=.10):
        with self.en(0, 1):
            self.barras(f.p(a, b0, c + d * .7), f.p(a, b1, c + d * .7), d, slot, color, 8)
        with self.en(0):
            y = np.arange(b0 + .5, b1, 2.4)
            self.cajas(f, np.column_stack([np.full(len(y), a - d * .75), np.full(len(y), a + d * .75), y, y + .04, np.full(len(y), c), np.full(len(y), c + d * 1.28)]), slot, color)

    # ---------------------------------------------------------- peldaños, miradores, volúmenes
    def escalones(self, f, a0, a1, b0, b1, huella=.30, slot="c_granito", color=None, c0=0.0, n=None, lados=True, vuelo=.02):
        """Peldaños que suben desde la calle (c grande) hasta la fachada (c0). Devuelve la c donde arrancan."""
        n = n or max(1, round((b1 - b0) / .165))
        t = (b1 - b0) / n
        c1 = c0 + n * huella
        L = [(a0, a1, b0 + t * i, b0 + t * (i + 1), c0, c1 - huella * i + (vuelo if i else 0)) for i in range(n)]
        self.cajas(f, L, slot, color, sin=("atras", "abajo") + (() if lados else ("lados",)), bisel=.008)
        return c1

    def mirador(self, f, a0, a1, vuelo, chaflan=None, giro=45):
        """Marcos de las tres caras de un mirador poligonal: [(Marco, ancho), ...] de izquierda a derecha, y su planta [(a, c)]. chaflan: lo que ocupa en la fachada cada cara oblicua."""
        q = chaflan if chaflan is not None else vuelo / math.tan(math.radians(giro))
        pl = [(a0, 0.0), (a0 + q, vuelo), (a1 - q, vuelo), (a1, 0.0)]
        P = [f.p(a, 0, c) for a, c in pl]
        return [(Marco(p, r - p), float(np.linalg.norm(r - p))) for p, r in zip(P[:-1], P[1:])], pl

    def tapa(self, f, planta, b, slot, color=None, abajo=False):
        """Polígono horizontal con planta (a, c) a la altura b: techo, o suelo volado si abajo=True."""
        q = np.asarray(planta, float)
        T = triangular(q)
        P = f.p(q[:, 0], b, q[:, 1])[T]
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]).sum(0)[2]
        self.tri(P if (n > 0) != abajo else P[:, ::-1], slot, color, marco=f)

    def prisma(self, poligono, z0, z1, slot, color=None, tapa=True, slot_tapa=None, color_tapa=None):
        """Volumen recto sobre un polígono (x, y) del mundo."""
        for g, l in marcos_de(poligono, z0):
            self.plano(g, 0, l, 0, z1 - z0, 0, slot, color)
        if tapa:
            p = np.asarray(poligono, float)[:, :2]
            p = p[:-1] if np.allclose(p[0], p[-1]) else p
            T = triangular(p)
            self.tri(np.column_stack([p, np.full(len(p), z1)])[T], slot_tapa or slot, color_tapa or color)

    def toldo(self, f, a0, a1, b, vuelo, caida, faldon=.22, slot="c_lona", color="#23402f", c=0.0, laterales=True, tubo="c_acero"):
        """Toldo de lona inclinado con faldón y estructura de tubo."""
        b1 = b - caida
        q = lambda X: self.cuad([X, np.asarray(X)[::-1]], slot, color, marco=f)
        n = max(1, round((a1 - a0) / 1.1))
        e = np.linspace(a0, a1, n + 1)
        for x0, x1 in zip(e[:-1], e[1:]):
            m, pa = (x0 + x1) / 2, .012
            q(f.p([x0, m, m, x0], [b1, b1 - pa, b - pa * .3, b], [c + vuelo, c + vuelo, c, c]))
            q(f.p([m, x1, x1, m], [b1 - pa, b1, b, b - pa * .3], [c + vuelo, c + vuelo, c, c]))
            q(f.p([x0, x1, x1, x0], [b1 - faldon, b1 - faldon, b1, b1], c + vuelo))
        if laterales:
            for a in (a0, a1):
                X = f.p([a, a, a], [b1, b1, b], [c, c + vuelo, c])
                self.tri([X, X[::-1]], slot, color, marco=f)
                q(f.p([a] * 4, [b1 - faldon, b1 - faldon, b1, b1], [c, c + vuelo, c + vuelo, c]))
        with self.en(0):
            self.barras(f.p([a0, a0, a1], b1 - .01, [c, c + vuelo, c + vuelo]), f.p([a0, a1, a1], b1 - .01, [c + vuelo, c + vuelo, c]), .028, tubo, lados=6)

    def cubierta_laser(self, poligono, slot="c_cubierta", color=None, peto=0.0, slot_peto="c_estuco", color_peto=None, slot_casetas="c_pintura", color_casetas="#a49c90", vuelo="z23", minimo=1.6, z_fija=None):
        """Azotea medida con láser: plano de la cubierta más los casetones, máquinas y torreones que sobresalen, cada uno a su altura. Devuelve la cota de la cubierta."""
        import cv2
        d = _tejados()
        p = np.asarray(poligono, float)[:, :2]
        p = p[:-1] if np.allclose(p[0], p[-1]) else p
        s, t = geo.a_calle(p[:, 0], p[:, 1])
        px = np.column_stack([(s + 85) * 10, (108 - t) * 10])
        x0, y0 = np.maximum(np.floor(px.min(0)).astype(int) - 2, 0)
        x1, y1 = np.ceil(px.max(0)).astype(int) + 3
        z = d[vuelo][y0:y1, x0:x1]
        if not z.size:
            raise ValueError("la huella cae fuera de lo medido (s de -85 a 765, t de -104 a 108)")
        m = np.zeros(z.shape, np.uint8)
        cv2.fillPoly(m, [np.round((px - [x0, y0]) * 8).astype(np.int32)], 1, cv2.LINE_8, 3)
        dentro = cv2.erode(m, np.ones((7, 7), np.uint8)) > 0
        v = z[dentro]
        h, e = np.histogram(v, np.arange(v.min() - .1, v.max() + .3, .2))
        base = z_fija if z_fija is not None else float(np.median(v[np.abs(v - (e[h.argmax()] + .1)) < .35]))
        T = triangular(p)
        self.tri(np.column_stack([p, np.full(len(p), base)])[T], slot, color)
        alto = ((z > base + .7) & dentro).astype(np.uint8)
        alto = cv2.morphologyEx(alto, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        with self.en(0, 1):
            k, eti, est, _ = cv2.connectedComponentsWithStats(alto, connectivity=4)
            for i in range(1, k):
                if est[i, 4] < minimo * 100:
                    continue
                r = (eti == i)
                zs = z[r]
                corta = [(float(np.median(zs)), r)]
                if zs.max() - np.median(zs) > 1.5:                       # torreón sobre un cuerpo más bajo
                    r2 = cv2.morphologyEx((r & (z > np.median(zs) + 1.0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
                    if r2.sum() > minimo * 100:
                        corta.append((float(np.median(z[r2])), r2))
                b_ = base
                for zt, q in corta:
                    for co in cv2.findContours(q.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
                        if cv2.contourArea(co) < minimo * 100:
                            continue
                        re = cv2.minAreaRect(co)
                        c_ = cv2.boxPoints(re) if cv2.contourArea(co) > .72 * re[1][0] * re[1][1] else cv2.approxPolyDP(co, 4, True)[:, 0].astype(float)
                        if len(c_) < 3:
                            continue
                        x, y = geo.de_calle((c_[:, 0] + x0) / 10 - 85, 108 - (c_[:, 1] + y0) / 10)
                        self.prisma(np.column_stack([x, y]), b_, zt, slot_casetas, color_casetas, slot_tapa=slot, color_tapa=color)
                    b_ = zt
        if peto:
            self.peto(p, base, peto, slot_peto, color_peto)
        return base

    def peto(self, poligono, z, alto, slot="c_estuco", color=None, grueso=.22):
        """Peto alrededor de la azotea: caras de dentro y albardilla (la de fuera la hace el muro)."""
        L = marcos_de(poligono, z)
        P = np.array([g.o[:2] for g, _ in L])
        Q = np.column_stack([P, np.full(len(P), z + alto)])
        self.barrido(Q, np.array([0, 0, 1.0]), [(.03, -.07), (.03, 0), (-grueso, .02), (-grueso, -alto)], slot, color, cerrado=True)

    def manchas(self, caja, fuerza=.35, color="#3a342c", hacia_abajo=True):
        """Ensucia los vértices de una caja del mundo ((x0, y0, z0), (x1, y1, z1)): más arriba que abajo si hacia_abajo."""
        self._manchas.append((np.asarray(caja[0], float), np.asarray(caja[1], float), fuerza, hexa(color), hacia_abajo))

    # ---------------------------------------------------------- salida
    def nivel(self, n):
        """{ranura: (P, N, UV, C)} de un nivel."""
        d = {}
        for niv, slot, *r in self.trozos:
            if niv >> n & 1:
                d.setdefault(slot, []).append(r)
        return {s: [np.concatenate([x[k] for x in L]) for k in range(4)] for s, L in d.items()}

    def triangulos(self, n):
        return sum(len(t[2]) for t in self.trozos if t[0] >> n & 1)


CORTINAS = {"nada": 0.0, "visillo": .2, "cortinas": .4, "estor": .6, "lamas": .8, "ciega": 1.0}


def hash_(s):
    h = 2166136261
    for c in s.encode():
        h = (h ^ c) * 16777619 % 2 ** 32
    return h


def _fijo(p):
    """Número de 0 a 1 siempre igual para un punto del mundo."""
    return (math.sin(float(p[0]) * 12.9898 + float(p[1]) * 78.233 + float(p[2]) * 37.719) * 43758.5453) % 1.0


def _limpia(X, x0, x1):
    X = np.array(sorted(x for x in X if x0 - 1e-9 <= x <= x1 + 1e-9))
    q = [X[0]]
    for x in X[1:]:
        if x - q[-1] > 2e-3:
            q.append(x)
    q[-1] = X[-1]
    return np.array(q)


def _sube(q):
    """Contorno de arco apuntado o de herradura: el de arriba como función de a."""
    o = np.argsort(q[:, 0], kind="stable")
    return q[o, 0], np.maximum.accumulate(q[o, 1]) if q[o, 1][0] > q[o, 1][-1] else q[o, 1]


@lru_cache(1)
def _tejados():
    with np.load(RAIZ / "datos" / "base" / "tejados.npz") as d:
        return {k: d[k] for k in ("z23", "z10")}


# ============================================================ oclusión y comprobación (BVH propio)

try:
    from numba import njit, prange
except ImportError:                                                  # sin numba no hay oclusión, pero lo demás funciona
    def njit(*a, **k):
        return (lambda f: f) if not (a and callable(a[0])) else a[0]
    prange = range


@njit(cache=True)
def _arbol(mn, mx, cen, orden, hoja):
    n = len(orden)
    nodo = np.zeros((2 * n + 2, 6), np.float32)
    info = np.zeros((2 * n + 2, 3), np.int32)                        # desde, cuántos (0: rama), hijo izquierdo
    pila = [(0, 0, n)]
    k = 1
    while pila:
        i, a, b = pila.pop()
        lo = np.full(3, 1e30, np.float32)
        hi = np.full(3, -1e30, np.float32)
        cl = np.full(3, 1e30, np.float32)
        ch = np.full(3, -1e30, np.float32)
        for q in range(a, b):
            t = orden[q]
            for e in range(3):
                lo[e] = min(lo[e], mn[t, e])
                hi[e] = max(hi[e], mx[t, e])
                cl[e] = min(cl[e], cen[t, e])
                ch[e] = max(ch[e], cen[t, e])
        nodo[i, :3] = lo
        nodo[i, 3:] = hi
        if b - a <= hoja:
            info[i, 0], info[i, 1] = a, b - a
            continue
        e = 0
        if ch[1] - cl[1] > ch[e] - cl[e]:
            e = 1
        if ch[2] - cl[2] > ch[e] - cl[e]:
            e = 2
        m = (cl[e] + ch[e]) / 2
        p, q = a, b - 1
        while p <= q:
            if cen[orden[p], e] < m:
                p += 1
            else:
                orden[p], orden[q] = orden[q], orden[p]
                q -= 1
        if p == a or p == b:
            p = (a + b) // 2
        info[i, 0], info[i, 1], info[i, 2] = a, 0, k
        pila.append((k, a, p))
        pila.append((k + 1, p, b))
        k += 2
    return nodo[:k], info[:k]


@njit(cache=True)
def _rayo(o, d, tope, nodo, info, orden, V):
    inv = np.empty(3, np.float64)
    for e in range(3):
        inv[e] = 1 / d[e] if abs(d[e]) > 1e-12 else 1e12
    pila = np.empty(64, np.int32)
    pila[0] = 0
    sp, mejor, cual = 1, tope, -1
    while sp:
        sp -= 1
        i = pila[sp]
        t0, t1 = 0.0, mejor
        for e in range(3):
            a, b = (nodo[i, e] - o[e]) * inv[e], (nodo[i, e + 3] - o[e]) * inv[e]
            if a > b:
                a, b = b, a
            t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            continue
        if info[i, 1] == 0:
            pila[sp], pila[sp + 1] = info[i, 2], info[i, 2] + 1
            sp += 2
            continue
        for q in range(info[i, 0], info[i, 0] + info[i, 1]):
            t = orden[q]
            ax, ay, az = V[t, 0, 0], V[t, 0, 1], V[t, 0, 2]
            e1x, e1y, e1z = V[t, 1, 0] - ax, V[t, 1, 1] - ay, V[t, 1, 2] - az
            e2x, e2y, e2z = V[t, 2, 0] - ax, V[t, 2, 1] - ay, V[t, 2, 2] - az
            px, py, pz = d[1] * e2z - d[2] * e2y, d[2] * e2x - d[0] * e2z, d[0] * e2y - d[1] * e2x
            det = e1x * px + e1y * py + e1z * pz
            if abs(det) < 1e-12:
                continue
            sx, sy, sz = o[0] - ax, o[1] - ay, o[2] - az
            u = (sx * px + sy * py + sz * pz) / det
            if u < 0 or u > 1:
                continue
            qx, qy, qz = sy * e1z - sz * e1y, sz * e1x - sx * e1z, sx * e1y - sy * e1x
            v = (d[0] * qx + d[1] * qy + d[2] * qz) / det
            if v < 0 or u + v > 1:
                continue
            r = (e2x * qx + e2y * qy + e2z * qz) / det
            if 1e-4 < r < mejor:
                mejor, cual = r, t if det > 0 else -t - 2
    return mejor, cual


@njit(parallel=True, cache=True)
def _oclusion(P, N, dirs, dist, nodo, info, orden, V):
    out = np.empty(len(P), np.float32)
    for i in prange(len(P)):
        n = N[i]
        a = np.array([1.0, 0, 0]) if abs(n[0]) < .8 else np.array([0, 1.0, 0])
        x = np.array([n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0]])
        x /= math.sqrt(x[0] ** 2 + x[1] ** 2 + x[2] ** 2)
        y = np.array([n[1] * x[2] - n[2] * x[1], n[2] * x[0] - n[0] * x[2], n[0] * x[1] - n[1] * x[0]])
        g = ((i * 2654435761) % 4294967296) / 4294967296 * 6.2831853
        cg, sg = math.cos(g), math.sin(g)
        o = P[i] + n * .012
        s = 0.0
        for k in range(len(dirs)):
            p, q, r = dirs[k, 0] * cg - dirs[k, 1] * sg, dirs[k, 0] * sg + dirs[k, 1] * cg, dirs[k, 2]
            d = x * p + y * q + n * r
            t, c = _rayo(o, d, dist, nodo, info, orden, V)
            if c != -1:
                s += (1 - t / dist) ** .8
        out[i] = 1 - s / len(dirs)
    return out


@njit(parallel=True, cache=True)
def _lanza(O, D, tope, nodo, info, orden, V):
    t, c = np.empty(len(O)), np.empty(len(O), np.int64)
    for i in prange(len(O)):
        t[i], c[i] = _rayo(O[i], D[i], tope, nodo, info, orden, V)
    return t, c


class Arbol:
    def __init__(self, V):
        self.V = np.ascontiguousarray(V, np.float64)
        mn, mx = self.V.min(1).astype(np.float32) - 1e-4, self.V.max(1).astype(np.float32) + 1e-4
        self.orden = np.arange(len(V), dtype=np.int64)
        self.nodo, self.info = _arbol(mn, mx, self.V.mean(1).astype(np.float32), self.orden, 4)

    def oclusion(self, P, N, rayos=40, dist=2.5):
        k = np.arange(rayos) + .5
        r, t = np.sqrt(k / rayos), k * 2.399963
        dirs = np.column_stack([r * np.cos(t), r * np.sin(t), np.sqrt(1 - r * r)])
        return _oclusion(np.ascontiguousarray(P, np.float64), np.ascontiguousarray(N, np.float64), dirs, dist, self.nodo, self.info, self.orden, self.V)

    def lanza(self, O, D, tope=500.0):
        return _lanza(np.ascontiguousarray(O, np.float64), np.ascontiguousarray(D, np.float64), tope, self.nodo, self.info, self.orden, self.V)


# ============================================================ GLB y pieza

def escribir_glb(fichero, prims):
    """prims: {ranura: (P (n,3,3), N, UV, C)} en ejes del juego -> GLB con la Y arriba, vértices soldados y color de 16 bits."""
    j = {"asset": {"version": "2.0", "generator": "kit.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": Path(fichero).stem}], "meshes": [{"name": Path(fichero).stem, "primitives": []}], "materials": [], "accessors": [], "bufferViews": [], "buffers": []}
    trozos, pos = [], 0

    def mete(a, tipo, comp, meta=None, norm=False, destino=34962):
        nonlocal pos
        b = a.tobytes()
        b += b"\0" * (-len(b) % 4)
        j["bufferViews"].append({"buffer": 0, "byteOffset": pos, "byteLength": len(b), "target": destino} | ({"byteStride": a.itemsize * a.shape[1]} if a.ndim > 1 and destino == 34962 else {}))
        x = {"bufferView": len(j["bufferViews"]) - 1, "componentType": comp, "count": len(a), "type": tipo} | (meta or {}) | ({"normalized": True} if norm else {})
        j["accessors"].append(x)
        trozos.append(b)
        pos += len(b)
        return len(j["accessors"]) - 1

    for slot in sorted(prims):
        P, N, UV, C = (np.asarray(a, np.float64).reshape(-1, a.shape[-1]) for a in prims[slot])
        P = P[:, [0, 2, 1]] * [1, 1, -1]
        N = N[:, [0, 2, 1]] * [1, 1, -1]
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        c = np.round(np.clip(C, 0, 1) * 65535).astype(np.uint16)
        cl = np.column_stack([np.round(P * 5000), np.round(N * 500), np.round(UV * 8000), c // 128]).astype(np.int64)
        _, i, inv = np.unique(np.ascontiguousarray(cl).view(np.dtype((np.void, cl.dtype.itemsize * cl.shape[1]))).ravel(), return_index=True, return_inverse=True)
        inv = inv.ravel()
        T = inv.reshape(-1, 3)
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        p = P[i].astype(np.float32)
        a = {"POSITION": mete(p, "VEC3", 5126, {"min": p.min(0).tolist(), "max": p.max(0).tolist()}), "NORMAL": mete(N[i].astype(np.float32), "VEC3", 5126), "TEXCOORD_0": mete(UV[i].astype(np.float32), "VEC2", 5126),
             "COLOR_0": mete(np.column_stack([c[i], np.full(len(i), 65535, np.uint16)]), "VEC4", 5123, norm=True)}
        ind = T.reshape(-1).astype(np.uint32)
        j["materials"].append({"name": slot})
        j["meshes"][0]["primitives"].append({"attributes": a, "indices": mete(ind, "SCALAR", 5125, destino=34963), "material": len(j["materials"]) - 1})
    j["buffers"] = [{"byteLength": pos}]
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    dat = b"".join(trozos)
    tmp = Path(str(fichero) + ".tmp")
    tmp.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(t) + 8 + len(dat)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(dat), b"BIN\0") + dat)
    tmp.replace(fichero)


class Pieza:
    """Una carpeta de salida/: sus mallas, sus instancias y sus materiales propios."""

    def __init__(self, nombre):
        self.nombre, self.dir = nombre, RAIZ / "salida" / nombre
        self.mallas, self.info, self.inst, self.propios = [], {}, {}, {}

    def material(self, ranura, **ficha):
        """Ranura propia. ficha como en materiales.json, más lado_m y media (color lineal medio de la textura, para teñir)."""
        if not ranura.startswith(self.nombre.split("_")[0]):
            raise ValueError(f"la ranura propia tiene que empezar por «{self.nombre.split('_')[0]}_»")
        self.propios[ranura] = ficha
        return ranura

    def malla(self, nombre, instancias=((0, 0, 0, 0, 1),), colision="compleja", sombra=True, distancia_max=0, pantallas=(1.0, .25, .08)):
        """Malla nueva. Sin decir instancias, sus coordenadas son las del mundo. Con instancias = [(x, y, z, giro, escala), ...] se modela alrededor del origen y se repite."""
        m = Malla(nombre, self)
        self.mallas.append(m)
        self.info[nombre] = {"lods": 3, "colision": colision, "sombra": sombra, "distancia_max": distancia_max, "pantallas": list(pantallas)}
        self.inst[nombre] = [[round(float(v), 4) for v in i] for i in instancias]
        return m

    def guardar(self, oclusion=True, rayos=40, dist=2.5, fuerza=.92, solo=None, suelo=True):
        """Calcula la oclusión, escribe los GLB y los JSON y dice lo que ve raro. solo: nombres de las mallas que se rehacen."""
        self.dir.mkdir(parents=True, exist_ok=True)
        total, avisos = np.zeros(3, int), []
        for m in self.mallas:
            if solo and m.nombre not in solo:
                continue
            propio = not (len(self.inst[m.nombre]) == 1 and not any(self.inst[m.nombre][0][:4]))
            niveles = [m.nivel(n) for n in range(3)]
            if not niveles[0]:
                avisos.append(f"{m.nombre}: vacía")
                continue
            V = np.concatenate([r[0] for r in niveles[0].values()])
            ar = None
            if oclusion:
                extra = [] if propio or not suelo else [_terreno(V)]
                ar = Arbol(np.concatenate([V, *extra]))
            for n, d in enumerate(niveles):
                prims = {}
                for s, (P, N, UV, C) in d.items():
                    if not np.isfinite(P).all() or not np.isfinite(UV).all():
                        avisos.append(f"{m.nombre}: valores imposibles en {s}")
                    C = C.copy()
                    luna = self.propios.get(s, comunes().get(s, {})).get("tipo") == "cristalera"
                    if ar is not None and not luna:
                        q = np.column_stack([P.reshape(-1, 3), N.reshape(-1, 3)])
                        _, i, inv = np.unique(np.round(q * [200] * 1 if False else q * np.array([200, 200, 200, 20, 20, 20])).astype(np.int64), axis=0, return_index=True, return_inverse=True)
                        cen = np.repeat(P.mean(1), 3, 0)
                        pp = q[i, :3] + (cen[i] - q[i, :3]) * .02            # un pelo hacia dentro de la cara, para no nacer en la arista
                        o = ar.oclusion(pp, q[i, 3:], rayos, dist)
                        o = (1 - fuerza + fuerza * np.clip(o, 0, 1)) ** 1.15
                        C *= o[inv.ravel()].reshape(-1, 3, 1)
                    for lo, hi, fz, col, abajo in m._manchas:
                        x = P.reshape(-1, 3)
                        k = ((x >= lo) & (x <= hi)).all(1) * fz * (((x[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-3)) if abajo else 1)
                        C = (C.reshape(-1, 3) * (1 - k[:, None] * (1 - np.clip(col * 3, 0, 1)))).reshape(-1, 3, 3)
                    prims[s] = (P, N, UV, C)
                f = self.dir / f"{m.nombre}{'' if not n else f'_lod{n}'}.glb"
                if prims:
                    escribir_glb(f, prims)
                t = sum(len(x[0]) for x in d.values())
                total[n] += t * max(1, len(self.inst[m.nombre]))
            if ar is not None:
                avisos += self._reves(m, ar, len(V))
            print(f"  {m.nombre:34s} {m.triangulos(0):8d} {m.triangulos(1):7d} {m.triangulos(2):6d}  x{len(self.inst[m.nombre])}  {len(niveles[0])} ranuras", flush=True)
        viejo = self.dir / "instancias.json"
        base = json.loads(viejo.read_text(encoding="utf-8")) if solo and viejo.exists() else {"mallas": {}, "instancias": {}}
        base["mallas"].update(self.info)
        base["instancias"].update(self.inst)
        _json(viejo, base)
        _json(self.dir / "materiales.json", self.propios)
        print(f"{self.nombre}: {total[0]} / {total[1]} / {total[2]} triángulos con las repeticiones", flush=True)
        for a in avisos:
            print("AVISO", a, flush=True)
        return avisos

    def _reves(self, m, ar, n):
        """Rayos desde fuera hacia la malla: si lo primero que se ve es el dorso de una cara, está del revés."""
        V = ar.V[:n]
        lo, hi = V.min((0, 1)), V.max((0, 1))
        r = np.random.default_rng(1)
        k = 6000
        D = r.normal(size=(k, 3))
        D[:, 2] = -np.abs(D[:, 2]) * .35
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        A = lo + r.random((k, 3)) * (hi - lo)
        t, c = ar.lanza(A - D * (np.linalg.norm(hi - lo) + 1), D, 1e4)
        mal = (c < -1) & (-c - 2 < n)
        if mal.sum() > .02 * k:
            q = (A - D * (np.linalg.norm(hi - lo) + 1) + D * t[:, None])[mal]
            return [f"{m.nombre}: {mal.mean():.0%} de los rayos ven caras del revés, p. ej. cerca de {np.round(np.median(q, 0), 1).tolist()}"]
        return []


def _terreno(V):
    """Un trozo de suelo alrededor, para que la base de los muros se oscurezca."""
    lo, hi = V.min((0, 1)) - 3, V.max((0, 1)) + 3
    x, y = np.arange(lo[0], hi[0] + 2, 2.0), np.arange(lo[1], hi[1] + 2, 2.0)
    X, Y = np.meshgrid(x, y)
    P = np.stack([X, Y, geo.terreno()(X.ravel(), Y.ravel()).reshape(X.shape)], -1)
    a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])


def _json(f, d):
    t = Path(str(f) + ".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    t.replace(f)


__all__ = ["np", "math", "geo", "json", "Path", "replace", "RAIZ", "Marco", "marcos_de", "huella", "Hueco", "rejilla", "Malla", "Pieza", "Arbol", "varia", "hexa", "escala", "gola", "triangular", "escribir_glb",
           "CORNISA", "IMPOSTA", "CORDON", "ALBARDILLA", "ZOCALO", "ALFEIZAR", "ARQUITRABE", "LISO", "BASA", "CORTINAS"]
