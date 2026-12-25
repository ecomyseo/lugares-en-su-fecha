"""Medidas, colores y piezas sueltas del Fairmont (ver NOTAS.md)."""
import math
import sys

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
from kit import *  # noqa: E402,F403
import cota as COTA  # noqa: E402
import geo  # noqa: E402

Z0 = 88.0          # arranque del piso de granito (acera de Mason)
TERRA = "#dcd6c6"  # terracota blanca (NRHP; fotos 2009 y 2022), algo apagada: la limpieza es de 1999-2000
TERRA2 = "#cbc2ab"  # cornisa y capiteles, más amarillentos
GRANITO = "#a5a29b"
HORMIGON = "#c6c1b4"
MARCO = "#2c2b28"  # carpintería oscura


def xy(s, t):
    x, y = geo.de_calle(s, t)
    return float(x), float(y)


def fac(s0, t0, s1, t1, z=Z0):
    """Marco de un paño de (s0,t0) a (s1,t1), de izquierda a derecha visto desde fuera, y su largo."""
    p, q = xy(s0, t0), xy(s1, t1)
    return Marco.entre(p, q, z), math.hypot(q[0] - p[0], q[1] - p[1])


def suelo(s, t):
    return float(COTA.cota(*xy(s, t)))


def camino(puntos, z):
    return np.array([[*xy(s, t), z] for s, t in puntos])


def banda(m, puntos, z, perfil, vuelo, alto, slot, color, cerrado=True):
    """Moldura que da la vuelta por los puntos (s,t), en sentido antihorario."""
    m.barrido(camino(puntos, z), (0, 0, 1), escala(perfil, vuelo, alto), slot, color, cerrado=cerrado)


def losa(m, f, forma, c0, c1, slot, color=None):
    """Placa de contorno (a, b) antihorario entre las profundidades c0 y c1: cara de delante y cantos."""
    q = np.asarray(forma, float)
    if geo.area(q) < 0:
        q = q[::-1]
    T = triangular(q)
    m.tri(f.p(q[:, 0], q[:, 1], c1)[T], slot, color, marco=f)
    r = np.roll(q, -1, 0)
    m.cuad(np.stack([f.p(q[:, 0], q[:, 1], c0), f.p(r[:, 0], r[:, 1], c0), f.p(r[:, 0], r[:, 1], c1), f.p(q[:, 0], q[:, 1], c1)], 1), slot, color, marco=f)


ROLLO = [(0, 0), (.7, .05), (1, .35), (1, .65), (.7, .95), (0, 1)]


def pilar_rollos(m, f, a0, a1, b0, b1, color=GRANITO, paso=.66, vuelo=.34, c=0.0):
    """Almohadillado de rollos del piso de granito: bandas redondeadas con junta honda."""
    n = max(1, round((b1 - b0) / paso))
    h = (b1 - b0) / n
    for i in range(n):
        y = b0 + h * i + .045
        col = varia(color, .045, m.azar)
        with m.en(0):
            m.moldura(f, a0, a1, y, ROLLO, vuelo, h - .09, "c_granito_claro", col, vueltas=(.12, .12), c=c)
    with m.en(1):
        m.caja(f, a0, a1, b0, b1, c, c + vuelo * .7, "c_granito_claro", color)


def dovelas(m, f, h, color=GRANITO, vuelo=.32, c=0.0):
    """Dovelas radiales con la clave larga sobre un arco de medio punto."""
    r = h.w / 2
    cy = h.b + h.h - r
    n = 7
    for i in range(n):
        g0, g1 = math.pi * (1 - i / n), math.pi * (1 - (i + 1) / n)
        g0, g1 = g0 - .022, g1 + .022
        ext = [1.05, 1.0, 1.2, 1.55, 1.2, 1.0, 1.05][i]
        gm = (g0 + g1) / 2
        forma = [(h.a + r * math.cos(g), cy + r * math.sin(g)) for g in (g0, gm, g1)]
        forma += [(h.a + (r + ext) * math.cos(g), cy + (r + ext) * math.sin(g)) for g in (g1, g0)]
        col = varia(color, .045, m.azar)
        with m.en(0):
            losa(m, f, forma, c, c + vuelo * (1.25 if i == 3 else 1), "c_granito_claro", col)


# Piso de granito, en metros sobre Z0 (HAER CA-12-4, 1981, y foto de 2009 con la cámara resuelta por las esquinas del edificio)
ALFEIZAR, CORONA, IMP0, IMP1 = 2.4, 6.5, 8.7, 9.5      # pie de los ventanales, clave del arco, y base y cima de la imposta
ARCO_W, PASO_R = 2.2, .70                              # ancho del ventanal y distancia entre rollos (nueve por paño)
ROLLOS = [ALFEIZAR + .35 + PASO_R * k for k in range(9)]


def cojin(m, f, eje, semi, vuelo=.36, puntas=("redonda", "redonda"), slot="c_granito_claro", color=GRANITO, dentro=.1, niv=0):
    """Rollo de granito por un camino (a, b): lomo redondeado y punta también redonda. semi: media altura en cada vértice del camino.
    puntas: redonda | inglete (sigue en la fachada de al lado) | recta."""
    eje, semi = np.asarray(eje, float), np.broadcast_to(np.asarray(semi, float), (len(eje),))
    nv, nu = ((9, 5), (5, 3), (3, 2))[niv]
    d = np.diff(eje, axis=0)
    l = np.linalg.norm(d, axis=1)
    acum = np.concatenate([[0], np.cumsum(l)])
    tot = acum[-1]
    e = min(.24, tot * .3)
    q = np.sin(np.linspace(0, math.pi / 2, nu))                          # muestreo de la punta: más denso donde gira
    ini = e * (1 - np.sqrt(np.clip(1 - q ** 2, 0, 1))) if puntas[0] == "redonda" else np.array([0.0])
    fin = tot - (e * (1 - np.sqrt(np.clip(1 - q ** 2, 0, 1))) if puntas[1] == "redonda" else np.array([0.0]))[::-1]
    u = np.unique(np.round(np.concatenate([ini, acum[1:-1], fin]), 4))
    x = np.stack([np.interp(u, acum, eje[:, k]) for k in (0, 1)], -1)
    h = np.interp(u, acum, semi)
    n0 = np.column_stack([-d[:, 1], d[:, 0]]) / l[:, None]
    k = np.clip(np.searchsorted(acum, u, side="right") - 1, 0, len(l) - 1)
    N = n0[k].copy()
    for j in range(1, len(eje) - 1):                                     # ingletes en los codos
        b = n0[j - 1] + n0[j]
        b /= np.linalg.norm(b)
        N[np.abs(u - acum[j]) < 1e-3] = b / max(.35, float(b @ n0[j]))
    cap = np.ones(len(u))
    if puntas[0] == "redonda":
        cap = np.minimum(cap, np.sqrt(np.clip(1 - (1 - np.clip(u / e, 0, 1)) ** 2, 0, 1)))
    if puntas[1] == "redonda":
        cap = np.minimum(cap, np.sqrt(np.clip(1 - (1 - np.clip((tot - u) / e, 0, 1)) ** 2, 0, 1)))
    v = -np.cos(np.linspace(0, math.pi, nv))
    lomo = (1 - np.abs(v) ** 2.6) ** (1 / 2.6)
    A = x[:, None, 0] + N[:, None, 0] * v * h[:, None]
    B = x[:, None, 1] + N[:, None, 1] * v * h[:, None]
    Cc = -dentro + (vuelo + dentro) * lomo[None] * cap[:, None]
    if puntas[0] == "inglete":
        A[0] -= np.maximum(Cc[0], 0)
    if puntas[1] == "inglete":
        A[-1] += np.maximum(Cc[-1], 0)
    P = np.asarray(f.p(A.ravel(), B.ravel(), Cc.ravel())).reshape(*A.shape, 3)
    gu, gv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    if puntas[0] == "redonda":
        gu[0] = gu[1]
    if puntas[1] == "redonda":
        gu[-1] = gu[-2]
    M = np.cross(gu, gv)
    M /= np.maximum(np.linalg.norm(M, axis=-1, keepdims=True), 1e-9)
    i, j = np.meshgrid(np.arange(len(u) - 1), np.arange(nv - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    G = lambda W: np.stack([W[i, j], W[i + 1, j], W[i + 1, j + 1], W[i, j + 1]], 1)
    m.cuad(G(P), slot, color, N=G(M), marco=f)


def cinta(m, f, eje, semi, c=.06, color=GRANITO):
    """Hilada lisa por un camino: lo que se ve entre dos rollos doblados. Con sus propios vértices, porque los del muro caen tapados y salen negros."""
    eje, semi = np.asarray(eje, float), np.asarray(semi, float)
    d = np.diff(eje, axis=0)
    n0 = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    N = np.vstack([n0[:1], n0[:-1] + n0[1:], n0[-1:]])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    N[1:-1] /= np.maximum((N[1:-1] * n0[1:]).sum(1), .5)[:, None]
    v = np.array([-1, -.45, .45, 1])
    Q = eje[:, None] + N[:, None] * (v[None, :, None] * semi[:, None, None])
    a, b = Q[..., 0], Q[..., 1]
    g = lambda W: np.stack([W[:-1, :-1], W[1:, :-1], W[1:, 1:], W[:-1, 1:]], -1).reshape(-1, 4)
    m.cuad(np.asarray(f.p(g(a), g(b), c)), "c_granito_claro", color, marco=f)


def almohadillado(m, f, L, arcos, extremos, color=GRANITO, c=0.0):
    """Piso rústico entero de un paño: rollos entre ventanales, hiladas dobladas sobre los arcos y claves. arcos: huecos; extremos: punta del rollo en cada lado del paño."""
    lados = [None] + list(arcos) + [None]
    r, cy = ARCO_W / 2, CORONA - ARCO_W / 2
    tetas = {5: 27, 6: 45, 7: 60, 8: 74}
    for i in range(len(lados) - 1):
        iz, de = lados[i], lados[i + 1]
        a0 = 0.0 if iz is None else iz.a + r
        a1 = L if de is None else de.a - r
        medio = (a0 + a1) / 2
        previo = None
        for k, y in enumerate(ROLLOS):
            col = varia(color, .05, m.azar)
            p, semi, pt = [], [], []
            for h, sg, fin in ((iz, 1, a0), (de, -1, a1)):
                if h is None:
                    q, s_, t_ = [(fin, y)], [.215], extremos[0 if sg == 1 else 1]
                elif k not in tetas:
                    q, s_, t_ = [(fin - sg * .07, y)], [.215], "redonda"
                else:
                    g = math.radians(tetas[k])
                    codo = h.a + sg * (y - cy) / math.tan(g)
                    codo = min(codo, medio - .06) if sg == 1 else max(codo, medio + .06)
                    q = [(h.a + sg * (r - .05) * math.cos(g), cy + (r - .05) * math.sin(g)), (codo, y)]
                    s_, t_ = [.125, .205], "redonda"
                p += q if sg == 1 else q[::-1]
                semi += s_ if sg == 1 else s_[::-1]
                pt.append(t_)
            for niv in (0, 1):
                with m.en(niv):
                    cojin(m, f, p, semi, puntas=pt, color=col, niv=niv)
            if previo is not None and len(previo) == len(p) > 2:
                with m.en(0, 1):
                    cinta(m, f, (np.asarray(previo) + np.asarray(p)) / 2, [.06 if w < .15 else .15 for w in semi], color=varia("#c9c6be", .04, m.azar))
            previo = p
            if k < 8 and k not in tetas:                                  # hilada lisa con su recuadro, entre rollo y rollo
                x0, x1 = a0 + (.2 if iz is not None else .3), a1 - (.2 if de is not None else .3)
                with m.en(0):
                    m.caja(f, x0, x1, y + PASO_R / 2 - .085, y + PASO_R / 2 + .085, 0, .06, "c_granito_claro", varia("#c9c6be", .04, m.azar))
    for h in arcos:                                                       # clave: ancha arriba, a plomo
        for niv in (0, 1):
            with m.en(niv):
                cojin(m, f, [(h.a, CORONA - .06), (h.a, IMP0 - .03)], [.15, .34], vuelo=.40, color=varia(color, .05, m.azar), niv=niv)


def ventanal(m, f, h, color="#4b4c4e"):
    """Ventanal de medio punto: un óculo redondo en el tímpano, travesaños que se curvan en la luz del centro y dos maineles (foto del usuario; fotos de 2008)."""
    r, cy, z = h.w / 2, h.b + h.h - h.w / 2, -h.prof
    m.ventana(f, h, "fija", color, marco=.08, cortina=("cortinas", .22) if m.azar.random() < .6 else ("nada", 0.0))
    x = r * .5
    with m.en(0, 1):
        for sg in (-1, 1):
            m.caja(f, h.a + sg * x - .045, h.a + sg * x + .045, h.b, cy, z - .05, z + .045, "c_pintura", color)
        t = h.b + (cy - h.b) * .775
        for sg in (-1, 1):
            m.caja(f, *sorted((h.a + sg * x, h.a + sg * r)), t - .04, t + .04, z - .05, z + .035, "c_pintura", color)

        def barra(p, q, g):
            p, q = np.array(p), np.array(q)
            n = np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p) * g
            losa(m, f, [p - n, q - n, q + n, p + n], z - .05, z + .04, "c_pintura", color)
        def arqueado(y, flecha, g):
            q = np.linspace(-1, 1, 9)
            for a, b in zip(q[:-1], q[1:]):
                barra((h.a + x * a, y + flecha * (1 - a * a)), (h.a + x * b, y + flecha * (1 - b * b)), g)
        arqueado(t, .07, .04)
        arqueado(cy, .13, .06)
        ro, yo = r * .43, cy + .13 + .05 + r * .43                        # el óculo: del travesaño a la clave
        g = np.linspace(0, 2 * math.pi, 25)
        for a, b in zip(g[:-1], g[1:]):
            barra((h.a + ro * math.cos(a), yo + ro * math.sin(a)), (h.a + ro * math.cos(b), yo + ro * math.sin(b)), .05)


PALMETA = [(-.2, 0), (.2, 0), (.2, .16), (.33, .34), (.2, .36), (.27, .55), (.11, .52), (0, .82), (-.11, .52), (-.27, .55), (-.2, .36), (-.33, .34), (-.2, .16)]


def antefijas(m, f, a0, a1, b, c, paso=.92):
    n = max(1, round((a1 - a0) / paso))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        with m.en(0):
            losa(m, f, [(a + x, b + y) for x, y in PALMETA], c - .1, c, "c_terracota", TERRA2)
        with m.en(1):
            if i % 2 == 0:
                losa(m, f, [(a - .25, b), (a + .25, b), (a, b + .7)], c - .1, c, "c_terracota", TERRA2)


def capitel_plano(m, f, a0, a1, b, alto, c):
    """Capitel corintio de pilastra: dos filas de hojas, volutas en las esquinas y ábaco."""
    w = a1 - a0
    m.caja(f, a0, a1, b, b + alto, c - .05, c + .03, "c_terracota", TERRA2)
    m.caja(f, a0 - .14, a1 + .14, b + alto * .86, b + alto, c, c + .22, "c_terracota", TERRA2, bisel=.02)
    with m.en(0):
        for k, x in enumerate((.17, .5, .83)):
            m.hoja(f.p(a0 + w * x, b + .03, c), f.n, .03, alto * .5, w * .36, "c_terracota", TERRA2, fina=False)
        for x in (.33, .67):
            m.hoja(f.p(a0 + w * x, b + .03, c), f.n, .02, alto * .76, w * .30, "c_terracota", TERRA2, fina=False)
        for x in (.06, .94):
            m.hoja(f.p(a0 + w * x, b + alto * .45, c), f.n, .06, alto * .42, w * .2, "c_terracota", TERRA2, fina=False, vuelta=1.9)
    with m.en(1):
        m.caja(f, a0 - .05, a1 + .05, b + alto * .4, b + alto * .86, c, c + .14, "c_terracota", TERRA2)


def pilastra_gigante(m, f, a, ancho=1.1, b0=13.5, b1=27.4):
    a0, a1 = a - ancho / 2, a + ancho / 2
    m.caja(f, a0 - .1, a1 + .1, b0, b0 + .55, 0, .34, "c_terracota", TERRA, bisel=.04)
    m.caja(f, a0, a1, b0 + .55, b1 - 1.3, 0, .24, "c_terracota", TERRA, sin=("atras", "arriba", "abajo"))
    capitel_plano(m, f, a0, a1, b1 - 1.3, 1.3, .24)


def chorreton(m, f, a, b, largo, ancho, rng, c=.012, color="#8d8573"):
    """Mancha de agua bajo un alféizar: tira muy fina que se deshace hacia abajo."""
    largo = m.caida(f, a, ancho + .2, b, largo)
    if largo < .05:
        return
    with m.en(0):
        C = np.array([[m.tinte("c_terracota", color)] * 2 + [m.tinte("c_terracota", TERRA)] * 2])
        x = a + (rng.random() - .5) * .2
        m.cuad([f.p([x - ancho * .15, x + ancho * .15, x + ancho / 2, x - ancho / 2], [b - largo, b - largo, b, b], c)], "c_terracota", C=C[:, ::-1])


def columnilla(m, f, a, b, alto, r, c, color=TERRA, slot="c_terracota"):
    """Columnita de edículo: basa, fuste y capitel en un solo torneado."""
    per = [(r * 1.4, 0), (r * 1.4, r * .6), (r, r * 1.1), (r * .84, alto - r * 1.4), (r * 1.3, alto - r * .5), (r * 1.3, alto)]
    with m.en(0):
        m.torno(f.p(a, b, c), per, slot, color, 8, marco=f)
    with m.en(1):
        m.torno(f.p(a, b, c), [(r, 0), (r * .85, alto)], slot, color, 5, marco=f)


def baranda(m, f, a0, a1, b, alto, paso, slot, color, c=0.0, grueso=.26, pedestales=0.0, radio=.1):
    """Balaustrada con balaustres ligeros (un tercio de los triángulos de kit.balaustrada)."""
    z = p = alto * .14
    m.caja(f, a0, a1, b, b + z, c - grueso / 2, c + grueso / 2, slot, color, sin=("abajo",))
    m.caja(f, a0, a1, b + alto - p, b + alto, c - grueso / 2 - .02, c + grueso / 2 + .02, slot, color, sin=())
    mach = np.linspace(a0, a1, max(1, round((a1 - a0) / pedestales)) + 1) if pedestales else np.array([a0, a1])
    for x in mach:
        with m.en(0, 1):
            m.caja(f, max(a0, x - grueso / 2), min(a1, x + grueso / 2), b, b + alto, c - grueso / 2 - .01, c + grueso / 2 + .01, slot, color, sin=("abajo",))
    n = max(1, round((a1 - a0) / paso))
    h = alto - z - p
    per = [(.6, 0), (.5, .12), (1, .33), (.38, .76), (.66, 1)]
    for x in a0 + (np.arange(n) + .5) * (a1 - a0) / n:
        if np.min(np.abs(mach - x)) < grueso * .75:
            continue
        with m.en(0):
            m.torno(f.p(x, b + z, c), [(r * radio, y * h) for r, y in per], slot, color, 6, marco=f)
    with m.en(1):
        for x in a0 + (np.arange(n // 2) + .5) * (a1 - a0) / max(n // 2, 1):
            m.plano(f, x - radio * .7, x + radio * .7, b + z, b + alto - p, c, slot, color)
    with m.en(2):
        m.plano(f, a0, a1, b + z, b + alto - p, c, slot, "#8d887d")
