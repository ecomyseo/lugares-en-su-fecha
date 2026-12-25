"""Herramientas de la catedral sobre blender/kit.py: coordenadas (s, t, z), arcos apuntados, molduras de traza libre, contrafuertes, pináculos, tracerías y desgaste."""
import math
import sys

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import cota  # noqa: E402
import geo  # noqa: E402
import kit  # noqa: E402
from kit import Hueco, Marco, triangular, varia  # noqa: E402

HORM, HORM2, HORM3 = "#aaa694", "#b3af9d", "#9b9787"
CONC = "c_hormigon_tablas"
VIDRIO = "catedral_vidriera"

_, US, NT, _ = geo.eje_california()
S3 = np.array([US[0], US[1], 0.0])
T3 = np.array([NT[0], NT[1], 0.0])
Z3 = np.array([0.0, 0.0, 1.0])


def P(s, t, z):
    x, y = geo.de_calle(s, t)
    return np.array([float(x), float(y), float(z)])


def XY(s, t):
    x, y = geo.de_calle(s, t)
    return (float(x), float(y))


def suelo(s, t):
    return float(cota.cota(*geo.de_calle(s, t)))


def E(s, t0, z=0.0):
    """Fachada que mira al este (Taylor): a = t - t0."""
    return Marco.calle(s, t0, z, "este")


def O(s, t1, z=0.0):
    """Mira al oeste: a = t1 - t."""
    return Marco.calle(s, t1, z, "oeste")


def Su(s0, t, z=0.0):
    """Mira al sur (California): a = s - s0."""
    return Marco.calle(s0, t, z, "sur")


def No(s1, t, z=0.0):
    """Mira al norte (Sacramento): a = s1 - s."""
    return Marco.calle(s1, t, z, "norte")


# ------------------------------------------------------------ caras sueltas con normal dada
def caras(m, Q, fuera, slot, color):
    """Cuadriláteros o triángulos (n,k,3) en el mundo, orientados hacia `fuera` (vector o uno por cara)."""
    Q = np.asarray(Q, float)
    if not len(Q):
        return
    if Q.ndim == 2:
        Q = Q[None]
    fuera = np.broadcast_to(np.asarray(fuera, float), (len(Q), 3))
    d1 = Q[:, 2] - Q[:, 0]
    d2 = (Q[:, 3] - Q[:, 1]) if Q.shape[1] == 4 else (Q[:, 1] - Q[:, 0])
    n = np.cross(d1, d2) if Q.shape[1] == 4 else np.cross(d2, d1)
    giro = np.einsum("ij,ij->i", n, fuera) < 0
    Q = np.where(giro[:, None, None], Q[:, ::-1], Q)
    idx = [0, 1, 2, 0, 2, 3] if Q.shape[1] == 4 else [0, 1, 2]
    T = Q[:, idx].reshape(-1, 3, 3)
    pl = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    pl /= np.linalg.norm(pl, axis=1, keepdims=True) + 1e-12
    h = np.abs(pl[:, 2]) > .75
    u = np.where(np.abs(pl @ S3)[:, None] > np.abs(pl @ T3)[:, None], (T @ T3), (T @ S3))
    u = np.where(h[:, None], T @ S3, u)
    v = np.where(h[:, None], T @ T3, T[..., 2])
    m.tri(T, slot, color, UV=np.stack([u, -v], -1) / m.ficha(slot).get("lado_m", 1.0))


def caja_st(m, s0, s1, t0, t1, z0, z1, slot, color, sin=""):
    A, B, C, D = (XY(s0, t0), XY(s1, t0), XY(s1, t1), XY(s0, t1))
    q = lambda p, r: [[*p, z0], [*r, z0], [*r, z1], [*p, z1]]
    L, N = [], []
    for p, r, n in ((A, B, -T3), (B, C, S3), (C, D, T3), (D, A, -S3)):
        L.append(q(p, r))
        N.append(n)
    caras(m, L, N, slot, color)
    if "a" not in sin:
        caras(m, [[*A, z1], [*B, z1], [*C, z1], [*D, z1]], Z3, slot, color)
    if "b" not in sin:
        caras(m, [[*A, z0], [*B, z0], [*C, z0], [*D, z0]], -Z3, slot, color)


def poligono_h(m, st, z, slot, color, arriba=True):
    p = np.array([XY(*q) for q in st])
    T = triangular(p)
    V = np.column_stack([p, np.full(len(p), z)])
    caras(m, V[T], Z3 if arriba else -Z3, slot, color)


def paredes(m, st, z0, z1, slot, color):
    """Muros rectos alrededor de una planta (s, t), mirando hacia fuera."""
    p = np.array([XY(*q) for q in st])
    if geo.area(p) < 0:
        p = p[::-1]
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = b - a
        caras(m, [[*a, z0], [*b, z0], [*b, z1], [*a, z1]], np.array([d[1], -d[0], 0]), slot, color)


def piramide(m, s, t, z0, z1, r, slot, color, lados=4, giro=45.0, r1=0.0):
    a = np.radians(giro + np.arange(lados + 1) * 360 / lados)
    B = np.array([P(s + r * math.cos(x), t + r * math.sin(x), z0) for x in a])
    A = np.array([P(s + r1 * math.cos(x), t + r1 * math.sin(x), z1) for x in a])
    for i in range(lados):
        am = (a[i] + a[i + 1]) / 2
        n = S3 * math.cos(am) + T3 * math.sin(am) + Z3 * (r - r1) / max(z1 - z0, .01)
        caras(m, [B[i], B[i + 1], A[i + 1], A[i]], n, slot, color)


def fuste(m, s, t, z0, z1, r, slot, color, lados=8, giro=22.5, tapa=False):
    piramide(m, s, t, z0, z1, r, slot, color, lados, giro, r1=r)
    if tapa:
        a = np.radians(giro + np.arange(lados) * 360 / lados)
        poligono_h(m, [(s + r * math.cos(x), t + r * math.sin(x)) for x in a], z1, slot, color)


# ------------------------------------------------------------ arcos y trazas en el plano de un marco
def ojiva(a, b, w, k=1.0, n=10):
    """Puntos del arco apuntado de izquierda a derecha, con arranque a la altura b. k = radio / ancho (1: equilátero)."""
    R = w * k
    alto = math.sqrt(R * R - (R - w / 2) ** 2)
    xi, xd = a - w / 2, a + w / 2
    cl, cr = xi + R, xd - R                  # centros de los dos arcos
    th = math.acos((R - w / 2) / R)
    u = np.linspace(0, 1, n + 1)
    izq = np.column_stack([cl - R * np.cos(u * th), b + R * np.sin(u * th)])
    der = np.column_stack([cr + R * np.cos(u[::-1] * th), b + R * np.sin(u[::-1] * th)])
    return np.vstack([izq, der[1:]]), alto


def circulo(a, b, r, n=24, a0=0.0, a1=360.0):
    t = np.radians(np.linspace(a0, a1, n + 1))
    return np.column_stack([a + r * np.cos(t), b + r * np.sin(t)])


def cinta(m, f, pts, ancho, c0, c1, slot, color, cerrado=False, lados=True):
    """Listón de sección rectangular que sigue la traza pts (a, b) sobre el plano: cara delantera en c1, lados hasta c0."""
    p = np.asarray(pts, float)
    if cerrado and np.allclose(p[0], p[-1]):
        p = p[:-1]
    d = np.diff(np.vstack([p, p[:1]]) if cerrado else p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    n = np.column_stack([-d[:, 1], d[:, 0]])
    if cerrado:
        a, b = np.roll(n, 1, 0), n
    else:
        a, b = np.vstack([n[:1], n]), np.vstack([n, n[-1:]])
    q = a + b
    q /= np.maximum((q * b).sum(1), .35)[:, None]
    I, D = p + q * ancho / 2, p - q * ancho / 2
    k = len(p)
    seg = [(i, (i + 1) % k) for i in range(k if cerrado else k - 1)]
    F = lambda xy, c: f.p(xy[0], xy[1], c)
    caras(m, [[F(D[i], c1), F(D[j], c1), F(I[j], c1), F(I[i], c1)] for i, j in seg], f.n, slot, color)
    if lados and c1 - c0 > .005:
        nm = [f.u * n[i, 0] + f.k * n[i, 1] for i in range(len(seg))]
        caras(m, [[F(I[i], c1), F(I[j], c1), F(I[j], c0), F(I[i], c0)] for i, j in seg], nm, slot, color)
        caras(m, [[F(D[i], c1), F(D[j], c1), F(D[j], c0), F(D[i], c0)] for i, j in seg], [-x for x in nm], slot, color)


def placa(m, f, pts, c, slot, color):
    """Polígono (a, b) paralelo al plano, mirando hacia fuera."""
    p = np.asarray(pts, float)
    T = triangular(p)
    V = f.p(p[:, 0], p[:, 1], c)
    caras(m, V[T], f.n, slot, color)


def bloque(m, f, pts, c0, c1, slot, color):
    """Polígono (a, b) extruido de c0 a c1: cara delantera y cantos."""
    p = np.asarray(pts, float)
    if geo.area(p) < 0:
        p = p[::-1]
    placa(m, f, p, c1, slot, color)
    q = np.roll(p, -1, 0)
    Q, N = [], []
    for (x0, y0), (x1, y1) in zip(p, q):
        Q.append([f.p(x0, y0, c0), f.p(x1, y1, c0), f.p(x1, y1, c1), f.p(x0, y0, c1)])
        N.append(f.u * (y1 - y0) - f.k * (x1 - x0))
    caras(m, Q, N, slot, color)


def perfil_a(m, f, a0, a1, pts_cb, slot, color, puntas=True):
    """Perfil (c, b) extruido a lo largo de a: contrafuertes, vierteaguas, albardillas."""
    p = np.asarray(pts_cb, float)
    if geo.area(p) < 0:
        p = p[::-1]
    q = np.roll(p, -1, 0)
    Q, N = [], []
    apoyado = p[:, 0].min() > -1e-6            # sobre el paño: la cara de atrás no se ve
    for (c0, b0), (c1, b1) in zip(p, q):
        if apoyado and c0 <= 1e-6 and c1 <= 1e-6:
            continue
        Q.append([f.p(a0, b0, c0), f.p(a1, b0, c0), f.p(a1, b1, c1), f.p(a0, b1, c1)])
        N.append(f.n * (b1 - b0) - f.k * (c1 - c0))
    caras(m, Q, N, slot, color)
    if puntas:
        T = triangular(p)
        for a, n in ((a0, -f.u), (a1, f.u)):
            V = f.p(a, p[:, 1], p[:, 0])
            caras(m, V[T], n, slot, color)


def contrafuerte(m, f, a, ancho, tramos, color=HORM, slot=CONC):
    """tramos = [(z_base, z_alto, vuelo), ...] de abajo arriba; cada uno remata en vierteaguas inclinado."""
    pts = [(0, tramos[0][0])]
    for i, (z0, z1, v) in enumerate(tramos):
        sig = tramos[i + 1][2] if i + 1 < len(tramos) else 0.0
        pts += [(v, z0 if i == 0 else pts[-1][1]), (v, z1 - (v - sig) * 1.2), (sig, z1)]
    perfil_a(m, f, a - ancho / 2, a + ancho / 2, pts, slot, color)
    with m.en(0):                                                        # goterón de cada vierteaguas
        for i, (z0, z1, v) in enumerate(tramos):
            sig = tramos[i + 1][2] if i + 1 < len(tramos) else 0.0
            y = z1 - (v - sig) * 1.2
            m.caja(f, a - ancho / 2 - .06, a + ancho / 2 + .06, y - .12, y + .02, 0, v + .08, slot, HORM2)


def pinaculo(m, s, t, z, lado, alto, color=HORM):
    h = lado / 2
    with m.en(0, 1):
        caja_st(m, s - h, s + h, t - h, t + h, z, z + alto * .38, CONC, color, sin="b")
        caja_st(m, s - h * 1.25, s + h * 1.25, t - h * 1.25, t + h * 1.25, z + alto * .38, z + alto * .43, CONC, HORM2)
        piramide(m, s, t, z + alto * .43, z + alto * .93, h * 1.25, CONC, color)
    with m.en(0):
        fuste(m, s, t, z + alto * .86, z + alto * .93, h * .42, CONC, HORM2, 6, tapa=True)
        piramide(m, s, t, z + alto * .93, z + alto, h * .3, CONC, HORM2)
        for ds, dt, mira in ((h, 0, S3), (-h, 0, -S3), (0, h, T3), (0, -h, -T3)):        # gabletes de cada cara
            o = P(s + ds * 1.02, t + dt * 1.02, z)
            lat = np.cross(Z3, mira) * h * .9
            caras(m, [o - lat + Z3 * alto * .28, o + lat + Z3 * alto * .28, o + Z3 * alto * .55], mira, CONC, HORM2)
    with m.en(2):
        piramide(m, s, t, z, z + alto, h * 1.2, CONC, color)


# ------------------------------------------------------------ vanos apuntados
def vano(m, f, a, b, w, h, k=.95, prof=.45, color=HORM, fondo=VIDRIO, maineles=0, rosa=False, moldura=.16, sal=.07, c=0.0, jamba_color=None, alfeizar=True, travesanos=0, guardapolvo=False):
    """Vano apuntado en un muro que ya tiene el hueco rectangular (a-w/2, b, w, h): enjutas, jambas en derrame, fondo, tracería y arquivoltas. h = alto total."""
    q, sube = ojiva(a, 0, w, k)
    y = b + h - sube
    q = q + [0, y]
    x0, x1 = a - w / 2, a + w / 2
    jc = jamba_color or color
    mitad = len(q) // 2
    # enjutas
    for trozo, esq in ((q[:mitad + 1], (x0, b + h)), (q[mitad:], (x1, b + h))):
        caras(m, [[f.p(esq[0], esq[1], c), f.p(*trozo[i], c), f.p(*trozo[i + 1], c)] for i in range(len(trozo) - 1)], f.n, CONC, color)
    cont = np.vstack([[x0, b], q, [x1, b]])
    zz = c - prof
    Q, N = [], []
    cen = np.array([a, b + h * .45])
    for p0, p1 in zip(cont, np.roll(cont, -1, 0)):
        Q.append([f.p(*p0, c), f.p(*p1, c), f.p(*p1, zz), f.p(*p0, zz)])
        d = p1 - p0
        nn = np.array([-d[1], d[0]])
        if nn @ (cen - (p0 + p1) / 2) < 0:
            nn = -nn
        N.append(f.u * nn[0] + f.k * nn[1])
    caras(m, Q, N, CONC, jc)
    if fondo:
        placa(m, f, cont, zz + .02, fondo, None if fondo == VIDRIO else (HORM3 if fondo == CONC else "#141413"))
    if moldura:
        with m.en(0, 1):
            cinta(m, f, np.vstack([[x0, b], q, [x1, b]]), moldura, c - .02, c + sal, CONC, HORM2)
        with m.en(0):
            cinta(m, f, np.vstack([[x0 + moldura * .9, b], ojiva(a, y, w - moldura * 1.8, k)[0], [x1 - moldura * .9, b]]), moldura * .7, zz, c - prof * .45, CONC, color)
    if guardapolvo:
        with m.en(0, 1):
            g = ojiva(a, y, w + .5, k)[0]
            cinta(m, f, g, .14, c, c + .18, CONC, HORM2)
    if alfeizar:
        perfil_a(m, f, x0 - .12, x1 + .12, [(0, b - .3), (.06, b - .3), (.18, b - .1), (.18, b - .02), (0, b + .12)], CONC, HORM2)
    if maineles:
        n = maineles + 1
        wl = w / n
        with m.en(0, 1):
            for i in range(1, n):
                cinta(m, f, [(x0 + wl * i, b), (x0 + wl * i, y + (sube * .2 if rosa else sube * .55))], .11, zz, zz + .16, CONC, HORM2)
            for i in range(n):
                cinta(m, f, ojiva(x0 + wl * (i + .5), y - wl * .5, wl, .9, 6)[0], .09, zz, zz + .13, CONC, HORM2)
            if rosa:
                r = w * .2
                cy = y + sube * .45
                cinta(m, f, circulo(a, cy, r, 16), .1, zz, zz + .14, CONC, HORM2)
                for ang in (90, 210, 330):
                    ox, oy = a + r * .48 * math.cos(math.radians(ang)), cy + r * .48 * math.sin(math.radians(ang))
                    cinta(m, f, circulo(ox, oy, r * .42, 9), .06, zz, zz + .1, CONC, HORM2)
        with m.en(0):
            for j in range(1, travesanos + 1):
                yy = b + (y - b) * j / (travesanos + 1)
                cinta(m, f, [(x0, yy), (x1, yy)], .05, zz, zz + .07, "c_hierro", "#2e2e2c")


def pared(m, f, a0, a1, b0, b1, vanos=(), color=HORM, slot=CONC, c=0.0, paso=2.2, lisos=()):
    """Paño de hormigón con vanos apuntados [dict(a, b, w, h, ...)]; subdividido para poder ensuciarlo."""
    H = [Hueco(v["a"], v["b"], v["w"], v["h"]) for v in vanos] + list(lisos)
    cortes_a = list(np.arange(a0 + paso, a1 - .3, paso))
    cortes_b = list(np.arange(b0 + paso, b1 - .3, paso))
    n0 = len(m.trozos)
    with m.en(0):
        m.muro(f, a0, a1, b0, b1, H, slot, color, c=c, jambas=False, cortes_a=cortes_a, cortes_b=cortes_b, orla=0)
    with m.en(1):                                              # a media distancia, rejilla la mitad de fina
        m.muro(f, a0, a1, b0, b1, H, slot, color, c=c, jambas=False, cortes_a=cortes_a[1::2], cortes_b=cortes_b[1::2], orla=0)
    with m.en(2):                                              # de lejos, el paño sin subdividir
        m.muro(f, a0, a1, b0, b1, H, slot, color, c=c, jambas=False, orla=0)
    m.__dict__.setdefault("_muro", set()).update(id(t[2]) for t in m.trozos[n0:])
    for v in vanos:
        d = dict(v)
        vano(m, f, d.pop("a"), d.pop("b"), d.pop("w"), d.pop("h"), c=c, color=color, **d)


def calado(m, f, a0, a1, b0, b1, c, paso=.55, grueso=.24, color=HORM2, pilares=0.0):
    """Antepecho de arquillos apuntados calados con albardilla y zócalo."""
    alto = b1 - b0
    zb, al = b0 + alto * .2, b1 - alto * .18
    perfil_a(m, f, a0, a1, [(c - grueso, b0), (c + .03, b0), (c + .03, zb - .05), (c, zb), (c - grueso, zb)], CONC, color)
    perfil_a(m, f, a0, a1, [(c - grueso - .04, al), (c + .05, al), (c + .09, al + .08), (c + .05, b1), (c - grueso - .04, b1)], CONC, HORM2)
    n = max(1, round((a1 - a0) / paso))
    w = (a1 - a0) / n
    with m.en(0, 1):
        for i in range(n + 1):
            x = a0 + w * i
            m.caja(f, max(a0, x - .06), min(a1, x + .06), zb, al, c - grueso * .8, c - .02, CONC, color, sin=())
    with m.en(0):
        for i in range(n):
            x = a0 + w * (i + .5)
            sube = min(w * .62, al - zb)
            for lado in (-1, 1):
                pts = [(x + lado * (w / 2 - .06), al - sube), (x + lado * w * .28, al - sube * .42), (x, al - .05)]
                cinta(m, f, pts, .07, c - grueso * .7, c - .05, CONC, color)
    with m.en(2):
        m.plano(f, a0, a1, zb, al, c - grueso * .5, CONC, HORM3)


def ensuciar(m, cornisas=(), base=None, fuerza=1.0, semilla=7):
    desde = getattr(m, "_sucio", 0)
    m._sucio = len(m.trozos)
    """Manchas de agua en el hormigón: variación por paño, chorretones bajo cada cornisa y zócalo sucio. Va en el color de vértice."""
    r = np.random.default_rng(semilla)
    T1 = r.random(4096)
    T2 = r.random(4096)

    def ruido(x, y, T, paso_x, paso_y):
        i, j = x / paso_x, y / paso_y
        i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int)
        u, v = i - i0, j - j0
        g = lambda a, b: T[(a * 73 + b * 199) % 4096]
        return (g(i0, j0) * (1 - u) + g(i0 + 1, j0) * u) * (1 - v) + (g(i0, j0 + 1) * (1 - u) + g(i0 + 1, j0 + 1) * u) * v

    ids = [k for k, t_ in enumerate(m.trozos) if k >= desde and t_[1].startswith("c_hormigon") or t_[1] in ("c_sillar", "c_ladrillo_pardo", "c_granito_claro", "c_piedra")]
    if not ids:
        return
    X = np.concatenate([m.trozos[k][2].reshape(-1, 3) for k in ids])
    s, t = geo.a_calle(X[:, 0], X[:, 1])
    h = s + t
    z = X[:, 2]
    cero = z * 0
    f = 1 - fuerza * (.16 * (ruido(h, z, T1, 3.1, 4.7) - .45) + .09 * (ruido(h, z, T2, .9, 1.3) - .5))
    largo = .6 + 3.2 * ruido(h, cero, T2, .7, 1)
    for zc in cornisas:
        d = zc - z
        gota = np.clip(1 - d / largo, 0, 1) * (d > -.05)
        f -= fuerza * .26 * gota * np.clip(ruido(h, cero + zc, T1, .55, 1) * 1.8 - .45, 0, 1)
    if base is not None:
        f -= fuerza * .22 * np.clip(1 - (z - base) / 1.6, 0, 1) * (.5 + ruido(h, z, T1, 1.2, .8))
    K = np.clip(f, .55, 1.1)[:, None] - np.clip(1 - f, 0, .4)[:, None] * np.array([-.02, .0, .06])
    i0 = 0
    for k in ids:
        niv, slot, Pp, N, UV, C = m.trozos[k]
        n = len(Pp) * 3
        m.trozos[k] = (niv, slot, Pp, N, UV, np.clip(C.reshape(-1, 3) * K[i0:i0 + n], 0, 1).reshape(-1, 3, 3))
        i0 += n


PANOS = ("c_sillar", "c_hormigon_tablas", "c_ladrillo_pardo", "c_prefabricado", "c_madera")
MUROS = ("c_sillar", "c_ladrillo_pardo", "c_pizarra", "c_cubierta", "c_hormigon")     # ranuras que solo visten paños


def aligerar(m, a1=.06, a2=1.3):
    """Los niveles lejanos sin las piezas menudas: se quitan los triángulos pequeños (el vidrio se queda)."""
    nuevos = []
    for niv, slot, Pp, N, UV, C in m.trozos:
        if niv & 1 and slot not in ("c_ventana", VIDRIO, "catedral_dalle", "catedral_puertas", "c_lona") + PANOS:   # astillas de molduras; las de los paños no, que dejan agujeros
            ar = .5 * np.linalg.norm(np.cross(Pp[:, 1] - Pp[:, 0], Pp[:, 2] - Pp[:, 0]), axis=1)
            chico = (ar < (.0016 if slot in ("c_hierro", "c_acero") else .0042)) & (np.max(np.linalg.norm(Pp - np.roll(Pp, 1, 1), axis=2), axis=1) < .25)
            if chico.any():
                Pp, N, UV, C = Pp[~chico], N[~chico], UV[~chico], C[~chico]
                if not len(Pp):
                    continue
        if slot in ("c_ventana", VIDRIO, "catedral_dalle", "catedral_puertas") or not niv & 6:
            nuevos.append((niv, slot, Pp, N, UV, C))
            continue
        area = .5 * np.linalg.norm(np.cross(Pp[:, 1] - Pp[:, 0], Pp[:, 2] - Pp[:, 0]), axis=1)
        lado = np.max(np.linalg.norm(Pp - np.roll(Pp, 1, 1), axis=2), axis=1)
        muro = slot in MUROS or id(Pp) in getattr(m, "_muro", ())
        q1 = (area >= a1) | (lado > 2.5) | muro
        q2 = (area >= a2) | (lado > 6) | muro
        clave = (np.where(q1, niv & 2, 0) | np.where(q2, niv & 4, 0) | (niv & 1))
        for c in np.unique(clave):
            if c:
                i = clave == c
                nuevos.append((int(c), slot, Pp[i], N[i], UV[i], C[i]))
    m.trozos = nuevos


def varillas(m, A, B, g, slot, color):
    """Barras de tres caras sin tapas (6 triángulos): para la forja."""
    A, B = np.atleast_2d(np.asarray(A, float)), np.atleast_2d(np.asarray(B, float))
    d = B - A
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    ref = np.where(np.abs(d[:, 2:3]) > .9, [[1.0, 0, 0]], [[0, 0, 1.0]])
    x = np.cross(ref, d)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(d, x)
    a = np.radians([30, 150, 270])
    o = (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]) * (np.asarray(g, float) / 2 * 1.3)
    P0, P1 = A[:, None] + o, B[:, None] + o
    j = [1, 2, 0]
    Q = np.stack([P0, P0[:, j], P1[:, j], P1], 2).reshape(-1, 4, 3)
    m.cuad(Q, slot, color)
