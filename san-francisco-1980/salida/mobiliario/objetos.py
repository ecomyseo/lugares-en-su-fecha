"""Los modelos. Cada función recibe (m, L) con L = nivel de detalle 0, 1 o 2. Frente = +x, pie en z = 0."""
import json
import math
from functools import partial
from pathlib import Path

import numpy as np

from lib import Malla, unit

A = json.loads((Path(__file__).parent / "tex" / "atlas.json").read_text(encoding="utf-8"))
MODELOS = {}

# colores
OSCURO, GRIS, COBRA = "#31362f", "#8a8d8c", "#b9bcb6"
NEGRO, SEM = "#1c1e1b", "#23251f"
TURQ, ROJO_F, ROJO, CREMA_D, ORO, BRONCE = "#48b9a8", "#8d2a24", "#b8303a", "#e3d3a8", "#c29442", "#9c7f52"
GRANATE, CREMA_G, COBRE = "#5a1a22", "#c2ad77", "#54423c"


def modelo(nombre, colision="caja", sombra=True, dist=0, pantallas=(1.0, 0.25, 0.08)):
    def reg(f):
        MODELOS[nombre] = {"f": f, "colision": colision, "sombra": sombra, "distancia_max": dist, "pantallas": list(pantallas)}
        return f
    return reg


def seg(L, a, b, c):
    return (a, b, c)[L]


def bulon(m, x, y, z, col, r=0.012):
    m.torno([(r, z), (r, z + r), (0, z + r * 1.4)], 6, col, "mob_metal", c=(x, y, 0))


# ---------------------------------------------------------------- farolas de California
def poste_california(m, L, col, alto):
    n = seg(L, 14, 8, 4)
    perfil = [(0.17, -0.06), (0.17, 0.05), (0.135, 0.09), (0.13, 0.55), (0.115, 0.6), (0.11, 0.62), (0.07, alto)]
    if L == 2:
        perfil = [(0.13, -0.06), (0.07, alto)]
    m.torno(perfil, n, col, "mob_metal")
    if L == 0:
        for a in range(4):
            bulon(m, 0.145 * math.cos(a * math.pi / 2 + 0.78), 0.145 * math.sin(a * math.pi / 2 + 0.78), 0.06, col)
        m.caja((0.124, 0, 0.36), (0.012, 0.09, 0.22), col, "mob_metal", bisel=0.004)
        m.torno([(0.085, 0), (0.078, 0.02)], n, col, "mob_metal", c=(0, 0, alto - 0.02))
        m.torno([(0.072, alto), (0.05, alto + 0.05), (0, alto + 0.07)], n, col, "mob_metal")
        m.pegatina((0.107, 0.0, 1.55), 0, 0.1, 0.125, A["pegatina0"])
        m.pegatina((-0.104, 0.0, 1.95), 180, 0.09, 0.11, A["pegatina1"])
        # número de farola estarcido
        m.caja((0.1, 0, 2.55), (0.008, 0.07, 0.16), "#c9c7bc")


def luz_plana(m, L, col, x, z):
    """Luminaria de caja plana; x = arranque, sale hacia +x."""
    b = 0.05 if L == 0 else 0
    m.caja((x + 0.36, 0, z), (0.72, 0.34, 0.15), col, "mob_metal", bisel=b)
    if L < 2:
        m.caja((x + 0.42, 0, z - 0.085), (0.5, 0.27, 0.025), "#cfd0c4", "mob_vidrio")
        m.caja((x + 0.33, 0, z + 0.088), (0.55, 0.27, 0.028), col, "mob_metal", bisel=b)
    if L == 0:
        m.caja((x - 0.02, 0, z - 0.02), (0.1, 0.11, 0.11), col, "mob_metal")
        m.torno([(0.035, 0), (0.04, 0.05), (0, 0.065)], 8, "#6a6c66", "mob_vidrio", c=(x + 0.18, 0, z + 0.1))


def bezier(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def farola_plana(m, L, col=OSCURO, brazo=2.1, recto=False):
    alto = 8.35
    poste_california(m, L, col, alto)
    n = seg(L, 10, 6, 3)
    if recto:  # brazo largo horizontal (esquina de Powell)
        m.tubo([(0, 0, alto - 0.12), (brazo, 0, alto + 0.12)], (0.055, 0.045), n, col, "mob_metal")
        if L < 2:
            m.tubo([(0, 0, alto - 0.75), (brazo * 0.45, 0, alto - 0.07)], 0.022, seg(L, 6, 4, 3), col, "mob_metal")
        luz_plana(m, L, col, brazo - 0.05, alto + 0.12)
    else:  # brazo recto que sube en ángulo (HAER 1981)
        m.tubo([(0, 0, alto - 0.18), (0.14, 0, alto - 0.02), (brazo, 0, alto + 0.68)], (0.06, 0.055, 0.042), n, col, "mob_metal")
        luz_plana(m, L, col, brazo - 0.04, alto + 0.69)


def farola_cobra(m, L, col=OSCURO, cabeza=COBRA):
    alto = 8.0
    poste_california(m, L, col, alto)
    z = alto
    pts = bezier(*map(np.array, [(0, 0, z - 0.1), (0.05, 0, z + 0.85), (0.9, 0, z + 1.05), (1.9, 0, z + 0.92)]), seg(L, 12, 6, 3))
    m.tubo(pts, np.linspace(0.058, 0.038, len(pts)), seg(L, 10, 6, 3), col, "mob_metal")
    if L == 2:
        m.caja((2.2, 0, z + 0.88), (0.65, 0.28, 0.18), cabeza, "mob_metal")
        return
    n = seg(L, 14, 8, 4)
    # carcasa de cabeza de cobra: sección elíptica a lo largo de x
    xs = [1.86, 1.95, 2.12, 2.34, 2.52, 2.62]
    ry = [0.055, 0.085, 0.14, 0.17, 0.13, 0.03]
    m.tubo([(x, 0, z + 0.915 - 0.035 * (x - 1.86)) for x in xs], ry, n, cabeza, "mob_metal", plano=0.62)
    m.bola((2.36, 0, z + 0.82), (0.17, 0.115, 0.085), "#d7dbcb", "mob_vidrio", n, seg(L, 6, 4, 3))
    if L == 0:
        m.torno([(0.035, 0), (0.042, 0.04), (0, 0.055)], 8, "#7a7c76", "mob_metal", c=(2.12, 0, z + 0.98))
        m.torno([(0.06, 0), (0.06, 0.12)], 10, col, "mob_metal", c=(0, 0, z - 0.5))


for nom, f in (("farola_plana", farola_plana), ("farola_plana_gris", partial(farola_plana, col="#6f736d")),
               ("farola_plana_larga", partial(farola_plana, col="#6f736d", brazo=2.7, recto=True)),
               ("farola_cobra", farola_cobra), ("farola_cobra_gris", partial(farola_cobra, col=GRIS))):
    modelo(nom)(f)


# ---------------------------------------------------------------- farol negro ante el 1055
@modelo("farol_negro")
def farol_negro(m, L):
    n = seg(L, 12, 6, 4)
    perfil = [(0.17, -0.05), (0.17, 0.08), (0.12, 0.14), (0.1, 0.42), (0.13, 0.46), (0.07, 0.55), (0.045, 0.75), (0.036, 2.75), (0.065, 2.82), (0.035, 2.9), (0.05, 3.0)]
    if L == 2:
        perfil = [(0.12, -0.05), (0.04, 3.0)]
    m.torno(perfil, n, "#17181a", "mob_metal", estrias=8 if L == 0 else 0, hondo=0.14)
    pol = lambda a: [(a, -a), (a, a), (-a, a), (-a, -a)]
    m.prisma(pol(0.11), 3.0, 3.48, "#c9c6ae", "mob_vidrio", escala=1.45)
    if L < 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.tubo([(sx * 0.11, sy * 0.11, 3.0), (sx * 0.16, sy * 0.16, 3.48)], 0.012, 4, "#17181a", "mob_metal")
        m.prisma(pol(0.125), 2.97, 3.01, "#17181a", "mob_metal")
    m.prisma(pol(0.21), 3.48, 3.52, "#17181a", "mob_metal")
    m.prisma(pol(0.19), 3.52, 3.68, "#17181a", "mob_metal", escala=0.3)
    if L == 0:
        m.torno([(0.055, 3.68), (0.02, 3.72), (0.04, 3.76), (0, 3.83)], 8, "#17181a", "mob_metal")


# ---------------------------------------------------------------- farola de dragón (1925)
EJE_D0, EJE_D1 = 3.05, 4.62


def radio_fuste(z):
    return 0.098 - 0.02 * np.clip((z - 0.9) / 3.4, 0, 1)


def dragon(m, L, fase):
    """Un dragón enroscado: cola abajo, cabeza arriba, dos garras sujetando el farol."""
    N = seg(L, 40, 16, 6)
    t = np.linspace(0, 1, N)
    z = EJE_D0 + (EJE_D1 - EJE_D0 - 0.2) * t
    ang = fase + t * 2 * math.pi * 1.55
    grosor = np.interp(t, [0, 0.12, 0.45, 0.75, 0.9, 1.0], [0.007, 0.028, 0.055, 0.074, 0.066, 0.048])
    r = radio_fuste(z) + grosor * 0.75 + np.interp(t, [0.82, 1.0], [0, 0.07])
    P = np.stack([r * np.cos(ang), r * np.sin(ang), z], 1)
    cola = []
    if L == 0:  # voluta de la punta de la cola
        for i in range(9, 0, -1):
            b = i / 9 * 4.2
            rr = 0.055 * (1 - i / 14)
            tang = np.array((-math.sin(fase), math.cos(fase), 0))
            cola.append(P[0] - tang * rr * math.sin(b) + np.array((0, 0, rr * (math.cos(b) - 1))))
        P2 = np.concatenate([np.array(cola), P])
        g2 = np.concatenate([np.linspace(0.004, 0.006, 9), grosor])
    else:
        P2, g2 = P, grosor
    m.tubo(P2, g2, seg(L, 8, 5, 3), ORO, "mob_oro")
    if L == 2:
        return
    def llama(a, b, c, col="#d0a250"):  # lámina triangular de dos caras
        m.cara([a, b, c], col, "mob_oro")
        m.cara([c, b, a], col, "mob_oro")

    if L == 0:  # cresta dorsal continua, como llamas tumbadas hacia la cola
        for i in range(2, N - 2):
            fuera = unit((math.cos(ang[i]), math.sin(ang[i]), 0.9))
            tg = unit(P[i + 1] - P[i - 1])
            base = P[i] + fuera * grosor[i] * 0.85
            llama(base - tg * 0.03, base + tg * 0.028, base + fuera * (0.012 + grosor[i] * 0.55) - tg * 0.04)
    # cuello y cabeza
    a1 = ang[-1]
    rad = np.array((math.cos(a1), math.sin(a1), 0))
    tan = np.array((-math.sin(a1), math.cos(a1), 0))
    up = np.array((0, 0, 1.0))
    base = P[-1]
    cab = np.array((0.36 * math.cos(a1 + 0.14), 0.36 * math.sin(a1 + 0.14), EJE_D1 + 0.1))
    k_ = seg(L, 10, 4, 3)
    m.tubo(bezier(base, base + tan * 0.17 + rad * 0.07, cab - up * 0.2 + rad * 0.05, cab, k_),
           np.linspace(0.056, 0.042, k_), seg(L, 10, 5, 3), ORO, "mob_oro", tapas=False)
    fr = unit(rad * 0.6 + tan * 0.55 + up * 0.4)
    lat = unit(np.cross(up, fr))
    arr = np.cross(fr, lat)
    q = lambda f, l, a: cab + fr * f + lat * l + arr * a
    # cráneo y hocico de una pieza, con el morro respingón
    m.tubo([q(-0.05, 0, 0), q(-0.01, 0, 0.012), q(0.045, 0, 0.016), q(0.09, 0, 0.012), q(0.14, 0, 0.016), q(0.17, 0, 0.03)],
           [0.04, 0.064, 0.055, 0.034, 0.03, 0.016], seg(L, 12, 5, 4), ORO, "mob_oro", plano=0.85)
    if L == 0:
        m.tubo([q(-0.005, 0, -0.035), q(0.06, 0, -0.072), q(0.115, 0, -0.082), q(0.14, 0, -0.072)], [0.034, 0.024, 0.017, 0.008], 8, ORO, "mob_oro", plano=0.65)
        m.tubo([q(0.02, 0, -0.035), q(0.07, 0, -0.045), q(0.12, 0, -0.05)], [0.022, 0.014, 0.004], 6, "#7a1f1a", "mob_pintura")
        for l in (-1, 1):
            m.bola(q(0.038, l * 0.047, 0.04), 0.017, "#efe9d2", "mob_vidrio", 8, 5)
            m.bola(q(0.05, l * 0.054, 0.042), 0.008, "#0c0c0c", "mob_vidrio", 6, 4)
            m.tubo([q(0.0, l * 0.045, 0.062), q(0.04, l * 0.052, 0.072), q(0.075, l * 0.04, 0.052)], [0.012, 0.016, 0.006], 6, "#d9b466", "mob_oro")  # ceja
            m.bola(q(0.16, l * 0.017, 0.043), 0.012, ORO, "mob_oro", 6, 4)  # ollar
            # cuernos de ciervo
            m.tubo([q(-0.005, l * 0.028, 0.055), q(-0.055, l * 0.048, 0.11), q(-0.12, l * 0.056, 0.125)], [0.015, 0.01, 0.002], 6, "#e0c27a", "mob_oro")
            m.tubo([q(-0.05, l * 0.046, 0.105), q(-0.055, l * 0.066, 0.15)], [0.008, 0.001], 5, "#e0c27a", "mob_oro")
            # bigotes
            m.tubo(bezier(q(0.15, l * 0.024, 0.02), q(0.21, l * 0.08, 0.05), q(0.15, l * 0.13, -0.02), q(0.09, l * 0.12, -0.07), 8),
                   np.linspace(0.0055, 0.0015, 8), 4, "#e0c27a", "mob_oro", tapas=False)
            for k in range(4):  # colmillos
                x = 0.065 + k * 0.022
                llama(q(x, l * 0.022, -0.012), q(x + 0.012, l * 0.02, -0.012), q(x + 0.004, l * 0.024, -0.035), "#efe6c8")
            for k in range(6):  # melena: láminas tumbadas hacia atrás
                an = 1.35 - k * 0.45
                o = q(-0.01, l * 0.052 * math.cos(an), 0.05 * math.sin(an))
                punta = q(-0.13 + 0.008 * k, l * 0.115 * math.cos(an), 0.105 * math.sin(an) - 0.015)
                llama(o + arr * 0.022, punta, o - arr * 0.022, "#b8893a")
        for k in range(3):  # barba
            o = q(0.04 + 0.02 * k, 0, -0.082)
            llama(o + fr * 0.016, o - fr * 0.012, o - fr * 0.045 - arr * (0.06 - 0.01 * k), "#b8893a")
    # patas: (índice del cuerpo, destino)
    def pata(o, codo, mano):
        m.tubo([o, codo, mano], [0.042, 0.028, 0.018], seg(L, 7, 4, 3), ORO, "mob_oro")
        if L:
            return
        d = unit(mano - codo)
        s = unit(np.cross(d, (0, 0, 1.0)) if abs(d[2]) < 0.95 else np.cross(d, (1.0, 0, 0)))
        for k in (-1, 0, 1):
            p1 = mano + d * 0.028 + s * k * 0.022
            m.tubo([mano, p1, p1 + d * 0.01 - np.array((0, 0, 0.022))], [0.011, 0.008, 0.0015], 4, "#e0c27a", "mob_oro")
    alto_farol = EJE_D1 + 0.035
    for off in (-0.65, 0.75):  # garras delanteras, sujetan la base del farol
        a = a1 + off
        mano = np.array((0.25 * math.cos(a), 0.25 * math.sin(a), alto_farol))
        o = P[int(N * 0.93)]
        codo = (o + mano) / 2 + np.array((0.07 * math.cos(a), 0.07 * math.sin(a), -0.06))
        pata(o, codo, mano)
    for i, off in ((int(N * 0.5), 0.5), (int(N * 0.66), -0.55)):
        a = ang[i] + off
        o = P[i]
        codo = o + np.array((math.cos(a) * 0.085, math.sin(a) * 0.085, 0.05))
        rm = radio_fuste(o[2]) + 0.02
        mano = np.array((rm * math.cos(a + off), rm * math.sin(a + off), o[2] - 0.07))
        pata(o, codo, mano)


@modelo("farola_dragon", pantallas=(1.0, 0.3, 0.08))
def farola_dragon(m, L):
    n = seg(L, 16, 8, 5)
    o = 8 if L else 16
    # pedestal octogonal rojo con franjas crema y pie turquesa acampanado (foto de junio de 1982)
    base = [(0.33, -0.14, ROJO_F), (0.33, 0.12, CREMA_D), (0.285, 0.15, ROJO_F), (0.27, 0.19, CREMA_D), (0.27, 0.42, ROJO_F), (0.29, 0.45, CREMA_D), (0.29, 0.5, ROJO_F), (0.24, 0.56, CREMA_D), (0.225, 0.64, TURQ)]
    if L == 2:
        m.torno([(0.3, -0.14), (0.24, 0.64)], 6, ROJO_F)
    else:
        for (r0, z0, c0), (r1, z1, _) in zip(base[:-1], base[1:]):
            m.torno([(r0, z0), (r1, z1)], 8, c0, liso=False, fase=22.5)
        m.torno([(0.225, 0.64), (0.17, 0.66)], 8, ROJO_F, liso=False, fase=22.5)
        if L == 0:  # medallones ovalados del pedestal
            for k in range(8):
                with m.en(giro=k * 45):
                    m.bola((0.249, 0, 0.305), (0.012, 0.065, 0.088), CREMA_D, "mob_pintura", 8, 4)
                    m.bola((0.258, 0, 0.305), (0.008, 0.042, 0.062), ROJO_F, "mob_pintura", 6, 3)
    pie = [(0.17, 0.66), (0.185, 0.7), (0.15, 0.76), (0.122, 0.9), (0.108, 1.02), (0.128, 1.05), (0.108, 1.09)]
    if L < 2:
        m.torno(pie, o, TURQ, estrias=12 if L == 0 else 0, hondo=0.09)
        m.torno([(0.1, 1.09), (0.088, 2.88)], o, TURQ, estrias=12 if L == 0 else 0, hondo=0.13)
        m.torno([(0.088, 2.88), (0.12, 2.92), (0.092, 2.95), (0.108, 2.99), (0.084, 3.03)], n, TURQ)
        m.torno([(0.082, 3.03), (0.074, 4.3)], n, TURQ)
        # capitel rojo sobre los dragones
        m.torno([(0.074, 4.3), (0.115, 4.36), (0.12, 4.45), (0.075, 4.5), (0.08, 4.58), (0.14, 4.63)], n, ROJO)
    else:
        m.torno([(0.13, 0.64), (0.075, 4.6)], 5, TURQ)
    dragon(m, L, 0.0)
    dragon(m, L, math.pi)
    # farol hexagonal
    R = 0.265
    hexa = lambda r: [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
    m.prisma(hexa(R + 0.045), 4.63, 4.69, ROJO)
    m.prisma(hexa(R - 0.012), 4.69, 5.62, "#b9bdc2", "mob_vidrio", tapas=(False, False))
    m.prisma(hexa(R + 0.012), 5.62, 5.66, ROJO)
    ap = (R - 0.012) * math.cos(math.radians(30))
    if L < 2:
        for k in range(6):
            x, y = (R) * math.cos(math.radians(60 * k)), R * math.sin(math.radians(60 * k))
            m.caja((x, y, 5.27), (0.032, 0.032, 1.17), ROJO, giro=60 * k)
            with m.en(giro=60 * k + 30):
                w = R - 0.045
                # grecas arriba y abajo, y panel de hojas de bambú
                for z0, z1, uv in ((5.36, 5.615, A["greca"]), (4.71, 4.93, [A["greca"][0], A["greca"][3], A["greca"][2], A["greca"][1]])):
                    x_ = ap + 0.006
                    m.cara([(x_, -w / 2, z0), (x_, w / 2, z0), (x_, w / 2, z1), (x_, -w / 2, z1)], "#ffffff", "mob_calca", uv)
                m.cara([(ap + 0.008, -w / 2, 5.665), (ap + 0.008, w / 2, 5.665), (ap + 0.008, w / 2, 5.85), (ap + 0.008, -w / 2, 5.85)], "#ffffff", "mob_rotulo", A["bambu"])
    m.prisma(hexa(R - 0.02), 5.66, 5.86, "#7a241f", tapas=(False, False))
    if L < 2:
        for k in range(6):
            m.caja((R * 0.97 * math.cos(math.radians(60 * k)), R * 0.97 * math.sin(math.radians(60 * k)), 5.76), (0.03, 0.03, 0.2), ROJO, giro=60 * k)
    # tejadillo de pagoda: faldón cóncavo con las esquinas levantadas
    nl = seg(L, 8, 3, 1)  # tramos por lado
    perfil = [(0.45, 5.86), (0.34, 5.93), (0.24, 6.02), (0.16, 6.14), (0.085, 6.27)]
    if L == 2:
        perfil = [(0.45, 5.88), (0.08, 6.27)]

    def pt(i, k, u):
        r, z = perfil[i]
        a0, a1 = math.radians(60 * k), math.radians(60 * (k + 1))
        p0 = np.array((math.cos(a0), math.sin(a0)))
        p1 = np.array((math.cos(a1), math.sin(a1)))
        q = (p0 * (1 - u) + p1 * u) * r
        sube = abs(2 * u - 1) ** 3
        peso = max(0, 1 - i / 2.0)
        onda = 0.012 * abs(math.sin(u * math.pi * 7)) if (i == 0 and L == 0) else 0
        q = q * (1 + 0.1 * sube * peso)
        return (q[0], q[1], z + 0.11 * sube * peso - onda)

    for k in range(6):
        for j in range(nl):
            u0, u1 = j / nl, (j + 1) / nl
            for i in range(len(perfil) - 1):
                q = [pt(i, k, u0), pt(i, k, u1), pt(i + 1, k, u1), pt(i + 1, k, u0)]
                col = "#c43a40" if (L == 0 and j % 2) else ROJO
                m.cara(q, col)
            if L < 2:  # intradós y canto
                a, b = pt(0, k, u0), pt(0, k, u1)
                m.cara([b, a, (a[0] * 0.55, a[1] * 0.55, 5.86), (b[0] * 0.55, b[1] * 0.55, 5.86)], "#6e1c1c")
        if L == 0:  # nervios del tejado
            m.tubo([pt(i, k, 0) for i in range(len(perfil))], 0.016, 6, ROJO)
    if L < 2:
        for k in range(6):  # volutas de las esquinas y campanillas
            with m.en(giro=60 * k):
                x, z = 0.49, 5.975
                espiral = []
                for i in range(seg(L, 12, 6, 3)):
                    s = i / (seg(L, 12, 6, 3) - 1)
                    b = -2.0 + s * 6.0
                    rr = 0.062 * (1 - 0.72 * s)
                    espiral.append((x + rr * math.cos(b), 0, z + 0.018 + rr * math.sin(b)))
                m.tubo(espiral, np.linspace(0.022, 0.011, len(espiral)), seg(L, 5, 4, 3), ROJO)
                if L == 0:
                    m.tubo([(0.505, 0, 5.95), (0.54, 0, 5.9), (0.51, 0, 5.84), (0.505, 0, 5.78)], 0.005, 4, "#b9b9ad", "mob_metal")
                    for zc, rc in ((5.78, 0.036), (5.67, 0.03)):
                        m.torno([(rc * 1.1, zc - 0.062), (rc * 0.78, zc - 0.045), (rc * 0.6, zc - 0.012), (0.006, zc)], 8, BRONCE, "mob_oro", c=(0.505, 0, 0))
    # remate
    rem = [(0.09, 6.26), (0.105, 6.29), (0.06, 6.32), (0.048, 6.36), (0.07, 6.39), (0.066, 6.42), (0.035, 6.44), (0.045, 6.49)]
    if L < 2:
        m.torno(rem[:3], n, "#c9c8c0", "mob_metal")
        m.torno(rem[2:4], n, ROJO)
        m.torno(rem[3:6], n, "#c9c8c0", "mob_metal")
        m.torno(rem[5:], n, ROJO)
        m.torno([(0.045, 6.49), (0.045, 6.53), (0, 6.54)], n, "#1c2f6e", "mob_vidrio")
    else:
        m.torno([(0.08, 6.26), (0, 6.52)], 5, ROJO)


# ---------------------------------------------------------------- semáforos
def cabeza(m, L, z, verde, col="#181a15"):
    """Cabeza de tres lentes con viseras; centro en z, mira a +x, separada del poste."""
    b = 0.035 if L == 0 else 0
    if L == 2:
        m.caja((0.27, 0, z), (0.2, 0.3, 0.9), col, "mob_metal")
        m.caja((0.375, 0, z - 0.29 if verde else z + 0.29), (0.012, 0.19, 0.19), "#17e28a" if verde else "#ff2a14", "mob_luz")
        return
    for i, (c_on, c_off) in enumerate((("#ff2a14", "#4a1410"), ("#ffb200", "#4c3608"), ("#17e28a", "#0c3325"))):
        zz = z + 0.3 - i * 0.3
        m.caja((0.27, 0, zz), (0.19, 0.3, 0.292), col, "mob_metal", bisel=b)
        on = (i == 2 and verde) or (i == 0 and not verde)
        n = seg(L, 14, 8, 4)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        anillo = [(0.372, 0.1 * math.cos(t), zz + 0.1 * math.sin(t)) for t in a]
        m.cara(anillo, c_on if on else c_off, "mob_luz" if on else "mob_vidrio")
        # visera: media caña abierta por abajo
        vis = np.linspace(-0.35, math.pi + 0.35, seg(L, 10, 6, 4))
        for t0, t1 in zip(vis[:-1], vis[1:]):
            p = lambda t, x, r: (x, r * math.cos(t), zz + r * math.sin(t))
            la = lambda t: 0.16 * (0.45 + 0.55 * max(0, math.sin(t)))
            q = [p(t0, 0.365, 0.118), p(t1, 0.365, 0.118), p(t1, 0.365 + la(t1), 0.122), p(t0, 0.365 + la(t0), 0.122)]
            m.cara(q, col, "mob_metal")
            m.cara(q[::-1], "#0d0e0c", "mob_metal")
    if L == 0:
        for zz in (z + 0.47, z - 0.47):
            m.caja((0.22, 0, zz), (0.07, 0.09, 0.06), col, "mob_metal")
            m.tubo([(0.0, 0, zz), (0.2, 0, zz)], 0.024, 8, col, "mob_metal")
        m.torno([(0.035, 0), (0.02, 0.04), (0, 0.05)], 8, col, "mob_metal", c=(0.27, 0, z + 0.5))
    else:
        m.tubo([(0.0, 0, z + 0.45), (0.2, 0, z + 0.45)], 0.025, 4, col, "mob_metal")


def peatonal(m, L, z, anda, col="#181a15"):
    m.caja((0.22, 0, z), (0.16, 0.34, 0.36), col, "mob_metal", bisel=0.03 if L == 0 else 0)
    uv = A["walk" if anda else "dont_walk"]
    m.cara([(0.302, -0.15, z - 0.155), (0.302, 0.15, z - 0.155), (0.302, 0.15, z + 0.155), (0.302, -0.15, z + 0.155)], "#ffffff", "mob_rotulo_luz", uv)
    if L == 0:
        for d, w in ((-0.172, 0.012), (0.172, 0.012)):
            m.caja((0.33, d, z), (0.07, w, 0.36), col, "mob_metal")
        m.caja((0.33, 0, z + 0.185), (0.08, 0.36, 0.014), col, "mob_metal")
        m.tubo([(0.0, 0, z), (0.16, 0, z)], 0.024, 8, col, "mob_metal")


def poste_sem(m, L, alto):
    n = seg(L, 12, 7, 4)
    perf = [(0.15, -0.12), (0.15, 0.1), (0.11, 0.16), (0.095, 0.5), (0.075, 0.56), (0.064, alto)]
    if L == 2:
        perf = [(0.1, -0.05), (0.064, alto)]
    m.torno(perf, n, SEM, "mob_metal")
    if L == 0:
        m.torno([(0.072, alto), (0.05, alto + 0.06), (0, alto + 0.08)], n, SEM, "mob_metal")
        m.caja((0.0, 0.082, 1.15), (0.09, 0.05, 0.14), "#8b8d85", "mob_metal", bisel=0.008)
        m.pegatina((-0.072, 0, 1.6), 180, 0.085, 0.11, A["pegatina2"])


def semaforo(m, L, alto=4.2, verde_a=True):
    poste_sem(m, L, alto)
    z = alto - 0.55
    cabeza(m, L, z, verde_a)
    with m.en(giro=90):
        cabeza(m, L, z, not verde_a)
    if L < 2:
        zp = 2.35
        peatonal(m, L, zp, verde_a)
        with m.en(giro=90):
            peatonal(m, L, zp, not verde_a)


for nom, al, va in (("semaforo_a", 4.2, True), ("semaforo_b", 4.2, False), ("semaforo_alto_a", 5.6, True), ("semaforo_alto_b", 5.6, False)):
    modelo(nom)(partial(semaforo, alto=al, verde_a=va))


@modelo("semaforo_garita")
def semaforo_garita(m, L):
    """Dos focos negros sobre soporte, para la cara de la garita (x = 0 es la pared)."""
    m.tubo([(0, 0, 2.72), (0.12, 0, 2.72)], 0.025, seg(L, 8, 5, 3), NEGRO, "mob_metal")
    for dz, col in ((0.14, "#ff2a14"), (-0.14, "#3a2a06")):
        n = seg(L, 12, 8, 4)
        m.caja((0.19, 0, 2.72 + dz), (0.15, 0.24, 0.25), NEGRO, "mob_metal", bisel=0.03 if L == 0 else 0)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        m.cara([(0.268, 0.075 * math.cos(t), 2.72 + dz + 0.075 * math.sin(t)) for t in a], col, "mob_luz" if dz > 0 else "mob_vidrio")
        if L < 2:
            for t0, t1 in zip(a[:n // 2 + 1], a[1:n // 2 + 2]):
                p = lambda t, x: (x, 0.092 * math.cos(t), 2.72 + dz + 0.092 * math.sin(t))
                q = [p(t0, 0.26), p(t1, 0.26), p(t1, 0.37), p(t0, 0.37)]
                m.cara(q, NEGRO, "mob_metal")
                m.cara(q[::-1], NEGRO, "mob_metal")


# ---------------------------------------------------------------- placas de calle
def lamas_placa(m, L, z, giro, calle, num):
    """Chapa de 60 x 15 cm paralela a la calle que nombra, legible por las dos caras."""
    with m.en(giro=giro):
        m.placa((0, 0, z), 0, 0.62, 0.155, A["placa_" + calle], uv_tras=A["placa_" + calle])
        if L < 2:
            m.placa((0, 0, z + 0.125), 0, 0.2, 0.09, A[f"num_{num}d"], uv_tras=A[f"num_{num}i"])
        if calle == "GRANT":
            m.placa((0, 0, z - 0.14), 0, 0.42, 0.122, A["placa_chino"], uv_tras=A["placa_chino"])


def placas(m, L, calles, poste=False, alto=3.3):
    """calles = [(nombre, número)]; la primera va paralela al eje x local (cara hacia +y)."""
    if poste:
        m.torno([(0.045, -0.05), (0.04, alto - 0.1)], seg(L, 10, 6, 4), "#8f928d", "mob_metal")
    z = alto - 0.1
    for i, (c, n) in enumerate(calles):
        lamas_placa(m, L, z + i * 0.3, 90 - i * 90, c, n)
    if L == 0:
        m.torno([(0.072, 0), (0.072, 0.05)], 10, "#77796f", "mob_metal", c=(0, 0, z - 0.11))
        m.torno([(0.03, 0), (0.026, 0.06), (0, 0.07)], 8, "#77796f", "mob_metal", c=(0, 0, z + 0.3 * len(calles) - 0.14))


@modelo("adorno_powell", "ninguna")
def adorno_powell(m, L):
    """Lo que cuelga del poste de Powell (HAER 1981): semáforo, caja peatonal y placa POWELL. Sin poste propio; cara a +x."""
    cabeza(m, L, 3.85, False)
    if L < 2:
        peatonal(m, L, 2.45, False)
    m.placa((0.09, 0, 4.75), 0, 0.62, 0.155, A["placa_POWELL"], uv_tras=A["placa_POWELL"])
    if L < 2:
        m.placa((0.09, 0, 4.875), 0, 0.2, 0.09, A["num_800d"], uv_tras=A["num_800i"])


# ---------------------------------------------------------------- señales
def poste_senal(m, L, alto, col="#9ea19b", r=0.033, cuadrado=False):
    if cuadrado:
        m.caja((0, 0, alto / 2 - 0.03), (r * 2, r * 2, alto + 0.06), col, "mob_metal")
    else:
        m.torno([(r * 1.6, -0.05), (r * 1.6, 0.03), (r, 0.06), (r, alto), (0, alto + 0.015)], seg(L, 8, 5, 3), col, "mob_metal")


def senal(m, L, paneles, alto=2.6, poste=True, col="#9ea19b"):
    """paneles = [(clave, ancho, alto, z)]; miran a +x."""
    if poste:
        poste_senal(m, L, alto - 0.05, col)
    for clave, w, h, z in paneles:
        m.placa((0.045, 0, z), 0, w, h, A[clave])
        if L == 0:
            for dz in (h / 2 - 0.035, -h / 2 + 0.035):
                m.torno([(0.009, 0), (0, 0.006)], 6, "#6d6f68", "mob_metal", c=(0.053, 0, z + dz))


def rombo(m, L, alto=2.3):
    poste_senal(m, L, alto - 0.2, "#8d908a")
    h = 0.43
    with m.en((0.045, 0, alto - 0.05)):
        P = [(0.006, 0, -h), (0.006, h, 0), (0.006, 0, h), (0.006, -h, 0)]
        u0, v0, u1, v1 = A["peaton"]
        um, vm = (u0 + u1) / 2, (v0 + v1) / 2
        m.cara(P, "#ffffff", "mob_rotulo", [(um, v1), (u1, vm), (um, v0), (u0, vm)])
        m.cara([(-0.006, y, z) for _, y, z in P][::-1], "#8f9290", "mob_metal")
        for a, b in zip(P, P[1:] + P[:1]):
            m.cara([(-0.006, a[1], a[2]), (-0.006, b[1], b[2]), b, a], "#8a6a14")


modelo("senal_no_izq", "caja")(partial(senal, paneles=[("no_izq", 0.62, 0.62, 2.45)], alto=2.75, poste=False))
modelo("senal_no_izq_poste")(partial(senal, paneles=[("no_izq", 0.62, 0.62, 2.45)], alto=2.75))
modelo("senal_no_izq_texto")(partial(senal, paneles=[("no_izq_texto", 0.6, 0.72, 2.6)], alto=2.96))
modelo("senal_aparcar")(partial(senal, paneles=[("no_aparcar", 0.3, 0.45, 2.2)], alto=2.4))
modelo("senal_dos_horas")(partial(senal, paneles=[("dos_horas", 0.3, 0.45, 2.35)], alto=2.6))
modelo("senal_park_here")(partial(senal, paneles=[("park_here", 0.9, 0.52, 2.7)], alto=3.0))
modelo("senal_parada")(partial(senal, paneles=[("parada", 0.36, 0.24, 2.36)], alto=2.5))
modelo("senal_peaton")(rombo)


@modelo("bolardo")
def bolardo(m, L):
    m.torno([(0.09, -0.05), (0.085, 0.04), (0.062, 0.08), (0.055, 0.95), (0.07, 0.98), (0.07, 1.04), (0.045, 1.09), (0, 1.1)], seg(L, 12, 6, 4), "#262925", "mob_metal")


# ---------------------------------------------------------------- parquímetro mecánico de una cabeza
def parquimetro(m, L, roja=False):
    gris = "#a7a9a6"
    if L == 2:
        m.caja((0, 0, 0.5), (0.05, 0.05, 1.04), "#6f726c", "mob_metal")
        m.caja((0, 0, 1.17), (0.12, 0.18, 0.28), gris, "mob_metal")
        return
    n = seg(L, 10, 6, 4)
    m.torno([(0.048, -0.05), (0.04, 0.03), (0.03, 0.05), (0.03, 0.9), (0.042, 0.93), (0.042, 0.98)], n, "#7d807a", "mob_metal")
    # cuello y horquilla
    m.caja((0, 0, 1.0), (0.085, 0.11, 0.05), gris, "mob_metal", bisel=0.015 if L == 0 else 0)
    # cabeza: caja baja con las cerraduras y cúpula redondeada
    m.caja((0, 0, 1.075), (0.12, 0.165, 0.11), gris, "mob_metal", bisel=0.028 if L == 0 else 0)
    k = seg(L, 10, 4, 3)
    a = np.linspace(0, math.pi, k + 1)
    prof = [(0.0825 * math.cos(t), 1.19 + 0.09 * math.sin(t) ** 0.8) for t in a]
    pol = [(0.0825, 1.13)] + prof + [(-0.0825, 1.13)]
    for x, s in ((0.06, 1), (-0.06, -1)):
        cara = [(x, y, z) for y, z in pol]
        m.cara(cara if s > 0 else cara[::-1], gris, "mob_metal")
    for (y0, z0), (y1, z1) in zip(pol[:-1], pol[1:]):
        m.cara([(0.06, y0, z0), (-0.06, y0, z0), (-0.06, y1, z1), (0.06, y1, z1)], gris, "mob_metal")
    uv = A["esfera_roja" if roja else "esfera"]
    for giro in (0, 180):
        with m.en(giro=giro):
            m.cara([(0.0615, -0.062, 1.135), (0.0615, 0.062, 1.135), (0.0615, 0.062, 1.24), (0.0615, -0.062, 1.24)], "#ffffff", "mob_rotulo", uv)
            if L == 0:
                for y0, y1, z0, z1 in ((-0.07, 0.07, 1.242, 1.252), (-0.07, -0.063, 1.128, 1.245), (0.063, 0.07, 1.128, 1.245), (-0.07, 0.07, 1.125, 1.134)):
                    m.caja((0.064, (y0 + y1) / 2, (z0 + z1) / 2), (0.008, y1 - y0, z1 - z0), "#8a8c87", "mob_metal")
    if L == 0:
        m.caja((0.064, 0.038, 1.075), (0.012, 0.014, 0.04), "#3a3b36", "mob_metal")  # ranura de la moneda
        m.caja((0.064, -0.035, 1.07), (0.01, 0.045, 0.035), "#5b5d56", "mob_metal", bisel=0.004)
        with m.en((0, 0.085, 1.09), 90):  # manivela
            m.torno([(0.022, 0), (0.02, 0.012), (0, 0.014)], 10, "#6b6d66", "mob_metal")
        m.caja((0, 0.095, 1.09), (0.012, 0.012, 0.045), "#4a4c46", "mob_metal")
        m.torno([(0.026, 0), (0.026, 0.02)], 10, "#55574f", "mob_metal", c=(0, 0, 0.55))


modelo("parquimetro", dist=90)(parquimetro)
modelo("parquimetro_rojo", dist=90)(partial(parquimetro, roja=True))


# ---------------------------------------------------------------- bocas de incendio
@modelo("hidrante")
def hidrante(m, L):
    bl, tapa = "#e4e2da", "#d9d7cc"
    n = seg(L, 16, 8, 5)
    if L == 2:
        m.torno([(0.17, -0.05), (0.12, 0.1), (0.12, 0.6), (0, 0.82)], n, bl)
        return
    m.torno([(0.19, -0.06), (0.19, 0.05), (0.15, 0.07), (0.125, 0.11), (0.115, 0.46), (0.13, 0.5), (0.155, 0.52), (0.155, 0.57), (0.13, 0.59)], n, bl)
    m.torno([(0.13, 0.59), (0.122, 0.65), (0.09, 0.71), (0.045, 0.74), (0.035, 0.75)], n, tapa)
    m.torno([(0.035, 0.75), (0.035, 0.8), (0, 0.805)], 5, "#b9b7ac", liso=False)
    for giro, r, largo in ((0, 0.075, 0.17), (90, 0.052, 0.165), (-90, 0.052, 0.165)):
        with m.en((0, 0, 0.37), giro):
            m.tubo([(0.08, 0, 0), (largo, 0, 0)], r, n, bl, tapas=False)
            m.tubo([(largo - 0.012, 0, 0), (largo + 0.028, 0, 0)], r + 0.012, seg(L, 8, 6, 4), tapa)
            m.tubo([(largo + 0.028, 0, 0), (largo + 0.05, 0, 0)], 0.022, 5, "#9b998e")
            if L == 0:
                m.tubo([(largo + 0.01, 0, -r - 0.01), (0.1, 0.06, -0.2), (0.1, 0, -0.1)], 0.005, 4, "#6c5a48", "mob_metal")
    if L == 0:
        for k in range(8):
            bulon(m, 0.168 * math.cos(k * math.pi / 4), 0.168 * math.sin(k * math.pi / 4), 0.05, "#8d7a66")
            bulon(m, 0.142 * math.cos(k * math.pi / 4 + 0.39), 0.142 * math.sin(k * math.pi / 4 + 0.39), 0.57, bl, 0.01)


# ---------------------------------------------------------------- buzón USPS
def arco_xz(m, ancho_x, ancho_y, z0, z1, n, col, mat="mob_pintura"):
    """Cuerpo de tapa en medio cañón: sección en XZ extruida en Y."""
    rx = ancho_x / 2
    pts = [(rx, z0)] + [(rx * math.cos(t), z1 + rx * 0.72 * math.sin(t)) for t in np.linspace(0, math.pi, n)] + [(-rx, z0)]
    y = ancho_y / 2
    m.cara([(x, -y, z) for x, z in pts], col, mat)
    m.cara([(x, y, z) for x, z in pts][::-1], col, mat)
    for (x0, a), (x1, b) in zip(pts, pts[1:] + pts[:1]):
        m.cara([(x0, y, a), (x0, -y, a), (x1, -y, b), (x1, y, b)][::-1], col, mat)


@modelo("buzon")
def buzon(m, L):
    azul = "#1b3668"
    arco_xz(m, 0.56, 0.5, 0.26, 1.02, seg(L, 14, 7, 3), azul)
    for x in (-0.24, 0.24):
        for y in (-0.21, 0.21):
            m.caja((x, y, 0.1), (0.055, 0.055, 0.38), azul)
            if L == 0:
                m.caja((x * 1.02, y, 0.012), (0.11, 0.075, 0.024), "#14284e")
    if L == 2:
        return
    for giro in (90, -90):
        with m.en(giro=giro):
            m.cara([(0.2515, -0.2, 0.62), (0.2515, 0.2, 0.62), (0.2515, 0.2, 0.86), (0.2515, -0.2, 0.86)], "#ffffff", "mob_calca", A["usmail"])
    if L == 0:
        m.caja((0.285, 0, 0.98), (0.012, 0.4, 0.15), azul, bisel=0.004)  # puerta de la boca
        m.caja((0.305, 0, 1.035), (0.035, 0.26, 0.03), "#14284e")
        m.caja((0.284, 0, 0.55), (0.008, 0.4, 0.45), "#213f73")
        m.caja((0.292, 0.14, 0.55), (0.01, 0.03, 0.05), "#8c8e88", "mob_metal")
        m.cara([(0.2885, -0.09, 0.66), (0.2885, 0.09, 0.66), (0.2885, 0.09, 0.76), (0.2885, -0.09, 0.76)], "#d9d7cc")


# ---------------------------------------------------------------- expendedores de periódicos
def expendedor(m, L, cual="chronicle", col="#e2e0d6"):
    b = 0.02 if L == 0 else 0
    if L == 2:
        m.caja((0, 0, 0.72), (0.4, 0.5, 0.76), col, "mob_metal")
        m.caja((0, 0, 0.17), (0.3, 0.36, 0.4), "#55574f", "mob_metal")
        return
    m.caja((0, 0, 0.72), (0.4, 0.5, 0.72), col, "mob_metal", bisel=b)
    m.caja((0, 0, 1.095), (0.44, 0.52, 0.04), col, "mob_metal", bisel=b)
    for x in (-0.15, 0.15):
        for y in (-0.2, 0.2):
            m.caja((x, y, 0.14), (0.04, 0.04, 0.46), "#45483f", "mob_metal")
    m.caja((0, 0, 0.1), (0.34, 0.44, 0.025), "#45483f", "mob_metal")
    cara = lambda y0, y1, z0, z1, clave, x=0.2015: m.cara([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], "#ffffff", "mob_rotulo", A[clave])
    cara(-0.18, 0.18, 0.56, 0.93, cual)
    cara(-0.21, 0.21, 0.945, 1.06, "cab_" + cual)
    if L == 0:
        for y0, y1, z0, z1 in ((-0.215, 0.215, 0.93, 0.945), (-0.215, -0.18, 0.55, 0.93), (0.18, 0.215, 0.55, 0.93), (-0.215, 0.215, 0.525, 0.56)):
            m.caja((0.207, (y0 + y1) / 2, (z0 + z1) / 2), (0.016, y1 - y0, z1 - z0), "#8d908a", "mob_metal")
        m.tubo([(0.22, -0.1, 0.5), (0.25, -0.1, 0.5), (0.25, 0.1, 0.5), (0.22, 0.1, 0.5)], 0.012, 6, "#6d706a", "mob_metal")
        m.caja((0.13, 0.18, 1.14), (0.1, 0.11, 0.07), "#5c5f58", "mob_metal", bisel=0.015)  # caja de monedas
        for giro in (90, -90):
            with m.en(giro=giro):
                m.cara([(0.2515, -0.17, 0.66), (0.2515, 0.17, 0.66), (0.2515, 0.17, 0.75), (0.2515, -0.17, 0.75)], "#ffffff", "mob_rotulo", A["cab_" + cual])
        m.pegatina((-0.2015, 0.1, 0.8), 180, 0.11, 0.14, A["pegatina2"])


modelo("periodico_chronicle", dist=100)(expendedor)
modelo("periodico_examiner", dist=100)(partial(expendedor, cual="examiner", col="#cfd3cf"))


@modelo("periodico_cubierta", "ninguna")
def cubierta(m, L):
    """Tejadillo redondeado sobre el grupo de expendedores de Powell (foto de 1974). Ancho en y."""
    k = seg(L, 10, 5, 3)
    pts = [(0.36 * math.cos(t), 1.62 + 0.17 * math.sin(t)) for t in np.linspace(0, math.pi, k)]
    for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
        q = [(x0, -1.05, z0), (x0, 1.05, z0), (x1, 1.05, z1), (x1, -1.05, z1)]
        m.cara(q, "#d6d5cc")
        m.cara([(x, y, z - 0.02) for x, y, z in q][::-1], "#a8a89e")
    for y in (-1.05, 1.05):
        c = [(x, y, z) for x, z in pts]
        m.cara(c if y < 0 else c[::-1], "#c6c5bc")
        m.cara(c[::-1] if y < 0 else c, "#a8a89e")
        m.tubo([(-0.34, y, -0.1), (-0.34, y, 1.64)], 0.022, seg(L, 8, 5, 3), "#6d706a", "mob_metal")


# ---------------------------------------------------------------- caja de alarma, papelera
@modelo("alarma")
def alarma(m, L):
    rojo = "#b3261e"
    n = seg(L, 10, 6, 4)
    m.torno([(0.13, -0.05), (0.13, 0.08), (0.075, 0.14), (0.055, 0.2), (0.05, 1.08), (0.075, 1.12)], n, rojo)
    m.caja((0, 0, 1.33), (0.22, 0.28, 0.42), rojo, bisel=0.04 if L == 0 else 0)
    if L == 2:
        return
    m.torno([(0.14, 1.54), (0.1, 1.6), (0.05, 1.63), (0.045, 1.68), (0, 1.7)], n, rojo)
    m.cara([(0.112, -0.11, 1.38), (0.112, 0.11, 1.38), (0.112, 0.11, 1.48), (0.112, -0.11, 1.48)], "#ffffff", "mob_rotulo", A["alarma"])
    if L == 0:
        m.caja((0.115, 0, 1.25), (0.012, 0.17, 0.2), "#99211b", bisel=0.004)
        m.tubo([(0.128, -0.04, 1.28), (0.135, 0.04, 1.28)], 0.012, 8, "#d8d2be", "mob_metal")
        for y in (-0.07, 0.07):
            for z in (1.17, 1.33):
                with m.en((0.12, y, z)):
                    m.bola((0, 0, 0), 0.008, "#7a1712", n=6, m=4)


@modelo("papelera", dist=90)
def papelera(m, L):
    n = seg(L, 20, 10, 6)
    col = "#4a5548"
    m.torno([(0.25, -0.08), (0.27, 0.02), (0.25, 0.05), (0.27, 0.3), (0.26, 0.33), (0.275, 0.62), (0.265, 0.65), (0.285, 0.9), (0.31, 0.93), (0.3, 0.96)], n, col, "mob_metal")
    m.torno([(0.3, 0.96), (0.25, 0.95), (0.22, 0.6), (0, 0.58)], n, "#23261f", "mob_metal")


# ---------------------------------------------------------------- la garita de señales de Powell
def oct_(r):
    return [(r * math.cos(math.radians(45 * k + 22.5)), r * math.sin(math.radians(45 * k + 22.5))) for k in range(8)]


@modelo("garita", "compleja", pantallas=(1.0, 0.3, 0.1))
def garita(m, L):
    R = 1.08  # radio en las esquinas
    ap = R * math.cos(math.radians(22.5))
    W = 2 * R * math.sin(math.radians(22.5))  # ancho de cada paño
    negro, crema, rojo = "#171514", CREMA_G, GRANATE
    m.prisma(oct_(R + 0.04), -0.35, 0.17, negro)
    # núcleo interior (se ve detrás de los cristales)
    m.prisma(oct_(R - 0.09), 0.17, 1.55, rojo, tapas=(False, True))
    m.prisma(oct_(R - 0.09), 2.15, 3.3, rojo, tapas=(True, False))
    if L == 0:
        m.caja((0.1, 0, 1.55), (0.45, 0.5, 0.45), "#3a3d35", "mob_metal", bisel=0.03)  # armario de palancas dentro
        for y in (-0.15, 0.0, 0.15):
            m.tubo([(0.25, y, 1.7), (0.42, y, 2.02)], 0.016, 6, "#8a8c84", "mob_metal")
            m.bola((0.43, y, 2.04), 0.032, "#20201e", "mob_vidrio", 8, 5)
    for k in range(8):
        with m.en(giro=45 * k):  # paño k mira a 45k grados
            h = W / 2
            if L < 2:
                # tablas verticales con su junta (paños bajo y alto)
                nt = 6 if L == 0 else 1
                for z0, z1 in ((0.27, 1.44), (2.27, 3.08)):
                    for i in range(nt):
                        yy = -h + 0.07 + (W - 0.14) * (i + 0.5) / nt
                        tono = (1.0, 0.9, 1.08, 0.94, 1.03, 0.88)[(i + k) % 6]
                        from lib import lin
                        m.caja((ap - 0.05, yy, (z0 + z1) / 2), (0.04, (W - 0.14) / nt - (0.007 if L == 0 else 0), z1 - z0), lin(rojo, tono), tapas=(False, False))
                # marcos crema de cada paño
                for z0, z1 in ((0.17, 0.28), (1.43, 1.55), (1.55, 1.6), (2.08, 2.15), (2.15, 2.28), (3.07, 3.2)):
                    m.caja((ap - 0.025, 0, (z0 + z1) / 2), (0.05, W - 0.05, z1 - z0), crema, bisel=0.008 if L == 0 else 0)
                for y in (-h + 0.055, h - 0.055):
                    for z0, z1 in ((0.28, 1.43), (2.28, 3.07), (1.6, 2.08)):
                        m.caja((ap - 0.025, y, (z0 + z1) / 2), (0.05, 0.05, z1 - z0), crema)
                if L == 0:
                    m.caja((ap + 0.01, 0, 1.53), (0.06, W - 0.02, 0.035), crema, bisel=0.008)  # repisa
                    m.caja((ap + 0.006, 0, 2.165), (0.045, W - 0.02, 0.03), crema, bisel=0.008)
                    for y in (-h + 0.095, h - 0.095):
                        m.caja((ap - 0.02, y, 1.84), (0.035, 0.028, 0.48), negro)
                    for z in (1.615, 2.065):
                        m.caja((ap - 0.02, 0, z), (0.035, W - 0.19, 0.028), negro)
            else:
                m.cara([(ap - 0.03, -h, 0.17), (ap - 0.03, h, 0.17), (ap - 0.03, h, 1.55), (ap - 0.03, -h, 1.55)], rojo)
                m.cara([(ap - 0.03, -h, 2.15), (ap - 0.03, h, 2.15), (ap - 0.03, h, 3.2), (ap - 0.03, -h, 3.2)], rojo)
                m.cara([(ap - 0.02, -h, 1.46), (ap - 0.02, h, 1.46), (ap - 0.02, h, 1.6), (ap - 0.02, -h, 1.6)], crema)
                m.cara([(ap - 0.02, -h, 2.08), (ap - 0.02, h, 2.08), (ap - 0.02, h, 2.28), (ap - 0.02, -h, 2.28)], crema)
            # cristal de la banda de ventanas
            xv = ap - 0.045
            if k % 2 == 0 or L:
                m.cara([(xv, -h + 0.07, 1.6), (xv, h - 0.07, 1.6), (xv, h - 0.07, 2.08), (xv, -h + 0.07, 2.08)], "#3d4a4c", "mob_vidrio")
            else:  # paños abiertos: se ve el interior
                m.cara([(xv, -h + 0.07, 1.6), (xv, -0.05, 1.6), (xv, -0.05, 2.08), (xv, -h + 0.07, 2.08)], "#48585a", "mob_vidrio")
    # montantes de esquina
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        if L < 2:
            m.caja(((R - 0.035) * math.cos(a), (R - 0.035) * math.sin(a), 1.685), (0.085, 0.085, 3.03), crema, giro=45 * k + 22.5, bisel=0.015 if L == 0 else 0)
    # cornisa, ménsulas y globos bajo el alero
    m.prisma(oct_(R + 0.03), 3.2, 3.3, COBRE, "mob_metal")
    if L == 0:
        m.prisma(oct_(R + 0.055), 3.155, 3.2, crema)
        for k in range(8):
            with m.en(giro=45 * k + 22.5):
                m.tubo([(R - 0.02, 0, 2.93), (R + 0.04, 0, 3.02), (R + 0.16, 0, 3.12), (R + 0.24, 0, 3.24)], [0.028, 0.025, 0.022, 0.018], 6, crema)
                m.bola((R + 0.17, 0, 3.19), 0.055, "#d9d6c6", "mob_vidrio", 10, 6)
                m.torno([(0.035, 3.23), (0.02, 3.27)], 8, BRONCE, "mob_metal", c=(R + 0.17, 0, 0))
    # tejado piramidal de chapa, con limatesas
    alero, z0, z1 = 1.45, 3.3, 4.55
    m.prisma(oct_(alero), z0 - 0.045, z0 + 0.04, COBRE, "mob_metal")
    m.prisma(oct_(alero - 0.01), z0 + 0.04, z1, COBRE, "mob_metal", escala=0.055, tapas=(False, True))
    if L < 2:
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            m.tubo([((alero - 0.01) * math.cos(a), (alero - 0.01) * math.sin(a), z0 + 0.045), (0.08 * math.cos(a), 0.08 * math.sin(a), z1)], 0.02, seg(L, 6, 4, 3), "#6a564c", "mob_metal")
    # remate de bolas
    cr = "#ddd6bf"
    m.torno([(0.09, z1), (0.1, z1 + 0.05), (0.05, z1 + 0.07)], seg(L, 10, 6, 4), cr)
    if L < 2:
        for k in range(3):
            a = k * 2 * math.pi / 3
            m.bola((0.072 * math.cos(a), 0.072 * math.sin(a), z1 + 0.115), 0.062, cr, "mob_pintura", seg(L, 10, 6, 4), seg(L, 6, 4, 3))
    m.bola((0, 0, z1 + 0.19), 0.075, cr, "mob_pintura", seg(L, 10, 6, 4), seg(L, 6, 4, 3))
    # rótulo (paño oeste = 180 local) y emblema (paño suroeste = 225)
    if L < 2:
        with m.en(giro=180):
            m.placa((ap + 0.012, 0, 1.22), 0, 0.72, 0.5, A["signal_only"], col_canto="#222220", grosor=0.02)
        with m.en(giro=225):
            m.cara([(ap - 0.027, -0.3, 0.86), (ap - 0.027, 0.3, 0.86), (ap - 0.027, 0.3, 1.26), (ap - 0.027, -0.3, 1.26)], "#ffffff", "mob_calca", A["emblema"])
        with m.en(giro=135):
            m.cara([(ap - 0.027, -0.28, 0.9), (ap - 0.027, 0.28, 0.9), (ap - 0.027, 0.28, 1.26), (ap - 0.027, -0.28, 1.26)], "#ffffff", "mob_calca", A["emblema"])
    # baranda negra de tubo cuadrado delante de los paños de la calzada (90 a 225 grados)
    if L < 2:
        rr = R + 0.33
        angs = [67.5 + 45 * i for i in range(5)]
        pts = [(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a))) for a in angs]
        for i, (x, y) in enumerate(pts):
            m.caja((x, y, 0.45), (0.065, 0.065, 1.1), negro, "mob_metal", giro=angs[i], bisel=0.008 if L == 0 else 0)
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            m.tubo([(x0, y0, 0.99), (x1, y1, 0.99)], 0.033, seg(L, 4, 4, 3), negro, "mob_metal", tapas=False)


# ---------------------------------------------------------------- el palo con altavoces
def poste_alarma(m, L, alto, madera="#5a5248"):
    n = seg(L, 14, 8, 5)
    m.torno([(0.205, -0.15), (0.2, 0.4), (0.125, alto)], n, madera)
    m.torno([(0.125, alto), (0.11, alto + 0.04), (0, alto + 0.05)], n, "#6d6a62", "mob_metal")
    if L == 2:
        return
    # caja eléctrica con su puerta, visera y tubo de acometida, cara a la acera (+x)
    m.caja((0.33, 0, 2.55), (0.28, 0.5, 0.72), "#8b8f88", "mob_metal", bisel=0.02 if L == 0 else 0)
    m.caja((0.34, 0, 2.935), (0.34, 0.56, 0.04), "#7c807a", "mob_metal")
    m.tubo([(0.22, 0.1, 2.9), (0.19, 0.08, 3.4), (0.14, 0.06, alto - 0.9)], 0.024, seg(L, 8, 4, 3), "#777a73", "mob_metal", tapas=False)
    m.tubo([(0.3, -0.1, 2.2), (0.24, -0.08, 1.4), (0.22, -0.07, -0.05)], 0.03, seg(L, 8, 4, 3), "#777a73", "mob_metal", tapas=False)
    if L == 0:
        m.caja((0.476, 0, 2.55), (0.012, 0.44, 0.64), "#7f837c", "mob_metal", bisel=0.004)
        m.caja((0.49, 0.16, 2.55), (0.02, 0.03, 0.08), "#3c3e39", "mob_metal")
        m.pegatina((0.4835, -0.04, 2.7), 0, 0.2, 0.09, A["alarma"])
        for z in [v for v in (2.3, 2.8, 3.6, 5.5, 7.5, 9.5, 11.5) if v < alto - 0.4]:
            r = 0.2 - 0.075 * (z - 0.4) / (alto - 0.4)
            m.torno([(r + 0.008, z), (r + 0.008, z + 0.045)], 12, "#6f726b", "mob_metal")
        for i in range(11):  # peldaños de trepa
            z = 3.4 + i * 0.6
            s = 1 if i % 2 else -1
            r = 0.2 - 0.075 * (z - 0.4) / (alto - 0.4)
            m.tubo([(0, s * r * 0.9, z), (0, s * (r + 0.16), z), (0, s * (r + 0.17), z + 0.035)], 0.012, 5, "#55574f", "mob_metal")
    # cable aéreo que baja de la cabeza y se tensa hasta un aislador
    pts = bezier(np.array((0.05, 0.13, alto - 0.9)), np.array((0.1, 0.55, alto - 2.0)), np.array((0.15, 0.5, alto - 3.0)), np.array((0.0, 0.17, alto - 3.6)), seg(L, 14, 6, 3))
    m.tubo(pts, 0.014, seg(L, 6, 4, 3), "#17181a", "mob_metal", tapas=False)


def bocina(m, L, z, giro, col="#9a9c92"):
    """Bocina exponencial de chapa con su motor detrás; apunta a giro."""
    n = seg(L, 16, 8, 5)
    with m.en((0, 0, z), giro):
        xs = [0.2, 0.34, 0.5, 0.66, 0.82, 0.92, 0.96]
        rs = [0.055, 0.07, 0.1, 0.145, 0.215, 0.29, 0.335]
        if L == 2:
            m.tubo([(0.2, 0, 0), (0.96, 0, 0)], [0.07, 0.33], 5, col, "mob_metal", tapas=False)
            m.cara([(0.95, 0.3 * math.cos(t), 0.3 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 5, endpoint=False)], "#2a2b27", "mob_metal")
            return
        m.tubo([(x, 0, 0) for x in xs], rs, n, col, "mob_metal", tapas=False)
        # interior de la campana (normales hacia dentro)
        for i in range(len(xs) - 1, 2, -1):
            a = np.linspace(0, 2 * math.pi, n + 1)
            for t0, t1 in zip(a[:-1], a[1:]):
                p = lambda j, t: (xs[j], (rs[j] - 0.008) * math.cos(t), (rs[j] - 0.008) * math.sin(t))
                m.cara([p(i, t0), p(i, t1), p(i - 1, t1), p(i - 1, t0)][::-1], "#3a3c35", "mob_metal")
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        m.cara([(xs[3], (rs[3] - 0.01) * math.cos(t), (rs[3] - 0.01) * math.sin(t)) for t in a], "#171815", "mob_metal")
        m.tubo([(0.955, 0, 0), (0.975, 0, 0)], 0.345, n, col, "mob_metal", tapas=False)
        m.tubo([(0.04, 0, 0), (0.2, 0, 0)], 0.1, seg(L, 12, 6, 4), "#6f7269", "mob_metal")
        if L == 0:
            for x in (0.07, 0.11, 0.15):
                m.tubo([(x, 0, 0), (x + 0.016, 0, 0)], 0.115, 12, "#62655c", "mob_metal")
            m.tubo([(0.02, 0, -0.16), (0.45, 0, -0.1)], 0.018, 6, "#55574f", "mob_metal")


def bocina_corta(m, L, z, giro):
    """Cono corto de la sirena de 1979: boca de 38 cm, algo caído hacia fuera."""
    n, fuera = seg(L, 20, 10, 6), "#a3a48f"
    baja = lambda x: (x, 0, -(x - 0.2) * 0.2)
    xs, rs = [0.2, 0.36, 0.5, 0.62, 0.70, 0.74], [0.085, 0.092, 0.115, 0.15, 0.178, 0.19]
    with m.en((0, 0, z), giro):
        m.tubo([baja(x) for x in xs], rs, n, fuera, "mob_metal", tapas=False)
        eje = np.array((math.cos(math.atan(0.2)), 0, -math.sin(math.atan(0.2))))
        alza = np.array((-eje[2], 0, eje[0]))
        aro = lambda x, r, t: tuple(np.array(baja(x)) + r * (math.cos(t) * np.array((0, 1.0, 0)) + math.sin(t) * alza))
        a = np.linspace(0, 2 * math.pi, n + 1)
        if L < 2:                                                # el interior, a la vista desde la calle
            for i in range(len(xs) - 1, 1, -1):
                for t0, t1 in zip(a[:-1], a[1:]):
                    m.cara([aro(xs[i], rs[i] - .006, t0), aro(xs[i], rs[i] - .006, t1), aro(xs[i - 1], rs[i - 1] - .006, t1), aro(xs[i - 1], rs[i - 1] - .006, t0)], "#4a4a40", "mob_metal")
            m.tubo([baja(0.732), baja(0.748)], 0.2, n, fuera, "mob_metal", tapas=False)
        k = 2 if L < 2 else 5
        m.cara([aro(xs[k], rs[k] - .006, t) for t in a[:-1]], "#1b1b18", "mob_metal")


@modelo("poste_bocinas", "caja", pantallas=(1.0, 0.3, 0.05))
def poste_bocinas(m, L):
    """El palo con altavoces como en la foto de Jon Porter del 3 de agosto de 1979: madera rojiza oscura, cuatro pletinas y seis bocinas en corona."""
    alto, corona = 11.2, 11.85  # z4-038: en la foto de 1979 salen entre 11,5 y 14 m
    poste_alarma(m, L, alto, "#5b3a2b")
    n = seg(L, 14, 8, 5)
    acero = "#8d9088"
    for k in range(4):
        x, y = 0.135 * math.cos(math.pi / 4 + k * math.pi / 2), 0.135 * math.sin(math.pi / 4 + k * math.pi / 2)
        m.caja((x, y, alto - 0.25), (0.035, 0.035, 1.5), acero, "mob_metal")
    if L < 2:
        for z in (alto - 0.85, alto - 0.15):
            m.torno([(0.15, z), (0.15, z + 0.05)], n, acero, "mob_metal")
    m.caja((0, 0, corona - 0.02), (0.34, 0.34, 0.46), "#8e907e", "mob_metal", bisel=0.015 if L == 0 else 0)
    for k in range(6):
        bocina_corta(m, L, corona, 30 + 60 * k)
    crema = "#cfc79c"
    m.torno([(0.2, corona + 0.21), (0.2, corona + 0.25), (0.14, corona + 0.27), (0.14, corona + 0.52), (0.165, corona + 0.53), (0.165, corona + 0.56), (0.05, corona + 0.61), (0.03, corona + 0.68), (0, corona + 0.69)], n, crema, "mob_metal")
    if L < 2:
        m.tubo(bezier(np.array((0.13, 0, corona + 0.5)), np.array((0.34, 0, corona + 0.52)), np.array((0.36, 0, corona + 0.2)), np.array((0.17, 0, corona - 0.1)), 8), 0.014, 6, acero, "mob_metal", tapas=False)
        m.tubo([(0.17, 0.05, corona - 0.2), (0.2, 0.05, corona - 0.45), (0.15, 0.05, alto - 0.6)], 0.016, 6, acero, "mob_metal", tapas=False)


@modelo("poste_sirena_stl10", "caja")
def poste_sirena(m, L):
    """Alternativa sin colocar: sirena mecánica de eje vertical tipo Federal STL-10."""
    alto = 14.2
    poste_alarma(m, L, alto)
    n = seg(L, 28, 12, 6)
    negro = "#1d1f1c"
    m.torno([(0.24, alto), (0.24, alto + 0.04)], n, negro, "mob_metal")
    for k in range(3):
        with m.en(giro=120 * k):
            m.tubo([(0.14, 0, alto - 0.35), (0.3, 0, alto + 0.05), (0.27, 0, alto + 0.34)], 0.03, seg(L, 8, 5, 3), negro, "mob_metal")
    m.torno([(0.15, alto + 0.24), (0.3, alto + 0.3), (0.31, alto + 0.34)], n, negro, "mob_metal")  # admisión
    m.torno([(0.31, alto + 0.34), (0.31, alto + 0.6)], n, "#2b2d28", "mob_metal", estrias=14 if L == 0 else 0, hondo=0.16)
    m.torno([(0.31, alto + 0.6), (0.3, alto + 0.63), (0.47, alto + 0.67), (0.47, alto + 0.69)], n, "#141512", "mob_metal")  # boca anular
    m.torno([(0.47, alto + 0.69), (0.5, alto + 0.72), (0.5, alto + 0.76), (0.34, alto + 0.83), (0.14, alto + 0.9), (0.1, alto + 1.0), (0, alto + 1.02)], n, negro, "mob_metal")
