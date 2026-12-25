"""Old St. Mary's y la casa parroquial de 660 California, en 1980.   python -X utf8 salida/old_st_marys/gen.py"""
import json
import math
import os
import sys

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
sys.path.insert(0, "D:/dev/san-francisco-1980/salida/old_st_marys")
from kit import *  # noqa: E402,F403
import cota  # noqa: E402
import texturas  # noqa: E402

Z0 = 28.45
LAD, GRA, PIE, NEG, CAP, TER = "#7a4b42", "#98908a", "#d6d0c0", "#1f1d1c", "#242a2a", "#a4604a"
S_L, S_P, S_G, S_N, S_T = "c_ladrillo_rojo", "c_piedra", "c_granito", "c_pintura", "c_terracota"


def marco(s, t, mira="sur", z=Z0):
    return Marco.calle(s, t, z, mira)


def suelo(s, t):
    x, y = geo.de_calle(s, t)
    return float(cota.cota(float(x), float(y)))


_muro = Malla.muro


def _muro_fino(self, f, a0, a1, b0, b1, huecos=(), *a, **k):
    with self.en(0):
        _muro(self, f, a0, a1, b0, b1, huecos, *a, cortes_a=tuple(np.arange(a0 + 1.3, a1 - .3, 1.3)), cortes_b=tuple(np.arange(max(b0, -5.0) + 1.3, b1 - .3, 1.3)), **k)
    with self.en(1, 2):
        _muro(self, f, a0, a1, b0, b1, huecos, *a, **k)


Malla.muro = _muro_fino


# ------------------------------------------------------------ formas

class Ojiva(Hueco):
    """Hueco de arco apuntado: flecha = lo que sube el arco desde el arranque (>= w/2)."""

    def arco(self, n=14):
        w, f = self.w / 2, self.flecha
        d = max(0.0, (f * f - w * w) / (2 * w))
        R = w + d
        t = np.linspace(math.pi, math.pi - math.atan2(f, d), max(4, n // 2) + 1)
        x, y = d + R * np.cos(t), R * np.sin(t)
        x = np.concatenate([x, -x[-2::-1]])
        y = np.concatenate([y, y[-2::-1]])
        x[len(x) // 2] = 0
        return np.column_stack([self.a + x, self.b + self.h - f + y])


def ojiva(a, b, w, clave, flecha=None, prof=.25):
    """Por cota de arranque de abajo (b) y de la clave."""
    return Ojiva(a, b, w, clave - b, flecha=flecha or w * .8, prof=prof)


def poli(m, f, pts, c, slot, color):
    q = np.asarray(pts, float)
    if geo.area(q) < 0:
        q = q[::-1]
    m.tri(f.p(q[:, 0], q[:, 1], c)[triangular(q)], slot, color, marco=f)
    return q


def extr(m, f, pts, c0, c1, slot, color):
    """Polígono (a, b) extruido de c0 a c1: cara delantera y cantos."""
    q = poli(m, f, pts, c1, slot, color)
    for i in range(len(q)):
        p, r = q[i], q[(i + 1) % len(q)]
        m.cuad([f.p([p[0], r[0], r[0], p[0]], [p[1], r[1], r[1], p[1]], np.array([c0, c0, c1, c1]))], slot, color, marco=f)


def banda(m, f, pts, ancho, vuelo, slot=S_N, color=NEG, c=0.0):
    """Moldura que sigue un camino (a, b) de izquierda a derecha, por encima de él."""
    q = np.asarray(pts, float)
    m.barrido(f.p(q[:, 0], q[:, 1], c), -f.n, [(0, 0), (0, -vuelo * .7), (ancho * .45, -vuelo), (ancho, -vuelo * .8), (ancho, 0)], slot, color, marco=f)


def guardapolvo(m, f, h, ancho=.14, vuelo=.10, slot=S_N, color=NEG, sep=.05, c=0.0, topes=True):
    g = Ojiva(h.a, h.b, h.w + 2 * sep, h.h + sep * 1.4, flecha=h.flecha + sep * 1.4)
    q = g.arco(20)
    with m.en(0):
        banda(m, f, q, ancho, vuelo, slot, color, c)
    with m.en(1):
        banda(m, f, g.arco(8), ancho, vuelo, slot, color, c)
    if topes:
        for lado in (-1, 1):
            x = h.a + lado * (g.w / 2 + ancho * .5)
            with m.en(0):
                m.caja(f, x - .16, x + .16, q[0, 1] - .12, q[0, 1] + .02, c, c + vuelo, slot, color)


def marco_arco(m, f, h, grueso, c0, c1, slot, color):
    """Aro que sigue un hueco apuntado por dentro (jambas y arco)."""
    d = Ojiva(h.a, h.b + grueso, h.w - 2 * grueso, h.h - 2 * grueso, flecha=max(h.flecha - grueso, (h.w - 2 * grueso) / 2))
    for nivel, n in ((0, 20), (1, 6)):
        with m.en(nivel):
            q, r = h.arco(n), d.arco(n)
            for i in range(len(q) - 1):
                extr(m, f, [r[i], r[i + 1], q[i + 1], q[i]], c0, c1, slot, color)
            for x0, x1 in ((q[0, 0], r[0, 0]), (r[-1, 0], q[-1, 0])):
                extr(m, f, [(x0, h.b), (x1, h.b), (x1, q[0, 1]), (x0, q[0, 1])], c0, c1, slot, color)
            extr(m, f, [(r[0, 0], h.b), (r[-1, 0], h.b), (r[-1, 0], h.b + grueso), (r[0, 0], h.b + grueso)], c0, c1, slot, color)


def vidrio(m, f, h, c, slot="old_vidriera", color=None):
    q = np.vstack([[h.a - h.w / 2, h.b], [h.a + h.w / 2, h.b], h.arco(20)[::-1]])
    if geo.area(q) < 0:
        q = q[::-1]
    T = triangular(q)
    L = 1.0
    m.tri(f.p(q[:, 0], q[:, 1], c)[T], slot, color, UV=(np.stack([q[:, 0], -q[:, 1]], 1) / L)[T], marco=f)


def lanceta(m, f, h, color_marco="#6e6b66", alfeizar=True, c=0.0):
    """Ventana apuntada emplomada: vidriera, bastidor, parteluz y travesaños, alféizar de piedra."""
    z = c - h.prof
    vidrio(m, f, h, z)
    with m.en(0, 1):
        marco_arco(m, f, h, .07, z, z + .07, S_N, color_marco)
        m.caja(f, h.a - .025, h.a + .025, h.b, h.b + h.h - h.flecha * .55, z, z + .06, S_N, color_marco)
    with m.en(0):
        for y in np.arange(h.b + .55, h.b + h.h - h.flecha, .55):
            m.caja(f, h.a - h.w / 2 + .06, h.a + h.w / 2 - .06, y, y + .025, z, z + .035, S_N, color_marco)
        for lado in (-1, 1):                                             # cabezas de las dos lancetas menores
            g = Ojiva(h.a + lado * h.w / 4, h.b, h.w / 2 - .06, h.h - h.flecha * .55, flecha=h.w * .28)
            banda(m, f, g.arco(10), .035, .05, S_N, color_marco, z)
    if alfeizar:
        m.caja(f, h.a - h.w / 2 - .1, h.a + h.w / 2 + .1, h.b - .14, h.b, c - h.prof, c + .09, S_P, "#b9ab97", bisel=.012)
        m.manchas(_caja_mundo(f, h.a - h.w / 2 - .1, h.a + h.w / 2 + .1, h.b - 1.4, h.b - .1), .3)


def _caja_mundo(f, a0, a1, b0, b1, c=.4):
    P = np.array([f.p(a, b, cc) for a in (a0, a1) for b in (b0, b1) for cc in (-.1, c)])
    return (P.min(0), P.max(0))


def cruz(m, f, a, b, alto, c=0.0, color=CAP, slot=S_N, grueso=.11, celta=False):
    g = grueso * alto
    y = b + alto * .68
    br = alto * .30
    m.caja(f, a - g / 2, a + g / 2, b, b + alto, c - g / 2, c + g / 2, slot, color, sin=())
    m.caja(f, a - br, a + br, y - g / 2, y + g / 2, c - g / 2 + .004, c + g / 2 - .004, slot, color, sin=())
    with m.en(0):
        for x, yy in ((a - br, y), (a + br, y), (a, b + alto)):            # remates trebolados
            for dx, dy in ((0, 0), (g * .55, 0), (-g * .55, 0), (0, g * .55)):
                m.torno(f.p(x + dx, yy + dy - g * .5, c), [(.01, 0), (g * .55, g * .5), (.01, g)], slot, color, 6)
        if celta:
            t = np.linspace(math.pi, -math.pi, 17)
            q = np.column_stack([a + br * .6 * np.cos(t), y + br * .6 * np.sin(t)])
            m.barrido(f.p(q[:, 0], q[:, 1], c), -f.n, [(0, g * .3), (0, -g * .3), (g * .45, -g * .3), (g * .45, g * .3)], slot, color, marco=f)


def farol(m, f, a, b, c=0.0):
    """Farol hexagonal de forja con vidrio ámbar sobre ménsula."""
    m.caja(f, a - .05, a + .05, b - .55, b + .1, c, c + .05, S_N, "#141414")
    m.barras(f.p(a, b - .1, c + .03), f.p(a, b + .02, c + .28), .045, "c_hierro", "#141414")
    o = f.p(a, b, c + .3)
    m.torno(o, [(.02, -.12), (.07, -.06), (.19, 0), (.19, .05)], "c_hierro", "#161616", 6, suave=10)
    m.torno(o, [(.15, .05), (.17, .50)], S_N, "#b08a42", 6, suave=10)
    m.torno(o, [(.21, .50), (.21, .55), (.08, .70), (.02, .72), (.05, .78), (.01, .82)], "c_hierro", "#161616", 6, suave=10)
    with m.en(0):
        for k in range(6):
            t = math.radians(k * 60)
            d = f.u * math.sin(t) * .175 + f.n * math.cos(t) * .175
            m.barras(o + d + f.k * .05, o + d + f.k * .5, .025, "c_hierro", "#161616")


def bajante(m, f, a, b0, b1, c=0.0):
    m.bajante(f, a, b0, b1, color="#2d2b2a", c=c, d=.12)
    m.caja(f, a - .17, a + .17, b1, b1 + .3, c, c + .24, S_N, "#2d2b2a", bisel=.03)


def contrafuerte(m, f, a, ancho, b0, retallos, c=0.0, botaaguas=TER, ciego=False):
    """retallos = [(cota de arriba, vuelo), ...] de abajo arriba."""
    y = b0
    for i, (y1, v) in enumerate(retallos):
        yy = np.linspace(y, y1, max(1, math.ceil((y1 - y) / 1.3)) + 1)
        with m.en(0):
            for p0, p1 in zip(yy[:-1], yy[1:]):
                m.caja(f, a - ancho / 2, a + ancho / 2, p0, p1, c, c + v, S_L, LAD, sin=("atras", "arriba", "abajo"))
        with m.en(1, 2):
            m.caja(f, a - ancho / 2, a + ancho / 2, y, y1, c, c + v, S_L, LAD)
        v2 = retallos[i + 1][1] if i + 1 < len(retallos) else 0.0
        alto = (v - v2) * 1.5 + .12
        x0, x1 = a - ancho / 2 - .03, a + ancho / 2 + .03
        sl, col = (S_T, botaaguas) if botaaguas == TER else (S_P, botaaguas)
        m.cuad([f.p([x0, x1, x1, x0], [y1, y1, y1 + alto, y1 + alto], np.array([c + v + .05, c + v + .05, c + v2, c + v2]))], sl, col, marco=f)
        m.caja(f, x0, x1, y1 - .08, y1, c, c + v + .05, sl, col, sin=("atras", "arriba"))
        for x, sg in ((x0, 0), (x1, 1)):
            P = f.p([x] * 3, [y1, y1, y1 + alto], np.array([c + v2, c + v + .05, c + v2]))
            m.tri(P[None] if sg else P[::-1][None], sl, col, marco=f)
        if ciego and y1 - y > 3:                                           # arquillo ciego en relieve
            g = Ojiva(a, y + .5, ancho * .5, y1 - y - .9, flecha=ancho * .4)
            with m.en(0, 1):
                marco_arco(m, f, g, .07, c + v, c + v + .05, S_L, "#763d33")
        y = y1


def almenas(m, f, a0, a1, b, c=0.0, grueso=.3, paso=1.05, color_piedra="#c9c0ae"):
    n = max(1, round((a1 - a0) / paso))
    p = (a1 - a0) / n
    for i in range(n):
        x = a0 + p * i
        m.caja(f, x + p * .08, x + p * .62, b, b + .5, c - grueso, c, S_L, LAD, sin=("abajo",))
        with m.en(0, 1):
            m.caja(f, x + p * .05, x + p * .65, b + .5, b + .58, c - grueso - .03, c + .05, S_P, color_piedra, sin=(), bisel=.01)
            m.caja(f, x + p * .65, x + p * 1.05, b, b + .07, c - grueso - .03, c + .05, S_P, color_piedra, sin=())


def zocalo(m, f, a0, a1, b_abajo, b_arriba, huecos=(), c=0.0, piedra=True):
    """Basamento de granito en sillares y su vierteaguas."""
    pies = []
    for a in np.linspace(a0, a1, 6):
        S, T = geo.a_calle(*f.p(a, 0, c + .2)[:2])
        pies.append(suelo(float(S), float(T)) - f.o[2])
    bajo = max(b_abajo, min(b_arriba - .42, min(pies) - .5))
    bajo = b_arriba - .42 * math.ceil((b_arriba - bajo) / .42)
    with m.en(0):
        m.sillares(f, a0, a1, bajo, b_arriba, .42, .95, S_G, GRA, saliente=.09, huecos=huecos, c=c)
    with m.en(1, 2):
        cortes = [a0] + [v for h in sorted(huecos, key=lambda h: h.a) for v in (h.a - h.w / 2, h.a + h.w / 2)] + [a1]
        for x0, x1 in zip(cortes[::2], cortes[1::2]):
            if x1 - x0 > .1:
                m.plano(f, x0, x1, bajo, b_arriba, c + .07, S_G, GRA)
    x = [a0] + [v for h in sorted(huecos, key=lambda h: h.a) if h.b < b_arriba + .2 for v in (h.a - h.w / 2, h.a + h.w / 2)] + [a1]
    for x0, x1 in zip(x[::2], x[1::2]):
        if x1 - x0 > .1:
            m.moldura(f, x0, x1, b_arriba, IMPOSTA, .14, .18, S_P, "#b4aa9a", c=c)
    m.manchas(_caja_mundo(f, a0, a1, b_abajo, b_abajo + 3.5, .6), .25, "#2e2a24", False)


def pasamanos(m, P, alto=.9, color="#131313"):
    """Barandilla de tubo negro siguiendo una polilínea de puntos del suelo."""
    P = np.asarray(P, float)
    up = np.array([0, 0, alto])
    m.barras(P[:-1] + up, P[1:] + up, .055, "c_hierro", color, 6)
    with m.en(0, 1):
        for p0, p1 in zip(P[:-1], P[1:]):
            n = max(1, int(np.linalg.norm(p1 - p0) / .9))
            Q = p0 + (p1 - p0) * np.linspace(0, 1, n + 1)[:, None]
            m.barras(Q, Q + up, .035, "c_hierro", color)


def escalinata(m, f, a0, a1, b_pie, b_umbral, huella, c0, barandas=True):
    n = max(1, round((b_umbral - b_pie) / .165))
    c1 = m.escalones(f, a0, a1, b_pie, b_umbral, huella, S_G, "#aaa49c", c0=c0, n=n)
    if barandas:
        for x in (a0 + .18, a1 - .18):
            def p(c):
                S, T = geo.a_calle(*f.p(x, 0, c)[:2])
                k = min(n, max(0, int((c1 - c) / huella) + 1))
                return np.array([*f.p(x, 0, c)[:2], max(suelo(float(S), float(T)), Z0 + b_pie + (b_umbral - b_pie) / n * k)])
            pasamanos(m, [f.p(x, b_umbral, c0 + .1), f.p(x, b_umbral, c0 + huella), p(c1 - huella * 2), p(c1 - .1)])


# ------------------------------------------------------------ piezas de la torre

# niveles de la torre (b sobre Z0), medidos con el ajuste de cámara de la foto frontal de 2017 (NOTAS.md)
B_RELOJ, R_RELOJ = 19.66, 1.38
B_ALF, B_ARCO, B_CORN = 22.93, 27.18, 27.95
PLACA_B, PLACA_ANCHO, PLACA_ALTO = 16.57, 3.36, 1.16


def reloj(m, f, a, b, r, esfera="old_reloj"):
    t = np.linspace(math.pi, -math.pi, 41)[:-1]
    cara = np.column_stack([a + r * .93 * np.cos(t), b + r * .93 * np.sin(t)])
    cara = cara[::-1] if geo.area(cara) < 0 else cara
    T = triangular(cara)
    uv = np.stack([.5 + (cara[:, 0] - a) / (1.86 * r), .5 - (cara[:, 1] - b) / (1.86 * r)], 1)
    m.tri(f.p(cara[:, 0], cara[:, 1], .14)[T], esfera, None, UV=uv[T], marco=f)
    q = np.column_stack([a + r * .90 * np.cos(t), b + r * .90 * np.sin(t)])
    with m.en(0):
        m.barrido(f.p(q[:, 0], q[:, 1], 0), -f.n, [(0, -.07), (.04, -.17), (.11, -.19), (.17, -.14), (.20, -.05), (.20, 0)], S_N, "#161616", cerrado=True, marco=f)
    with m.en(1, 2):
        m.barrido(f.p(q[::4, 0], q[::4, 1], 0), -f.n, [(0, -.17), (.19, -.17), (.19, 0)], S_N, "#161616", cerrado=True, marco=f)
    for ang, largo, g in ((-30, r * .50, .10), (90, r * .80, .07)):        # las cuatro en punto
        ang = math.radians(ang)
        d = np.array([math.cos(ang), math.sin(ang)])
        n = np.array([-d[1], d[0]])
        o = np.array([a, b])
        extr(m, f, [o - d * .2 + n * g * .35, o - d * .2 - n * g * .35, o + d * largo * .75 - n * g / 2, o + d * largo, o + d * largo * .75 + n * g / 2],
             .16 if g > .08 else .18, .175 if g > .08 else .195, S_N, "#b89a55")


def torrecilla(m, x, y, z):
    """z = alero del capuchón: fuste octogonal de ladrillo con saeteras sobre el machón, capuchón y florón."""
    o = np.array([x, y, z])
    m.torno(o, [(.50, -1.15), (.50, -.14), (.60, -.08), (.60, .0)], S_L, LAD, 8, suave=10)
    m.torno(o, [(.72, -.02), (.72, .12), (.55, .24), (.40, .55), (.16, .92), (.09, 1.05)], S_N, CAP, 8, suave=10)
    m.torno(o, [(.09, 1.05), (.21, 1.18), (.09, 1.3), (.06, 1.44), (.15, 1.52), (.01, 1.64)], S_N, CAP, 8)
    with m.en(0):
        for k in range(8):
            t = math.radians(k * 45 + 22.5)
            p = o + np.array([math.cos(t) * .68, math.sin(t) * .68, .1])
            m.torno(p, [(.09, 0), (.05, .16), (.01, .3)], S_N, CAP, 5)
            t = math.radians(k * 45)
            d = np.array([math.cos(t), math.sin(t), 0]) * .465
            m.barras(o + d + [0, 0, -.82], o + d + [0, 0, -.3], .07, S_N, "#241512")


def torre(m):
    caras = [(marco(597.9, 17.9, "sur"), 6.8), (marco(604.7, 17.9, "este"), 7.1), (marco(604.7, 25.0, "norte"), 6.8), (marco(597.9, 25.0, "oeste"), 7.1)]
    for i, (f, W) in enumerate(caras):
        am = W / 2
        campanas = [ojiva(am + d, B_ALF, .9, B_ARCO, .8, .35) for d in (-.74, .74)]
        huecos = list(campanas)
        # lancetas con lamas de los costados de la torre (delante de las medias fachadas)
        lancetas = [ojiva(a, 8.3, .7, 11.3, .6, .3) for a in {3: (5.0,), 1: (2.1,)}.get(i, ())]
        huecos += lancetas
        if i == 0:
            nicho = ojiva(am, 10.45, .9, 12.75, .6, .35)
            huecos += [Hueco(am, -.2, 4.2, 7.8, prof=.02), nicho]
        m.muro(f, 0, W, -8.0, B_CORN + .25, [h for h in huecos], S_L, LAD)
        for d in (-1.68, 1.68):                                              # arquillos ciegos bajo la cornisa (Welsh, 1983)
            with m.en(0, 1):
                marco_arco(m, f, Ojiva(am + d, 25.9, .42, 1.65, flecha=.36), .07, 0, .07, S_L, "#8a473c")
        for h in lancetas:
            vidrio(m, f, h, -.29, S_N, "#0d0c0c")
            with m.en(0, 1):
                for y in np.arange(8.45, 10.7, .24):
                    m.cuad([f.p([h.a - .35, h.a + .35, h.a + .35, h.a - .35], [y, y, y + .16, y + .16], np.array([-.07, -.07, -.24, -.24]))], S_N, "#4a4745", marco=f)
                marco_arco(m, f, h, .08, -.26, -.1, S_L, "#70392f")
            guardapolvo(m, f, h, .13, .11, sep=.02)
        if i in (1, 3):                                                      # hueco redondeado sobre la vertiente (oeste y este)
            g = ojiva(2.2, 16.75, .55, 17.5, .3, .05) if i == 3 else ojiva(4.9, 16.75, .55, 17.5, .3, .05)
            vidrio(m, f, g, .012, S_N, "#141212")
            with m.en(0, 1):
                marco_arco(m, f, g, .08, .0, .05, S_L, "#70392f")
        for h in campanas:                                                   # lamas del campanario
            vidrio(m, f, h, -.34, S_N, "#0d0c0c")
            with m.en(0, 1):
                for y in np.arange(B_ALF + .15, B_ARCO - 1.2, .3):
                    m.cuad([f.p([h.a - .45, h.a + .45, h.a + .45, h.a - .45], [y, y, y + .18, y + .18], np.array([-.03, -.03, -.22, -.22]))], S_N, "#8b888a", marco=f)
                    m.plano(f, h.a - .45, h.a + .45, y - .06, y, -.03, S_N, "#77747a")          # canto de la lama, que coge la luz
                marco_arco(m, f, h, .09, -.3, -.12, S_L, "#70392f")
            guardapolvo(m, f, h, .16, .13, sep=.02, topes=False)
        for d in (-.74, .74):
            m.caja(f, am + d - .58, am + d + .58, B_ALF - .18, B_ALF, 0, .12, S_P, "#b9a590", bisel=.012)
        for y, col in ((15.3, "#a98470"), (22.15, "#a98470")):
            m.moldura(f, .9, W - .9, y, IMPOSTA, .12, .2, S_P, col)
        m.moldura(f, 0, W, B_CORN, CORNISA, .22, .27, S_N, NEG, vueltas=(1, 1))
        reloj(m, f, am, B_RELOJ, R_RELOJ, "old_reloj_oeste" if i in (1, 3) else "old_reloj")
        # peto y gablete con rombo y cruz
        y0 = B_CORN + .25
        m.muro(f, 0, W, y0, 28.95, (), S_L, LAD)
        m.caja(f, 0, W, y0, 28.95, -.3, -.02, S_L, LAD, sin=("delante",))
        g = [(am - 1.25, 28.95), (am + 1.25, 28.95), (am + .3, 30.2), (am - .3, 30.2)]
        extr(m, f, g, -.3, 0, S_L, LAD)
        banda(m, f, [(am - 1.3, 29.0), (am - .3, 30.2), (am + .3, 30.2), (am + 1.3, 29.0)], .1, .1, S_P, "#8e7d6c")
        extr(m, f, [(am, 28.95), (am + .45, 29.42), (am, 29.9), (am - .45, 29.42)], 0, .07, S_N, CAP)
        extr(m, f, [(am, 29.1), (am + .3, 29.42), (am, 29.75), (am - .3, 29.42)], .07, .09, S_P, "#9d988c")
        m.caja(f, am - .34, am + .34, 30.2, 30.45, -.36, .06, S_N, CAP, sin=(), bisel=.03)
        cruz(m, f, am, 30.45, 2.05, -.15, CAP, celta=True, grueso=.15)
        for x0, x1 in ((.55, am - 1.3), (am + 1.3, W - .55)):
            almenas(m, f, x0, x1, 28.95, 0, .28, .7, "#8e6a58")
        for a in (.45, W - .45):                                             # contrafuertes en ángulo
            contrafuerte(m, f, a, .9, -8.0, [(7.5, .34), (14.2, .28), (22.2, .2), (27.6, .12)], ciego=True)
        if i in (0, 1, 3):
            m.manchas(_caja_mundo(f, 0, W, 25.8, 27.8), .2)
            m.manchas(_caja_mundo(f, 0, W, 13.8, 15.2), .18)
    # portada de piedra
    f, am = caras[0][0], 3.4
    abertura = Ojiva(am, 1.55, 3.3, 4.3, flecha=2.2, prof=.3)
    m.muro(f, am - 2.1, am + 2.1, -.2, 7.6, [abertura], S_P, PIE, c=.025)
    hu = abertura
    for k, (w, clave, col) in enumerate(((3.3, 5.85, "#d9d3c4"), (2.9, 5.6, "#cbc4b5"), (2.55, 5.38, "#bdb6a8"))):
        g = Ojiva(am, 1.55, w, clave - 1.55, flecha=w * .605)
        marco_arco(m, f, g, .2, -.28 * (k + 1), -.28 * k + .04, S_P, col)
        hu = g
    guardapolvo(m, f, abertura, .15, .14, S_P, "#e1dbcd", .03, .025)
    m.moldura(f, am - 2.2, am + 2.2, 7.6, IMPOSTA, .16, .24, S_P, "#c9c2b2", vueltas=(1, 1))
    for lado in (-1, 1):                                                   # enjutas con hojarasca y pilares del umbral
        tri = [(am + lado * 1.95, 5.45), (am + lado * .65, 5.45), (am + lado * 1.95, 3.6)]
        extr(m, f, tri, .04, .055, S_P, "#a39a88")
        with m.en(0):
            r = np.random.default_rng(7 + lado)
            for _ in range(70):
                u, v = r.random(2)
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                p = f.p(am + lado * (1.9 - 1.15 * u), 5.4 - 1.7 * v, .05)
                m.torno(p, [(.01, 0), (.07, .035), (.01, .09)], S_P, "#b4ab98", 5)
        m.caja(f, am + lado * 1.85 - .25, am + lado * 1.85 + .25, 1.55, 2.3, .03, .2, S_P, "#b9a798", bisel=.02)
        farol(m, f, am + lado * 1.85, 3.0, .05)
    # puerta y tímpano
    g = f.mueve(0, 0, -.84)
    hoja = Hueco(am, 1.55, 2.14, 2.0, prof=0.0)
    m.puerta(g, hoja, 2, "#38271d", montante=0, tirador="c_dorado")
    with m.en(0):
        for x in (am - 1.0, am + .06):
            for y in (1.95, 2.55, 3.15):
                m.caja(g, x, x + .94, y, y + .035, .0, .03, "c_hierro", "#161616")
    m.caja(g, am - 1.2, am + 1.2, 3.55, 3.95, -.02, .08, "c_madera", "#5a4030", bisel=.02)
    tim = Ojiva(am, 3.95, 2.1, .85, flecha=.85)
    vidrio(m, g, tim, .01)
    marco_arco(m, g, tim, .08, .01, .09, "c_madera", "#4c3526")
    for x in (-.66, -.33, 0, .33, .66):
        m.caja(g, am + x - .025, am + x + .025, 3.97, 4.75 - abs(x) * .7, .02, .08, "c_madera", "#4c3526")
    extr(m, g, [(am - .26, 3.97), (am, 3.55), (am + .26, 3.97), (am + .26, 4.15), (am - .26, 4.15)], .08, .14, S_P, "#d8d4c8")
    m.caja(g, am - .02, am + .02, 3.65, 4.1, .14, .155, S_N, "#3a3a3a")
    m.caja(g, am - .17, am + .17, 3.97, 4.01, .14, .155, S_N, "#3a3a3a")
    m.plano(g, am - 1.7, am + 1.7, 1.4, 1.56, .0, S_G, "#8d8880")
    m.caja(f, am - 2.0, am + 2.0, .9, 1.55, -.9, .32, S_G, "#a39d94", sin=("atras", "abajo"))
    g = marco(595.95, 20.3)
    m.muro(g, 0, 1.95, -8.0, 5.05, [Hueco(.95, 1.9, .28, 1.7, prof=.18)], S_L, LAD)
    vidrio(m, g, Ojiva(.95, 1.9, .28, 1.7, flecha=.15), -.16)
    for a0, a1 in ((.66, .81), (1.09, 1.24)):
        m.caja(g, a0, a1, 1.8, 3.7, 0, .04, S_P, "#c4bba9", bisel=.01)
    m.cuad([g.p([0, 0, 0, 0], [-8.0, -8.0, 5.05, 5.05], np.array([-1.4, 0, 0, -1.4]))], S_L, LAD, marco=g)
    m.caja(g, -.08, 1.95, 5.05, 5.4, -1.4, .08, S_P, "#b8ad9b", sin=(), bisel=.03)
    zocalo(m, g, 0, 1.95, -8.0, 1.25)
    # marco de la inscripción (las letras, de carteles)
    w, b0_, b1_ = PLACA_ANCHO / 2, PLACA_B - PLACA_ALTO / 2, PLACA_B + PLACA_ALTO / 2
    for a0, a1, b0, b1 in ((am - w, am + w, b1_ - .1, b1_), (am - w, am + w, b0_, b0_ + .1), (am - w, am - w + .1, b0_ + .1, b1_ - .1), (am + w - .1, am + w, b0_ + .1, b1_ - .1)):
        m.caja(f, a0, a1, b0, b1, 0, .09, S_N, "#171616", bisel=.02)
    m.plano(f, am - w + .1, am + w - .1, b0_ + .1, b1_ - .1, .012, S_N, "#141313")
    # hornacina con la Virgen
    nicho = ojiva(am, 10.45, .9, 12.75, .6, .35)
    vidrio(m, f, nicho, -.34, S_P, "#4f4a46")
    marco_arco(m, f, nicho, .09, -.08, .05, S_P, "#8d877c")
    m.torno(f.p(am, 9.8, .05), [(.05, 0), (.16, .12), (.24, .42), (.45, .55), (.45, .68)], S_P, "#bdb6a6", 8, suave=15)
    o = f.p(am, 10.5, .05)
    m.torno(o, [(.21, 0), (.20, .25), (.15, .70), (.19, .95), (.17, 1.12), (.07, 1.20), (.06, 1.24)], S_P, "#e8e5da", 14)
    m.torno(f.p(am, 11.72, .05), [(.02, 0), (.10, .06), (.11, .14), (.08, .21), (.02, .24)], S_P, "#e8e5da", 12)
    for lado in (-1, 1):
        m.barras(f.p(am + lado * .17, 11.45, .07), f.p(am + lado * .3, 11.1, .16), .08, S_P, "#e2dfd3", 8)
    d = f.p(am, 12.5, .05)
    m.torno(d, [(.45, 0), (.5, .1), (.46, .14)], S_N, "#2f4038", 12)
    m.torno(d, [(.46, .14), (.45, .35), (.34, .55), (.16, .68), (.05, .72), (.06, .8), (.02, .86)], S_N, "#34493f", 16)
    cruz(m, f, am, 13.34, .34, .05)
    # respiraderos y tirantes de hierro de la torre
    for a in (1.3, 5.5):
        m.caja(f, a - .03, a + .03, 3.0, 5.6, .34, .37, "c_hierro", "#181818")
        for y in (8.0, 15.0):
            m.torno(f.p(a, y, .0), [(.12, 0), (.11, .05), (.01, .07)], "c_hierro", "#181818", 8)
    # cubierta, aguja calada y cruz
    cx, cy = geo.de_calle(601.3, 21.45)
    q = [geo.de_calle(s, t) for s, t in ((598.1, 18.1), (604.5, 18.1), (604.5, 24.8), (598.1, 24.8))]
    T = [(float(x), float(y), Z0 + B_CORN + .25) for x, y in q]
    m.cuad([np.array(T)], "c_cubierta", "#3a3a3c")
    c = np.array([float(cx), float(cy), Z0])
    fx = caras[0][0]
    for k in range(4):
        d = (fx.u * (1 if k in (0, 1) else -1) + fx.n * (1 if k in (1, 2) else -1))
        m.barras(c + d * 1.0 + fx.k * 28.2, c + d * .10 + fx.k * 33.0, .12, "c_hierro", "#161616")
    for y0, y1 in ((28.4, 29.9), (29.9, 31.2), (31.2, 32.2), (32.2, 33.0)):
        w0, w1 = (1.0 - (y - 28.2) / 4.8 * .9 for y in (y0, y1))
        E = [fx.u + fx.n, fx.u - fx.n, -fx.u - fx.n, -fx.u + fx.n]
        for k in range(4):
            p, r = E[k], E[(k + 1) % 4]
            m.barras(c + p * w0 + fx.k * y0, c + r * w1 + fx.k * y1, .06, "c_hierro", "#161616")
            m.barras(c + p * w1 + fx.k * y1, c + r * w1 + fx.k * y1, .07, "c_hierro", "#161616")
    g = marco(601.3, 21.45)
    m.torno(g.p(0, 32.8, 0), [(.16, 0), (.26, .12), (.1, .3), (.09, .5)], "c_hierro", "#161616", 8)
    cruz(m, g, 0, 33.2, 2.4, 0, "#a89f8a", S_P, .13)
    for s, t in ((598.35, 18.35), (604.25, 18.35), (598.35, 24.55), (604.25, 24.55)):
        g = marco(s, t, "sur")
        m.caja(g, -.55, .55, B_CORN + .2, 28.75, -.55, .55, S_L, LAD, sin=("abajo",))
        m.caja(g, -.62, .62, 28.6, 28.75, -.62, .62, S_T, "#96604a", sin=("abajo",), bisel=.02)
        x, y = geo.de_calle(s, t)
        torrecilla(m, float(x), float(y), Z0 + 29.84)


# ------------------------------------------------------------ medias fachadas de California

def media_fachada(m, oeste):
    s0, W = (590.8, 7.1) if oeste else (604.7, 7.2)
    f = marco(s0, 21.7)
    y_ext, y_int = 12.2, 16.8
    a_ext, a_int = (0.0, W) if oeste else (W, 0.0)
    am = 3.75 if oeste else 3.5
    pa = 3.9 if oeste else 3.6
    vent = [ojiva(am + d, 6.1, .85, 9.0, .75, .3) for d in (-.66, .66)]
    puerta = Ojiva(pa, 1.6, 2.2, 3.1, flecha=1.35, prof=.45)
    m.muro(f, 0, W, -8.0, y_ext, vent + [puerta], S_L, LAD)
    g = [(0, y_ext), (W, y_ext), (a_int, y_int)]
    poli(m, f, g, 0, S_L, LAD)
    poli(m, f.mueve(W, 0, -.35, 180), [(W - a, b) for a, b in g], 0, S_L, "#6f3b31")
    pend = sorted([(a_ext, y_ext), (a_int, y_int)])
    banda(m, f, pend, .2, .22, S_N, NEG)
    banda(m, f, [(a, b + .2) for a, b in pend], .12, .25, S_P, "#8f8678")
    # paño rehundido (fotos de 2008 y 2017): lo marca un resalte de ladrillo bajo la vertiente y junto al contrafuerte
    def vert(x):
        return float(np.interp(x, [p[0] for p in pend], [p[1] for p in pend]))
    x0, x1 = (1.1, W) if oeste else (0.0, W - 1.1)
    extr(m, f, [(x0, vert(x0) - .85), (x1, vert(x1) - .85), (x1, vert(x1) - .1), (x0, vert(x0) - .1)], 0, .09, S_L, LAD)
    j0, j1 = (1.1, 1.65) if oeste else (W - 1.65, W - 1.1)
    extr(m, f, [(j0, 4.8), (j1, 4.8), (j1, vert(j1) - .85), (j0, vert(j0) - .85)], 0, .09, S_L, LAD)
    for h in vent:
        lanceta(m, f, h)
        guardapolvo(m, f, h, .15, .14)
    # puerta lateral: arco de ladrillo, moldura negra, montante de madera con vidriera y escudo
    marco_arco(m, f, puerta, .14, -.22, -.04, S_L, "#77402f")
    guardapolvo(m, f, puerta, .22, .2, sep=.06)
    g2 = f.mueve(0, 0, -.45)
    m.puerta(g2, Hueco(pa, 1.6, 1.9, 2.2, prof=0.0), 2, "#38271d", montante=0, tirador="c_dorado")
    m.caja(g2, pa - 1.05, pa + 1.05, 3.8, 4.1, -.02, .07, "c_madera", "#54392a", bisel=.015)
    tim = Ojiva(pa, 4.1, 1.7, .5, flecha=.5)
    vidrio(m, g2, tim, .0)
    marco_arco(m, g2, tim, .06, 0, .07, "c_madera", "#4c3526")
    extr(m, g2, [(pa - .18, 3.98), (pa, 3.7), (pa + .18, 3.98), (pa + .18, 4.12), (pa - .18, 4.12)], .07, .11, S_P, "#b39a52")
    b_pie = (suelo(s0 + pa, 18.6) - Z0) - .4
    escalinata(m, f, pa - 1.3, pa + 1.3, b_pie, 1.6, .3 if oeste else .23, 0.0)
    farol(m, f, pa + (1.55 if oeste else -1.55), 3.0)
    zocalo(m, f, 0, W, -8.0, 1.25, [Hueco(pa, -8, 2.6, 9.9)])
    # contrafuerte del extremo, con su pináculo de piedra
    a = .55 if oeste else W - .55
    contrafuerte(m, f, a, 1.1, -8.0, [(6.0, .45), (10.4, .3), (y_ext + .5, .16)], botaaguas="#c4bba9")
    m.caja(f, a - .5, a + .5, y_ext + .5, y_ext + 1.35, -.4, .2, S_L, LAD)
    extr(m, f, [(a - .58, y_ext + 1.35), (a + .58, y_ext + 1.35), (a, y_ext + 2.05)], -.45, .25, S_P, "#b8ad9b")
    bajante(m, f, (pa + 1.45) if oeste else (pa - 1.45), b_pie + .4, 6.3)
    m.caja(f, pa - 1.7, pa - 1.25, b_pie + .9, b_pie + 1.45, 0, .09, "c_acero", "#77766f", bisel=.02)
    with m.en(0):
        for y in np.arange(b_pie + 1.0, b_pie + 1.4, .08):
            m.caja(f, pa - 1.65, pa - 1.3, y, y + .025, .09, .1, S_N, "#2a2a28")
    m.manchas(_caja_mundo(f, 0, W, 9.5, 12.0), .2)


# ------------------------------------------------------------ costado de Grant, transepto y nave

def costado_grant(m):
    W = 28.3
    f = marco(590.8, 50.0, "oeste")                                          # a = 50 - t
    alto = 12.2
    vanos = [3.0, 8.5, 14.0, 24.6]
    vent = [ojiva(a, 5.2, 1.5, 10.6, 1.35, .35) for a in vanos]
    baja = [Hueco(a, .3, 1.1, 1.6, prof=.25) for a in (3.0, 8.5, 14.0)]
    pta = Ojiva(23.4, -.2, 1.5, 3.0, flecha=1.0, prof=.4)
    m.muro(f, 0, W, -6.0, alto, vent + baja + [pta], S_L, LAD)
    for h in vent:
        lanceta(m, f, h)
        guardapolvo(m, f, h, .17, .16)
    for h in baja:
        m.ventana(f, h, "fija", "#3b3632", paneles=(3, 3), vidrio="c_ventana")
        m.dintel(f, h, .16, S_P, "#b9ab97")
        m.alfeizar(f, h, S_P, "#b9ab97")
        with m.en(0):
            for x in np.arange(h.a - .45, h.a + .46, .15):
                m.barras(f.p(x, h.b, -.05), f.p(x, h.b + h.h, -.05), .02, "c_hierro", "#141414")
    m.puerta(f.mueve(0, 0, -.4), Hueco(23.4, -.2, 1.3, 2.15, prof=0.0), 2, "#38271d", montante=0, tirador="c_dorado")
    vidrio(m, f, Ojiva(23.4, 1.98, 1.3, .7, flecha=.66), -.38)
    guardapolvo(m, f, pta, .18, .16)
    for a in (.55, 5.75, 11.25, 16.8, 21.6, 27.7):
        contrafuerte(m, f, a, .95, -6.0, [(3.3, .55), (8.3, .42), (11.9, .24)], botaaguas="#d9d4c6")
    m.moldura(f, 0, W, 3.25, IMPOSTA, .09, .16, S_P, "#b4aa9a")
    almenas(m, f, 0, W, alto, 0, .35, 1.1)
    m.caja(f, 0, W, alto - .12, alto, -.35, .08, S_P, "#8d7563")
    # cuerpo bajo con su ventana gótica de piedra
    g = f.mueve(17.4, 0, 0)
    hg = ojiva(1.7, 3.6, 1.2, 6.3, .8, .2)
    frente = g.mueve(0, 0, .8)
    m.muro(frente, 0, 3.4, -6.0, 7.5, [hg], S_L, LAD)
    m.muro(marco(590.8, 50.0, "oeste").mueve(17.4, 0, 0, 90), -.0, 0, 0, 0, (), S_L, LAD)
    for x, cara in ((17.4, "a"), (20.8, "b")):
        P = f.p([x] * 4, [-6, -6, 7.5, 7.5], np.array([0, .8, .8, 0]))
        m.cuad([P if cara == "a" else P[[1, 0, 3, 2]]], S_L, LAD, marco=f)
    m.caja(frente, -.08, 3.48, 7.5, 7.72, -.8, .08, S_P, "#c4bba9", sin=("atras",), bisel=.02)
    m.caja(frente, 1.0, 2.4, 3.4, 6.75, 0, .05, S_P, "#d6d0c0") if False else None
    for a0, a1, b0, b1 in ((.9, 1.1, 3.45, 6.7), (2.3, 2.5, 3.45, 6.7), (.9, 2.5, 6.45, 6.75), (.9, 2.5, 3.3, 3.6)):
        m.caja(frente, a0, a1, b0, b1, 0, .07, S_P, "#d2cbbb", bisel=.015)
    lanceta(m, frente, hg, "#c9c2b2", alfeizar=False)
    arco = hg.arco(20)                                                       # enjutas de piedra bajo el guardapolvo recto (Welsh, 1983)
    medio = len(arco) // 2
    for mitad, x in ((arco[:medio + 1], 1.1), (arco[medio:][::-1], 2.3)):
        with m.en(0, 1):
            extr(m, frente, [(x, float(mitad[0, 1])), *[tuple(q) for q in mitad[1:]], (1.7, 6.45), (x, 6.45)], -.02, .03, S_P, "#cbc4b4")
    for x in (.84, 2.56):                                                    # orejas del guardapolvo
        with m.en(0, 1):
            m.caja(frente, x - .1, x + .1, 6.22, 6.45, 0, .1, S_P, "#c4bdad", bisel=.015)
    for lado in (-1, 1):                                                     # cabezas conopiales de la tracería
        g2 = Ojiva(1.7 + lado * .28, 4.35, .52, 1.15, flecha=.42)
        with m.en(0, 1):
            banda(m, frente, g2.arco(10), .06, .06, S_P, "#c9c2b2", -.2)
    t2 = np.linspace(math.pi, -math.pi, 13)
    with m.en(0):
        m.barrido(frente.p(1.7 + .15 * np.cos(t2), 5.75 + .15 * np.sin(t2), -.2), -frente.n, [(0, 0), (0, -.06), (.05, -.06), (.05, 0)], S_P, "#c9c2b2", marco=frente)
    # escalera de incendios
    with m.en(0, 1):
        for y in (3.9, 8.0):
            m.caja(f, 19.8, 22.4, y, y + .06, .25, 1.35, "c_hierro", "#121212", sin=())
            m.verja(f, 19.8, 22.4, y + .06, 1.0, .16, .02, color="#121212", c=1.33, puntas=False)
            for x in (19.82, 22.38):
                for c in (.3, .65, 1.0):
                    m.barras(f.p(x, y, c), f.p(x, y + 1.06, c), .025, "c_hierro", "#121212")
                m.barras(f.p(x, y + 1.05, .25), f.p(x, y + 1.05, 1.34), .04, "c_hierro", "#121212")
                m.barras(f.p(x, y - .9, .55), f.p(x, y, 1.3), .05, "c_hierro", "#121212")
        for x in (20.3, 20.85):
            m.barras(f.p(x, 1.6, 1.2), f.p(x + 1.1, 7.95, .6), .05, "c_hierro", "#121212")
        for k in range(20):
            u = k / 20
            m.barras(f.p(20.3 + 1.1 * u, 1.6 + 6.35 * u, 1.2 - .6 * u), f.p(20.85 + 1.1 * u, 1.6 + 6.35 * u, 1.2 - .6 * u), .03, "c_hierro", "#121212")
    for a in (6.4, 20.6, 27.0):
        bajante(m, f, a, -3.0, 11.2)
    for a in (25.6, 1.6):
        farol(m, f, a, 3.3)
    zocalo(m, f, 0, 17.4, -6.0, -.55, (), 0)
    zocalo(m, f, 20.8, W, -6.0, -.55, [Hueco(23.4, -8, 1.8, 9)], 0)
    m.manchas(_caja_mundo(f, 0, W, 10.4, 12.3), .22)
    m.manchas(_caja_mundo(f, 0, W, -3.0, 1.0, .9), .25, "#2a2520", False)
    # esquina de Grant con California: cuerpo bajo con su tejadillo
    for g, W2 in ((marco(588.4, 25.3, "oeste"), 3.6), (marco(588.4, 21.7, "sur"), 2.4)):
        sur = W2 == 2.4
        h = [ojiva(W2 / 2, 2.6, .8, 4.9, .65, .25)]
        m.muro(g, 0, W2, -6.0, 6.6, h, S_L, LAD)
        lanceta(m, g, h[0])
        guardapolvo(m, g, h[0], .12, .1)
        if sur:
            extr(m, g, [(0, 6.6), (W2, 6.6), (W2 / 2, 8.3)], -.3, 0, S_L, LAD)
            banda(m, g, [(0, 6.6), (W2 / 2, 8.3), (W2, 6.6)], .16, .16, S_P, "#b8ad9b")
        else:
            almenas(m, g, 0, W2, 6.6, 0, .3, .9)
        zocalo(m, g, 0, W2, -6.0, .7)
    for s0, s1 in ((588.4, 589.6), (589.6, 590.8)):
        y0, y1 = (6.6, 8.3) if s0 < 589 else (8.3, 6.6)
        P = [np.array([*map(float, geo.de_calle(s, t)), Z0 + y]) for s, t, y in ((s0, 21.75, y0), (s1, 21.75, y1), (s1, 25.3, y1), (s0, 25.3, y0))]
        m.cuad([np.array(P)], "c_pizarra", "#4b4e52")
    g = marco(590.8, 25.3, "norte")
    m.muro(g, 0, 2.4, -6.0, 7.4, (), S_L, LAD)


def transepto(m):
    W = 11.4
    f = marco(588.3, 61.4, "oeste")                                          # a = 61,4 - t
    am = W / 2
    alero, vert = 12.3, 17.8
    gran = Ojiva(am, 3.3, 4.4, 9.9, flecha=3.6, prof=.45)
    tiendas = [Hueco(a, -1.75, 2.6, 3.15, prof=.35) for a in (2.0, 5.7, 9.4)]
    m.muro(f, 0, W, -6.0, alero, [Hueco(a, h.b, h.w, h.h, prof=h.prof) for a, h in zip((2.0, 5.7, 9.4), tiendas)] + [Ojiva(am, 3.3, 4.4, alero - 3.3, flecha=3.6, prof=.45)], S_L, LAD) if False else None
    # el ventanal sube por encima del alero: el paño va por tiras hasta el vértice
    m.muro(f, 0, W, -6.0, 3.3, tiendas, S_L, LAD)
    q = gran.arco(32)
    techo = lambda a: vert - (vert - alero) * np.abs(a - am) / am
    for x0, x1 in ((0, gran.a - 2.2), (gran.a + 2.2, W)):
        poli(m, f, [(x0, 3.3), (x1, 3.3), (x1, float(techo(x1))), (x0, float(techo(x0)))], 0, S_L, LAD)
    xs = np.unique(np.append(q[:, 0], am))
    ys = np.interp(xs, q[:, 0], q[:, 1])
    for x0, x1, y0, y1 in zip(xs[:-1], xs[1:], ys[:-1], ys[1:]):
        poli(m, f, [(x0, y0), (x1, y1), (x1, float(techo(x1))), (x0, float(techo(x0)))], 0, S_L, LAD)
    m.jambas(f, gran, S_L, LAD)
    banda(m, f, [(0, alero), (am, vert), (W, alero)], .22, .2, S_P, "#c4bba9")
    cruz(m, f, am, vert + .2, 1.6, -.1, "#8d877c", S_P, .1, celta=True)
    # ventanal de tracería clara
    z = -gran.prof
    vidrio(m, f, gran, z)
    marco_arco(m, f, gran, .42, z, .06, S_P, "#c9c2b2")
    guardapolvo(m, f, gran, .2, .18, S_P, "#b9b1a0", .04, topes=False)
    for x in (-1.0, 0, 1.0):
        m.caja(f, am + x - .09, am + x + .09, 3.6, 10.4 if x == 0 else 10.1, z, z + .2, S_P, "#c6bfae")
    for y in (6.0, 6.55):
        m.caja(f, am - 1.9, am + 1.9, y, y + .14, z, z + .16, S_P, "#c6bfae")
    with m.en(0, 1):                                                         # banda de entrepaños calados entre los dos travesaños (Welsh, 1983)
        m.caja(f, am - 1.9, am + 1.9, 6.14, 6.55, z, z + .05, S_P, "#b4ad9c", sin=("atras", "arriba", "abajo"))
    for x in (-1.5, -.5, .5, 1.5):
        for d in (-.22, .22):
            with m.en(0):
                banda(m, f, Ojiva(am + x + d, 6.18, .34, .34, flecha=.2).arco(8), .045, .07, S_P, "#cbc4b4", z + .05)
        with m.en(0, 1):
            m.caja(f, am + x - .03, am + x + .03, 6.14, 6.55, z + .05, z + .1, S_P, "#c6bfae", sin=("atras", "arriba", "abajo"))
    for x in (gran.a - gran.w / 2 - .14, gran.a + gran.w / 2 + .14):          # ménsulas del guardapolvo en los arranques
        y = gran.b + gran.h - gran.flecha
        with m.en(0, 1):
            m.caja(f, x - .14, x + .14, y - .3, y + .05, 0, .2, S_P, "#b9b1a0", bisel=.04)
    for x in (-1.5, -.5, .5, 1.5):
        g = Ojiva(am + x, 3.6, .85, 2.3, flecha=.55)
        banda(m, f, g.arco(10), .1, .14, S_P, "#c6bfae", z)
        g = Ojiva(am + x, 6.7, .85, 3.6 - (abs(x) > 1) * .5, flecha=.6)
        banda(m, f, g.arco(10), .1, .14, S_P, "#c6bfae", z)
    for x in (-.95, .95):
        g = Ojiva(am + x, 9.0, 1.7, 2.6, flecha=1.3)
        banda(m, f, g.arco(14), .1, .15, S_P, "#c6bfae", z)
    t = np.linspace(math.pi, -math.pi, 25)
    for cx, cy, r in ((am, 11.9, .62),):
        m.barrido(f.p(cx + r * np.cos(t), cy + r * np.sin(t), z), -f.n, [(0, 0), (0, -.14), (.1, -.14), (.1, 0)], S_P, "#c6bfae", marco=f)
    m.caja(f, am - 2.4, am + 2.4, 2.9, 3.3, -.45, .14, S_P, "#c0b8a6", bisel=.03)
    # rosetón, huecos del andamio
    r = .48
    m.barrido(f.p(am + r * np.cos(t), 14.9 + r * np.sin(t), 0), -f.n, [(0, 0), (0, -.1), (.17, -.1), (.17, 0)], S_P, "#c6bfae", marco=f)
    for k in range(4):
        a = k * math.pi / 2
        m.torno(f.p(am + .22 * math.cos(a), 14.9 + .22 * math.sin(a) - .05, 0), [(.01, 0), (.13, .05), (.01, .1)], S_N, "#2b2a2c", 8)
    for x, y in ((-3, 9), (-3.6, 11), (3, 9), (3.6, 11), (-2, 13.6), (2, 13.6), (-1.2, 16), (1.2, 16)):
        m.caja(f, am + x - .07, am + x + .07, y, y + .14, 0, .012, S_N, "#231a17")
    # escaparates del local parroquial
    for h in tiendas:
        for a0, a1 in ((h.a - h.w / 2 - .22, h.a - h.w / 2), (h.a + h.w / 2, h.a + h.w / 2 + .22)):
            for k, y in enumerate(np.arange(h.b, h.b + h.h - .1, .45)):
                m.caja(f, a0 - (.1 if k % 2 and a0 < h.a else 0), a1 + (.1 if k % 2 and a0 > h.a else 0), y, min(y + .43, h.b + h.h), 0, .05, S_P, "#cfc8b8", bisel=.012)
        m.dintel(f, h, .28, S_P, "#cfc8b8", vuelo=.08, orejas=.26)
        m.escaparate(f, h, lunas=2, color="#2e2a27") if h.a != 5.7 else m.puerta(f.mueve(0, 0, -.35), Hueco(h.a, h.b, 2.5, h.h, prof=0.0), 2, "#2e2a27", montante=.6, tirador="c_dorado")
        with m.en(0):
            for x in np.arange(h.a - h.w / 2 + .2, h.a + h.w / 2, .28):
                m.barras(f.p(x, h.b + 2.2, -.2), f.p(x, h.b + h.h, -.2), .02, S_N, "#d0ccc0")
            for y in np.arange(h.b + 2.3, h.b + h.h, .25):
                m.barras(f.p(h.a - h.w / 2, y, -.2), f.p(h.a + h.w / 2, y, -.2), .02, S_N, "#d0ccc0")
    extr(m, f, [(5.25, 1.75), (6.15, 1.75), (6.15, 2.7), (5.25, 2.7)], 0, .06, S_P, "#b9b1a0")
    extr(m, f, [(5.45, 1.95), (5.95, 1.95), (5.95, 2.3), (5.7, 2.55), (5.45, 2.3)], .06, .1, S_P, "#8f887a")
    for a in (.5, W - .5):
        contrafuerte(m, f, a, 1.0, -6.0, [(3.0, .35), (8.6, .25), (alero + .2, .14)], botaaguas="#d9d4c6")
        m.caja(f, a - .5, a + .5, alero + .2, alero + 1.0, -.35, .14, S_L, LAD)
        m.caja(f, a - .58, a + .58, alero + 1.0, alero + 1.14, -.4, .2, S_P, "#c4bba9", sin=(), bisel=.02)
    bajante(m, f, .15 + 1.0, -2.0, 10.5)
    m.manchas(_caja_mundo(f, 0, W, 1.6, 2.9), .2)
    zocalo(m, f, 0, W, -6.0, -1.8, ())
    # costados del transepto
    g = marco(588.3, 50.0, "sur")
    m.muro(g, 0, 2.5, -6.0, alero, (), S_L, LAD)
    almenas(m, g, 0, 2.5, alero, 0, .3, .85)
    g = marco(590.8, 61.4, "norte")
    m.muro(g, 0, 2.5, -6.0, alero, (), S_L, LAD)
    g = marco(590.8, 64.2, "oeste")
    m.muro(g, 0, 2.8, -6.0, 11.0, (), S_L, LAD)


def cuerpo(m):
    """Muros del este y del norte, y cubiertas."""
    f = marco(611.9, 27.7, "este")                                           # a = t - 27,7
    vent = [ojiva(a, 4.6, 1.4, 10.0, 1.2, .3) for a in (3.0, 8.5, 14.0, 19.0)]
    m.muro(f, 0, 22.7, -8.0, 11.8, vent, S_L, LAD)
    for h in vent:
        lanceta(m, f, h)
        guardapolvo(m, f, h, .15, .12)
    for a in (.5, 5.75, 11.25, 16.5, 22.0):
        contrafuerte(m, f, a, .9, -8.0, [(3.3, .5), (8.0, .35), (11.4, .2)], botaaguas="#c9c2b2")
    almenas(m, f, 0, 22.7, 11.8, 0, .35, 1.1)
    for a in (6.5, 17.5):
        bajante(m, f, a, -6.0, 11.0)
    # norte y este del transepto, contra los vecinos
    for s, t, mira, W, alto in ((622.3, 64.2, "norte", 31.5, 11.5), (622.3, 50.4, "este", 13.8, 11.8), (611.9, 50.4, "sur", 10.4, 11.8)):
        g = marco(s, t, mira)
        h = [ojiva(a, 4.6, 1.1, 8.4, .9, .25) for a in np.arange(2.5, W - 1.5, 4.4)]
        m.muro(g, 0, W, -12.0, alto, h, S_L, "#7a4236")
        for x in h:
            lanceta(m, g, x)
        m.caja(g, 0, W, alto, alto + .2, -.3, .08, S_P, "#8d8172")

    def P(s, t, b):
        x, y = geo.de_calle(s, t)
        return np.array([float(x), float(y), Z0 + b])

    def faldon(A, slot="c_pizarra", color="#4a4d52"):
        m.cuad([np.array([P(*q) for q in A])], slot, color)

    faldon([(590.9, 22.0, 11.7), (601.3, 22.0, 19.3), (601.3, 55.7, 19.3), (590.9, 50.0, 11.7)])
    faldon([(601.3, 22.0, 19.3), (611.8, 22.0, 11.7), (611.8, 50.0, 11.7), (601.3, 55.7, 19.3)])
    faldon([(588.6, 50.0, 12.1), (590.9, 50.0, 11.7), (601.3, 55.7, 17.4), (588.6, 55.7, 17.4)])
    faldon([(590.9, 50.0, 11.7), (611.8, 50.0, 11.7), (622.1, 50.4, 11.7), (601.3, 55.7, 17.4)])
    faldon([(601.3, 55.7, 17.4), (622.1, 50.4, 11.7), (622.1, 55.7, 17.4), (601.3, 55.7, 17.4)])
    faldon([(588.6, 55.7, 17.4), (622.1, 55.7, 17.4), (622.1, 61.4, 11.6), (588.6, 61.4, 11.6)])
    faldon([(590.9, 61.4, 10.9), (622.1, 61.4, 10.9), (622.1, 64.1, 10.9), (590.9, 64.1, 10.9)], "c_cubierta", "#46464a")
    g = marco(622.2, 50.4, "este")
    poli(m, g, [(0, 11.8), (11.0, 11.8), (5.3, 17.6)], 0, S_L, "#7a4236")
    with m.en(0, 1):                                                        # claraboyas y ventiladores
        for t in (28, 36, 44):
            for s, b in ((594.5, 14.3), (608.1, 14.3)):
                o = P(s, t, b)
                m.torno(o, [(.22, -.3), (.22, .35), (.36, .42), (.02, .62)], "c_acero", "#6f7272", 10)
    for t in (30.0, 46.0):
        g = marco(601.3, t)
        cruz(m, g, 0, 19.3, .9, 0, "#55534e", celta=True)
    g = marco(590.8, 33.0, "oeste")
    cruz(m, g, 0, 12.8, 1.0, -.2, "#8d877c", S_P, celta=True)


# ------------------------------------------------------------ puente, pasarela y sacristía

def puente(m):
    f = marco(611.9, 21.8)
    W = 3.9
    arco = Ojiva(W / 2, -4.0, 2.9, 6.9, flecha=2.0, prof=.5)
    vid = [ojiva(W / 2 + d, 4.6, .9, 7.3, .75, .25) for d in (-.66, .66)]
    for g, hs in ((f, vid), (marco(615.8, 27.7, "norte"), vid)):
        m.muro(g, 0, W, -8.0, 9.6, [arco] + hs, S_L, LAD)
        guardapolvo(m, g, arco, .2, .14)
        for h in hs:
            lanceta(m, g, h)
            guardapolvo(m, g, h, .12, .1)
        almenas(m, g, 0, W, 9.6, 0, .3, .95)
        m.moldura(g, 0, W, 3.85, IMPOSTA, .09, .16, S_P, "#b4aa9a")
    for g in (marco(615.8, 22.25, "norte"), marco(611.9, 27.25, "sur")):           # la otra cara de cada muro, vista desde el paso
        m.muro(g, 0, W, -8.0, 2.95, [arco], S_L, "#6f3b31", jambas=False)
    g = marco(611.9, 21.7, "este")                                                 # hastial de levante sobre el puente
    m.muro(g, 0, 6.0, 9.0, 12.4, (), S_L, LAD)
    pie = suelo(613.85, 22.0) - Z0
    g = f.mueve(0, 0, -.3)
    with m.en(0, 1):
        for x in np.arange(.65, 3.3, .17):
            m.barras(g.p(x, pie, 0), g.p(x, float(np.interp(x, *arco.arco(20).T)) - .05, 0), .03, "c_hierro", "#131313")
        for y in (pie + .15, pie + 1.3, pie + 2.6):
            m.barras(g.p(.55, y, 0), g.p(3.35, y, 0), .05, "c_hierro", "#131313")
    # intradós del paso
    for x in (.5, 3.4):
        P = f.p([x] * 4, [-8, -8, 2.95, 2.95], np.array([-.4, -5.5, -5.5, -.4]))
        m.cuad([P if x < 2 else P[[1, 0, 3, 2]]], S_L, "#6f3b31", marco=f)
    m.cuad([f.p([.5, 3.4, 3.4, .5], [2.95] * 4, np.array([-5.5, -5.5, -.4, -.4]))], S_P, "#77716a", marco=f)
    m.cuad([f.p([0, W, W, 0], [9.5] * 4, np.array([0, 0, -5.9, -5.9]))], "c_cubierta", "#46464a", marco=f)


def pasarela(m):
    """Pasarela de madera calada de 1929, de la casa parroquial a la sacristía."""
    piso = suelo(625.85, 36.5) + 3.6 - Z0
    for f, L in ((marco(625.25, 40.7, "oeste"), 8.4), (marco(626.45, 32.3, "este"), 8.4)):
        col, osc = "#8d7a72", "#6d5e58"
        m.caja(f, 0, L, piso - .55, piso, -.12, 0, "c_madera", col, sin=())
        m.moldura(f, 0, L, piso - .1, IMPOSTA, .06, .1, "c_madera", col)
        m.caja(f, 0, L, piso + .92, piso + 1.0, -.1, .02, "c_madera", col, sin=())
        m.caja(f, 0, L, piso + 2.35, piso + 2.55, -.12, .02, "c_madera", col, sin=())
        for x in np.linspace(.08, L - .08, 4):
            m.caja(f, x - .07, x + .07, piso, piso + 2.4, -.11, .01, "c_madera", col, sin=())
            with m.en(0):
                for lado in (-1, 1):
                    m.barras(f.p(x, piso + 1.9, -.05), f.p(x + lado * .25, piso + 2.15, -.05), .06, "c_madera", col)
                    m.barras(f.p(x + lado * .25, piso + 2.15, -.05), f.p(x + lado * .42, piso + 2.36, -.05), .06, "c_madera", col)
        perfil = [(.04, 0), (.03, .12), (.07, .25), (.025, .36), (.05, .5), (.02, .62), (.075, .75), (.03, .86)]
        for x in np.arange(.25, L - .2, .2):
            with m.en(0):
                pts = [(x + d, piso + y) for d, y in perfil] + [(x - d, piso + y) for d, y in perfil[::-1]]
                extr(m, f, pts, -.07, -.04, "c_madera", col)
            with m.en(1):
                m.caja(f, x - .05, x + .05, piso, piso + .9, -.07, -.04, "c_madera", col, sin=())
        for x in (1.0, L - 1.0):
            m.barras(f.p(x, suelo(626, 36) - Z0 - .5, -.6), f.p(x, piso - .5, -.6), .18, "c_madera", osc)
    z = [(625.1, piso + 2.55), (625.85, piso + 3.05), (626.6, piso + 2.55)]
    for (s0, y0), (s1, y1) in zip(z[:-1], z[1:]):
        A = [np.array([*map(float, geo.de_calle(s, t)), Z0 + y]) for s, t, y in ((s0, 32.3, y0), (s1, 32.3, y1), (s1, 40.7, y1), (s0, 40.7, y0))]
        m.cuad([np.array(A)], "c_pizarra", "#44423f")
        m.cuad([np.array(A[::-1]) - [0, 0, .06]], "c_madera", "#5c4f49")
    A = [np.array([*map(float, geo.de_calle(s, t)), Z0 + piso]) for s, t in ((625.3, 32.3), (626.4, 32.3), (626.4, 40.7), (625.3, 40.7))]
    m.cuad([np.array(A)], "c_madera", "#6d5e58")
    m.cuad([np.array(A[::-1]) - [0, 0, .55]], "c_madera", "#4a403c")


def sacristia(m):
    alero = 34.0 - Z0
    for s, t, mira, W, ab in ((621.6, 40.7, "sur", 8.4, True), (630.0, 40.7, "este", 16.5, True), (630.0, 57.2, "norte", 8.4, False), (621.6, 50.4, "oeste", 9.7, False)):
        f = marco(s, t, mira)
        h = [Hueco(a, b, 1.0, 1.9, flecha=.25, prof=.2) for b in (-6.0, -2.4, 1.4) for a in np.arange(1.6, W - .8, 2.6)] if ab else []
        m.muro(f, 0, W, -12.0, alero, h, S_L, "#80463a")
        for x in h:
            m.ventana(f, x, "guillotina", "#5b4a40", paneles=(2, 2))
            m.alfeizar(f, x, S_P, "#a79c8a")
            m.dintel(f, x, .15, S_P, "#a79c8a")
        m.moldura(f, 0, W, alero - .15, IMPOSTA, .14, .25, S_P, "#8d8172")
    f = marco(621.6, 40.7, "sur")
    poli(m, f, [(0, alero), (8.4, alero), (4.2, alero + 2.6)], 0, S_L, "#80463a")
    banda(m, f, [(0, alero), (4.2, alero + 2.6), (8.4, alero)], .14, .15, S_P, "#9a8f80")
    g = marco(630.0, 57.2, "norte")
    poli(m, g, [(0, alero), (8.4, alero), (4.2, alero + 2.6)], 0, S_L, "#80463a")
    for (s0, y0), (s1, y1) in (((621.5, alero + .05), (625.8, alero + 2.65)), ((625.8, alero + 2.65), (630.1, alero + .05))):
        A = [np.array([*map(float, geo.de_calle(s, t)), Z0 + y]) for s, t, y in ((s0, 40.75, y0), (s1, 40.75, y1), (s1, 57.2, y1), (s0, 57.2, y0))]
        m.cuad([np.array(A)], "c_pizarra", "#4b4e52")


# ------------------------------------------------------------ casa parroquial de 1966

def casa(m):
    LC, HOR = "#8c4b3e", "#a9a59b"
    f = marco(615.8, 14.4)
    W = 14.2
    pisos = [29.8 - Z0, 32.85 - Z0, 35.9 - Z0]
    losa, corn = 29.5 - Z0, 39.0 - Z0
    pie = lambda a, t=14.4: suelo(615.8 + a, t) - Z0
    # planta alta
    vent = [Hueco(a, b + .55, 1.35, 2.2, prof=.22) for b in pisos for a in (7.3, 9.9, 12.5)]   # huecos altos (SFMTA M1876_18, 1974)
    m.muro(f, 0, W, losa, corn, vent, "c_ladrillo_rojo", LC)
    for k, h in enumerate(vent):
        for a0, a1 in ((h.a - h.w / 2 - .14, h.a - h.w / 2), (h.a + h.w / 2, h.a + h.w / 2 + .14)):
            m.caja(f, a0, a1, h.b, h.b + h.h, 0, .05, "c_ladrillo_rojo", "#80433a")
        m.ventana(f, h, "abatible", "#6c7072", "c_acero", paneles=(1, 2))
        with m.en(0, 1):                                                      # hoja ciega oscura a poniente del hueco (foto de 1974)
            m.plano(f, h.a - h.w / 2 + .03, h.a - h.w / 2 + .4, h.b + .03, h.b + h.h - .03, -.07, "c_pintura", "#3a302a")
        m.caja(f, h.a - h.w / 2 - .14, h.a + h.w / 2 + .14, h.b - .14, h.b, -.22, .1, "c_hormigon", HOR, bisel=.012)
        m.caja(f, h.a - h.w / 2 - .2, h.a + h.w / 2 + .2, h.b + h.h, h.b + h.h + .16, 0, .05, "c_hormigon", HOR)
        m.caja(f, h.a - h.w / 2 - .24, h.a + h.w / 2 + .24, h.b + h.h + .16, h.b + h.h + .24, 0, .22, "c_hormigon", "#b2aea4", bisel=.015)
        m.manchas(_caja_mundo(f, h.a - .8, h.a + .8, h.b - .9, h.b - .14), .22)
        if k >= 3:                                                            # balconcillos de hierro
            b = h.b - .12
            m.caja(f, h.a - .85, h.a + .85, b - .1, b, 0, .48, "c_hormigon", HOR)
            with m.en(0, 1):
                m.verja(f, h.a - .83, h.a + .83, b, .95, .13, .018, color="#17181a", c=.46, puntas=False)
                m.barras(f.p([h.a - .83, h.a - .83, h.a + .83], [b + .95] * 3, [0, .46, .46]), f.p([h.a - .83, h.a + .83, h.a + .83], [b + .95] * 3, [.46, .46, 0]), .045, "c_hierro", "#17181a")
    for y in pisos[1:]:
        m.caja(f, 6.2, W - .3, y - .06, y + .02, 0, .015, "c_ladrillo_rojo", "#70382f")
    m.cornisa(f, 0, W, corn - .25, LISO, .45, .55, "c_hormigon", "#aeaaa0", vueltas=(1, 1))
    # planta baja: pilares, antepecho, ventanales texturados
    yg = .0
    g = f.mueve(0, 0, -1.2)
    base = pie(7.0, 15.6) - .1
    vanos = [Hueco(a, pie(a, 15.6) + .9, 1.4, losa - .35 - pie(a, 15.6) - .9, prof=.08) for a in (3.2, 4.91, 6.62, 8.33, 10.04)]
    puerta = Hueco(11.75, pie(11.75, 15.6), 1.3, 2.75, prof=.2)
    pporche = Hueco(1.1, pie(1.1, 15.6), 1.25, 2.55, prof=.18)
    m.muro(g, 0, W, -8.0, losa, vanos + [puerta, pporche], "c_ladrillo_rojo", "#7d4136")
    for h in vanos:
        m.ventana(g, h, "fija", "#4a4d4f", "c_acero", paneles=(3, 4), vidrio="old_texturado")
        m.caja(g, h.a - h.w / 2, h.a + h.w / 2, h.b - .1, h.b, -.08, .08, "c_hormigon", HOR)
    for h in (puerta, pporche):
        m.puerta(g, h, 2 if h.w > 1.5 else 1, "#4a3022", montante=.35, tirador="c_dorado")
        m.caja(g, h.a - h.w / 2 - .1, h.a + h.w / 2 + .1, h.b - .08, h.b + .03, -.2, .25, "c_granito", "#8d8880")
    with m.en(0):
        for x in np.arange(puerta.a - .75, puerta.a + .8, .12):
            m.barras(g.p(x, puerta.b + .05, -.08), g.p(x, puerta.b + 2.35, -.08), .018, "c_hierro", "#141414")
        for y in (.3, 1.2, 2.2):
            m.barras(g.p(puerta.a - .8, puerta.b + y, -.07), g.p(puerta.a + .8, puerta.b + y, -.07), .03, "c_hierro", "#141414")
    for i in range(7):                                                        # los 7 pilares
        a = 2.35 + 1.708 * i
        m.caja(f, a - .2, a + .2, pie(a) - .8, losa, -.42, -.02, "c_hormigon_tablas", "#a5a198", sin=(), bisel=.02)
        m.manchas(_caja_mundo(f, a - .3, a + .3, pie(a), pie(a) + .9), .3, "#2e2a24", False)
    m.caja(f, 0, W, losa - .35, losa + .02, -1.2, .06, "c_hormigon", HOR, sin=("atras",), bisel=.02)
    tramos = ((2.55, 4.06), (4.06, 5.77), (5.77, 7.48), (7.48, 9.18), (9.18, 10.89), (10.89, 12.9))
    for x0, x1 in tramos:     # antepecho: zócalo de ladrillo y balaustrada clara de huecos estrechos (SFMTA M1876_18, 1974)
        b0, b1 = pie(x0), pie(x1)
        def faja(d0, d1, c0, c1, slot, color):
            extr(m, f, [(x0, b0 + d0), (x1, b1 + d0), (x1, b1 + d1), (x0, b0 + d1)], c0, c1, slot, color)
        extr(m, f, [(x0, min(b0, b1) - .6), (x1, min(b0, b1) - .6), (x1, b1 + .3), (x0, b0 + .3)], -.02, .14, "c_ladrillo_rojo", "#7a3f35")
        faja(.3, .42, -.02, .16, "c_prefabricado", "#d3cfc3")
        faja(1.02, 1.16, -.04, .18, "c_prefabricado", "#dcd8cc")
        with m.en(0, 1):
            n = max(1, round((x1 - x0) / .27))
            for x in x0 + (np.arange(n) + .5) * (x1 - x0) / n:
                y = float(np.interp(x, (x0, x1), (b0, b1)))
                m.caja(f, x - .065, x + .065, y + .42, y + 1.02, .02, .12, "c_prefabricado", "#d3cfc3", sin=("arriba", "abajo"))
        with m.en(2):
            faja(.42, 1.02, .06, .08, "c_prefabricado", "#b9b5aa")
    # porche de ladrillo y farol
    for a0, a1 in ((0, .32), (1.9, 2.15)):
        m.caja(f, a0, a1, pie(a0) - .8, pie(.0) + 2.85, -.3, .0, "c_ladrillo_rojo", LC, sin=())
    m.caja(f, -.05, 2.2, pie(0) + 2.85, pie(0) + 3.15, -1.2, .06, "c_ladrillo_rojo", LC, sin=("atras",))
    m.caja(f, -.08, 2.23, pie(0) + 3.15, pie(0) + 3.25, -1.2, .1, "c_hormigon", HOR, sin=("atras",))
    farol(m, g, 1.1, pie(1.1, 15.6) + 2.75, .02)
    # interfono y placa de 1966
    def lamina(a0, a1, b0, b1, c, uv):
        u0, v0, u1, v1 = uv
        m.cuad([f.p([a0, a1, a1, a0], [b0, b0, b1, b1], c)], "old_letras", None, UV=[np.array([[u0, v1], [u1, v1], [u1, v0], [u0, v0]])])
    b = pie(.16) + 1.25
    m.caja(f, .04, .29, b, b + .32, 0, .045, "c_bronce", "#8a6a3c", bisel=.01)
    lamina(.055, .275, b + .02, b + .30, .047, (.66, 0, 1.0, .42))
    b = pie(13.55) + .55
    m.caja(f, 13.03, 14.03, b - .05, b + 1.7, -.04, .03, "c_bronce", "#3a3128", bisel=.015)
    lamina(13.08, 13.98, b, b + 1.65, .033, (0, 0, .62, 1.0))
    # cubierta de doble faldón con remate de hormigón y casetón
    def P(s, t, z):
        x, y = geo.de_calle(s, t)
        return np.array([float(x), float(y), z])
    # perfil del láser: dos cubiertas a dos aguas paralelas a la calle, azotea hundida entre ellas y casetón a poniente
    perfil = [(14.2, 39.3), (18.0, 41.45), (20.0, 38.7), (26.5, 38.7), (29.3, 40.55), (32.5, 39.35)]
    for (t0, y0), (t1, y1) in zip(perfil[:-1], perfil[1:]):
        sl, col = ("c_cubierta", "#4a4a4c") if y0 == y1 else ("c_pizarra", "#56504c")
        m.cuad([np.array([P(615.8, t0, y0), P(630.0, t0, y0), P(630.0, t1, y1), P(615.8, t1, y1)])], sl, col)
    for t_, y_ in ((18.0, 41.45), (29.3, 40.55)):
        m.barras(P(615.8, t_, y_), P(630.0, t_, y_), .22, "c_hormigon", "#aaa69c")
    for x_, mira in ((630.0, "este"), (615.8, "oeste")):                     # hastiales de los dos faldones
        for tramo in (perfil[:3], perfil[3:]):
            g = marco(x_, 0.0, mira)
            sg = 1 if mira == "este" else -1
            poli(m, g, [(sg * t_, y_ - Z0) for t_, y_ in tramo] + [(sg * tramo[-1][0], 38.6 - Z0), (sg * tramo[0][0], 38.6 - Z0)], 0, "c_ladrillo_rojo", LC)
            m.barrido(np.array([P(x_, t_, y_) for t_, y_ in (tramo if mira == "este" else tramo[::-1])]), -g.n, [(0, .02), (0, -.14), (.16, -.14), (.16, .02)], "c_hormigon", "#aaa69c", marco=g)
    q = [np.array([float(v) for v in geo.de_calle(s_, t_)]) for s_, t_ in ((616.0, 21.6), (619.0, 21.6), (619.0, 24.6), (616.0, 24.6))]
    m.prisma(np.array(q), 38.7, 42.7, "c_hormigon", "#9d998f")
    for s_, t_ in ((622.0, 23.0), (626.5, 24.5)):                             # respiraderos de la azotea
        m.torno(P(s_, t_, 38.7), [(.2, 0), (.2, .6), (.34, .68), (.02, .85)], "c_acero", "#6f7272", 10)
    # costados y trasera
    for s, t, mira, L in ((630.0, 14.4, "este", 17.9), (630.0, 32.3, "norte", 14.2), (615.8, 32.3, "oeste", 17.9)):
        e = marco(s, t, mira)
        if mira == "este":
            aa, col_ = (), LC                                                 # testero de levante ciego (foto de 1974)
        elif mira == "oeste":
            aa, col_ = (12.6, 15.6), LC                                       # a = 32,3 - t: a la vista, junto a California
        else:
            aa, col_ = (3.0, 11.2), LC
        h = [Hueco(a, b + .85, 1.2, 1.65, prof=.2) for b in pisos for a in aa]
        if mira == "norte":
            h.append(Hueco(7.1, pisos[0] - 3.0, 2.4, 5.6, prof=.2))
        m.muro(e, 0, L, -9.0, corn, h, "c_ladrillo_rojo", col_)
        for x in h:
            m.ventana(e, x, "abatible", "#6c7072", "c_acero", paneles=(1, 2))
            m.caja(e, x.a - x.w / 2 - .1, x.a + x.w / 2 + .1, x.b - .12, x.b, -.2, .08, "c_hormigon", HOR)
            m.caja(e, x.a - x.w / 2 - .15, x.a + x.w / 2 + .15, x.b + x.h, x.b + x.h + .18, 0, .12, "c_hormigon", HOR)
        m.cornisa(e, 0, L, corn - .25, LISO, .45, .55, "c_hormigon", "#aeaaa0")
        bajante(m, e, L - .6, -5.0, corn - .5)
    m.manchas(_caja_mundo(f, 0, W, corn - 1.2, corn), .2)


# ------------------------------------------------------------ calle: escalinata, parterre, macetones

def entorno(m):
    f = marco(597.9, 17.9)
    escalinata(m, f, 1.0, 5.8, suelo(601.3, 14.6) - Z0 - .7, 1.55, .31, .32)
    for x0, x1 in ((.55, 1.0), (5.8, 6.25)):                                   # muretes de la escalinata
        extr(m, f, [(x0, -3.0), (x1, -3.0), (x1, 1.75), (x0, 1.75)], 0, 1.0, S_L, LAD)
        m.caja(f, x0 - .04, x1 + .04, 1.75, 1.87, 0, 1.05, S_G, "#a39d94", bisel=.02)
    zocalo(m, f, 0, .55, -8.0, 1.25)
    zocalo(m, f, 6.25, 6.8, -8.0, 1.25)
    # parterre del oeste: bordillo de granito y tierra con la cuesta
    pts = [(589.2, 15.3), (594.6, 15.3), (597.9, 15.3), (597.9, 18.5), (596.0, 18.5), (596.0, 21.6), (589.2, 21.6)]

    def P(s, t, d):
        x, y = geo.de_calle(s, t)
        return np.array([float(x), float(y), suelo(s, max(t, 0)) + d])

    for s0, s1, t0, t1 in ((589.2, 591.4, 15.3, 21.6), (591.4, 593.0, 15.3, 21.6), (596.0, 597.9, 15.3, 18.5)):
        m.cuad([np.array([P(s0, t0, .12), P(s1, t0, .12), P(s1, t1, .12), P(s0, t1, .12)])], "c_estuco", "#3d4628")
    for a, b in (((589.2, 15.3), (593.0, 15.3)), ((596.0, 15.3), (597.9, 15.3)), ((589.2, 15.3), (589.2, 21.6)), ((593.0, 15.3), (593.0, 21.6)), ((596.0, 15.3), (596.0, 18.5))):
        m.barras(P(*a, .08), P(*b, .08), .2, "c_granito", GRA)
    del pts
    # los macetones de la acera de Grant, con su laurel, los ponen «mobiliario» y «vegetacion» (z4-001, z5-003)


def escribir_placa(ruta):
    """Sitio de las letras de la inscripción (las pone `carteles`), en metros del juego."""
    f = marco(597.9, 17.9)
    p = f.p(3.4, PLACA_B, .02)
    h = f.p(3.4, 6.85, .03)
    d = {"centro": [round(float(v), 3) for v in p], "normal": [round(float(v), 4) for v in f.n], "ancho": PLACA_ANCHO - .2, "alto": PLACA_ALTO - .2,
         "calle": {"s": 601.3, "t": 17.88, "z": round(Z0 + PLACA_B, 3)},
         "lapida_hail": {"centro": [round(float(v), 3) for v in h], "ancho": 3.4, "alto": 1.0, "z": round(Z0 + 6.85, 3)}}
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    pz = Pieza("old_st_marys")
    for r, ficha in texturas.hacer(pz.dir).items():
        pz.material(r, **ficha)
    m = pz.malla("old_torre")
    torre(m)
    entorno(m)
    m = pz.malla("old_iglesia")
    media_fachada(m, True)
    media_fachada(m, False)
    costado_grant(m)
    transepto(m)
    cuerpo(m)
    puente(m)
    pasarela(m)
    sacristia(m)
    m = pz.malla("old_casa_parroquial")
    casa(m)
    final = pz.dir
    escribir_placa(final / "placa_torre.json")
    pz.dir = final / "_nuevo"                                                  # se escribe aparte y se sustituye
    pz.guardar(fuerza=.78)
    for f in pz.dir.iterdir():
        os.replace(f, final / f.name)
    pz.dir.rmdir()


if __name__ == "__main__":
    main()
