"""Utilidades de la pieza masonic. Todas las fachadas usan marcos con b = altitud real."""
import sys

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
from kit import *  # noqa: E402,F403
from kit import comunes  # noqa: E402
import kit  # noqa: E402
import cota as _cota  # noqa: E402


def suelo(s, t):
    return float(_cota.cota(*geo.de_calle(s, t)))


def XY(s, t):
    x, y = geo.de_calle(s, t)
    return float(x), float(y)


def norte(s_este, t):
    """Fachada a California (acera sur): a = metros desde s_este hacia el oeste, b = altitud."""
    return Marco.calle(s_este, t, 0.0, "norte")


def base_de(*puntos):
    """Cota a la que bajan los muros: 1,5 m bajo el punto más bajo del suelo en esos (s, t)."""
    return min(float(geo.terreno()(*geo.de_calle(s, t))) for s, t in puntos) - 1.5


def prisma_st(m, pts, z0, z1, slot, color=None, tapa=True, slot_tapa="c_cubierta", color_tapa=None):
    """Volumen recto sobre un polígono dado en (s, t)."""
    p = np.array([XY(s, t) for s, t in pts])
    if geo.area(p) < 0:
        p = p[::-1]
    q = np.roll(p, -1, 0)
    for a, b in zip(p, q):
        l = float(np.hypot(*(b - a)))
        if l > .02:
            g = Marco.entre(a, b, 0.0)
            m.muro(g, 0, l, z0, z1, (), slot, color, cortes_a=np.arange(3.0, l, 3.0), cortes_b=(z1 - 1.2,), orla=0)
    if tapa:
        T = triangular(p)
        m.tri(np.column_stack([p, np.full(len(p), z1)])[T], slot_tapa, color_tapa)


def luna(m, f, h, color="#e8e4da", sill="#cfc6b4", barras=0, marco=.075, rail=True):
    """Ventana de guillotina ligera para los pisos altos: cerco, travesaño, dos lunas a distinta hondura, palillos y alféizar."""
    z = -h.prof
    a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
    caja = (a0, a1, b0, b1)
    cort = m.cortina()
    ym = b0 + h.h * .5
    with m.en(2):
        m.cristal(f, a0, a1, b0, b1, -.06, caja, "c_ventana", cort)
    with m.en(0, 1):
        x0, x1, y0, y1 = m.aro(f, a0, a1, b0, b1, marco, z + .02, z - .06, "c_pintura", color)
        if rail:
            m.caja(f, x0, x1, ym - .03, ym + .03, z - .05, z + .012, "c_pintura", color)
            m.cristal(f, x0, x1, ym, y1, z - .012, caja, "c_ventana", cort)
            m.cristal(f, x0, x1, y0, ym, z - .045, caja, "c_ventana", cort)
        else:
            m.cristal(f, x0, x1, y0, y1, z - .03, caja, "c_ventana", cort)
        if sill:
            m.caja(f, a0 - .08, a1 + .08, b0 - .10, b0, -.02, .07, "c_piedra", sill)
    if barras:
        with m.en(0):
            L = [(x0 + (x1 - x0) * i / (barras + 1) - .011, x0 + (x1 - x0) * i / (barras + 1) + .011, ym + .03, y1, z - .012, z + .004) for i in range(1, barras + 1)]
            L.append((x0, x1, ym + (y1 - ym) * .55, ym + (y1 - ym) * .55 + .022, z - .012, z + .003))
            m.cajas(f, L, "c_pintura", color)


def reja(m, f, a0, a1, b, c, alto=1.0, color="#1e1e20", volutas=True, lados=True, c0=0.0):
    """Barandilla de hierro con roleos, al frente en c y con sus dos vueltas hasta c0."""
    def linea(P, g):
        m.barras(P[:-1], P[1:], g, "c_hierro", color)
    with m.en(0, 1):
        for y, g in ((b + alto, .05), (b + .09, .03)):
            linea(f.p([a0, a0, a1, a1], y, [c0, c, c, c0]) if lados else f.p([a0, a1], y, c), g)
    with m.en(1):
        x = np.linspace(a0, a1, max(2, round((a1 - a0) / .3)) + 1)
        m.barras(f.p(x, b, c), f.p(x, b + alto, c), .025, "c_hierro", color)
    with m.en(0):
        n = max(1, round((a1 - a0) / .42))
        e = np.linspace(a0, a1, n + 1)
        for x in e:
            cinta(m, f, [(x, b, c), (x, b + alto, c)], .025, "c_hierro", color)
        for x0, x1 in zip(e[:-1], e[1:]):
            xm, w = (x0 + x1) / 2, (x1 - x0) * .5
            if volutas:
                t = np.linspace(0, 1, 8)
                for sg in (-1, 1):
                    for yc, sy in ((b + alto * .72, 1), (b + alto * .32, -1)):
                        ang = t * 3.2 * np.pi
                        rr = w * .46 * (1 - .72 * t)
                        cinta(m, f, np.column_stack([xm + sg * (w * .48 - rr * np.cos(ang)), yc + sy * rr * np.sin(ang), np.full(len(t), c)]), .022, "c_hierro", color)
                cinta(m, f, [(xm, b + .09, c), (xm, b + alto, c)], .02, "c_hierro", color)
            else:
                for x in np.linspace(x0, x1, 4)[1:-1]:
                    cinta(m, f, [(x, b + .09, c), (x, b + alto, c)], .018, "c_hierro", color)
        if lados:
            for x in (a0, a1):
                z = np.arange(c0 + .12, c, .13)
                if len(z):
                    m.barras(f.p(x, b, z), f.p(x, b + alto, z), .016, "c_hierro", color)


def mensula(m, f, a, b, vuelo, alto, ancho, color, slot="c_piedra", c=0.0):
    with m.en(0, 1):
        m.mensulas(f, a - ancho / 2 - ancho, a + ancho / 2 + ancho, b, 99, vuelo, alto, slot, color, c, ancho, extremos=False)


def chorreon(m, f, a0, a1, b0, b1, fuerza=.25, c0=-.3, c1=1.0):
    P = np.array([f.p(a, b, c) for a in (a0, a1) for b in (b0, b1) for c in (c0, c1)])
    m.manchas((P.min(0), P.max(0)), fuerza)


# ------------------------------------------------------------ escultura
def loft(m, f, secciones, slot, color, n=10, tapas=True, suave=60):
    """secciones: (a, b, c, ra, rc) de abajo arriba: anillos elípticos horizontales."""
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    V = np.concatenate([f.p(a + ra * np.cos(t), np.full(n, b), c + rc * np.sin(t)) for a, b, c, ra, rc in secciones])
    F = []
    for k in range(len(secciones) - 1):
        for i in range(n):
            A, B = k * n + i, k * n + (i + 1) % n
            C, D = B + n, A + n
            F += [(A, D, C), (A, C, B)]
    if tapas:
        u = (len(secciones) - 1) * n
        for i in range(1, n - 1):
            F += [(0, i, i + 1), (u, u + i + 1, u + i)]
    m.malla_suelta(V, F, slot, color, suave=suave, marco=f)


def placa(m, f, poli, c0, c1, slot, color):
    """Silueta extruida: polígono (a, b) con frente en c1."""
    p = np.asarray(poli, float)
    if geo.area(p) < 0:
        p = p[::-1]
    T = triangular(p)
    m.tri(f.p(p[:, 0], p[:, 1], c1)[T], slot, color, marco=f)
    q = np.roll(p, -1, 0)
    for (x0, y0), (x1, y1) in zip(p, q):
        m.cuad([[f.p(x0, y0, c0), f.p(x1, y1, c0), f.p(x1, y1, c1), f.p(x0, y0, c1)]], slot, color, marco=f)


def disco(m, f, a, b, r, c0, c1, slot, color, n=18, anillo=True):
    anillo = anillo and r > .25
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    placa(m, f, np.column_stack([a + r * np.cos(t), b + r * np.sin(t)]), c0, c1, slot, color)
    if anillo:
        with m.en(0):
            placa(m, f, np.column_stack([a + r * .55 * np.cos(t), b + r * .55 * np.sin(t)]), c1, c1 + .03, slot, color)


def mastil(m, s, t, z0, alto, r=.07):
    ce = (*XY(s, t), z0)
    m.torno(ce, [(r * 2.4, 0), (r * 2.4, .12), (r * 1.3, .3), (r, .5), (r * .55, alto - .1), (0, alto)], "c_acero", "#c9ccca", 8)
    m.torno((*XY(s, t), z0 + alto - .1), [(0, 0), (r * 1.2, .06), (r * 1.3, .14), (r * .8, .22), (0, .25)], "c_dorado", None, 8)


# ------------------------------------------------------------ versiones ligeras del kit (presupuesto de triángulos; solo en esta pieza)
def _recercado(m, f, h, ancho=.16, vuelo=.05, perfil=None, slot="c_piedra", color=None, c=0.0, hasta_abajo=True, cerrado=False, separa=0.0):
    """Marco de tres planos alrededor del hueco; en los arcos, con pocos tramos."""
    w = h.w / 2
    q = h.arco(10)[::-1] if h.flecha > 1e-4 else np.array([[h.a + w, h.b + h.h], [h.a - w, h.b + h.h]])
    Q = np.vstack([[[h.a + w, h.b]], q, [[h.a - w, h.b]]]) if hasta_abajo and h.h - h.flecha > 1e-4 else q
    with m.en(0, 1):
        m.barrido(f.p(Q[:, 0], Q[:, 1], c), f.n, [(ancho, 0), (ancho, vuelo * .6), (ancho * .45, vuelo), (0, vuelo), (0, 0)], slot, color, tapas=False, marco=f)


def _balaustrada(m, f, a0, a1, b, alto=.95, paso=.20, slot="c_piedra", color=None, c=0.0, grueso=.24, pedestales=0.0, radio=.065):
    z = alto * .14
    m.caja(f, a0, a1, b, b + z, c - grueso / 2, c + grueso / 2, slot, color, sin=("abajo", "atras"))
    m.caja(f, a0, a1, b + alto - z, b + alto, c - grueso / 2 - .02, c + grueso / 2 + .02, slot, color, sin=())
    for x in (np.linspace(a0, a1, max(1, round((a1 - a0) / pedestales)) + 1) if pedestales else (a0, a1)):
        m.caja(f, max(a0, x - grueso / 2), min(a1, x + grueso / 2), b + z, b + alto - z, c - grueso / 2, c + grueso / 2, slot, color, sin=("abajo", "arriba"))
    n = max(1, round((a1 - a0) / max(paso, .25)))
    h = alto - 2 * z
    with m.en(0):
        for x in a0 + (np.arange(n) + .5) * (a1 - a0) / n:
            m.torno(f.p(x, b + z, c), [(.6 * radio, 0), (radio, .3 * h), (.4 * radio, .72 * h), (.62 * radio, h)], slot, color, 6, marco=f)
    with m.en(1, 2):
        m.plano(f, a0, a1, b + z, b + alto - z, c, slot, "#8d867a")


kit.Malla.recercado = _recercado
kit.Malla.balaustrada = _balaustrada


def cinta(m, f, P, g, slot, color):
    """Pletina plana de cara a la calle a lo largo de puntos (a, b) sobre el plano c."""
    P = np.asarray(P, float)
    d = np.diff(P[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    o = np.stack([-d[:, 1], d[:, 0]], 1) * g / 2
    A, B, c = P[:-1, :2], P[1:, :2], P[:-1, 2]
    Q = np.stack([f.p(*(A - o).T, c), f.p(*(B - o).T, c), f.p(*(B + o).T, c), f.p(*(A + o).T, c)], 1)
    m.cuad(Q, slot, color, marco=f)


# de lejos se quitan las caras diminutas (por nivel, área mínima en m²); los cristales, con un mínimo menor, para que las ventanas sigan viéndose
_nivel = kit.Malla.nivel


def _nivel_ligero(m, n):
    d = _nivel(m, n)
    if n == 0:
        return d
    out = {}
    for s, (P, N, UV, C) in d.items():
        a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        ok = a > ({1: .012, 2: .2}[n] if s != "c_ventana" else .05)
        if ok.any():
            out[s] = (P[ok], N[ok], UV[ok], C[ok])
    return out


kit.Malla.nivel = _nivel_ligero
