"""Piezas añadidas en la vuelta del 24/12: macetones, cabinas, mástiles, señales y enseres de esquina.
Cada función recibe (m, L) con frente = +x y pie en z = 0. Las que llevan «en poste» no tienen pie propio."""
import json
import math
from pathlib import Path

import numpy as np

import objetos as ob
from lib import LADO, lin, unit

LADO["mob_hormigon"] = 0.8
A = json.loads((Path(__file__).parent / "tex" / "atlas2.json").read_text(encoding="utf-8"))
GALV, GALV_O, VERDE_N, DORADO, NEGRO = "#8d9195", "#6f7377", "#23251f", "#b79a52", "#1a1b19"
seg, bulon, bezier = ob.seg, ob.bulon, ob.bezier
RB = 6  # macetón


def chapa(m, c, giro, w, h, clave, grosor=0.012, tras="#8f9290", dos=False, L=0, tornillos=True, canto="#a2a29c"):
    """Chapa rotulada con canto y dos tornillos, mirando hacia `giro`."""
    m.placa(c, giro, w, h, A[clave], uv_tras=A[clave] if dos else None, grosor=grosor, mat="mob_rotulo2", tras=tras, col_canto=canto)
    if L == 0 and tornillos:
        with m.en(c, giro):
            for dz in (h / 2 - 0.028, -h / 2 + 0.028):
                m.torno([(0.008, 0), (0.005, 0.004), (0, 0.005)], 6, "#77786f", "mob_metal", c=(grosor / 2 + 0.002, 0, dz))


def papel(m, c, giro, w, h, n, ladeo=0.0):
    """Cartel pegado y rasgado."""
    with m.en(c, giro):
        ca, sa = math.cos(ladeo), math.sin(ladeo)
        P = [(0, y * ca - z * sa, y * sa + z * ca) for y, z in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        u0, v0, u1, v1 = A[f"papel{n}"]
        m.cara(P, "#ffffff", "mob_calca2", [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])


def abrazadera(m, z, r, L):
    if L == 0:
        m.torno([(r + 0.008, z), (r + 0.008, z + 0.04)], 10, "#55574f", "mob_metal")


# ---------------------------------------------------------------- macetón de hormigón (Grant, 3-08-1979)
R_MAC, H_MAC, Z_TIERRA = 0.475, 0.56, 0.47


def maceton(m, L):
    n = seg(L, 24, 12, 8)
    col = "#bcb9b0"
    if L == 2:
        m.torno([(0.36, -0.03), (R_MAC, 0.14), (R_MAC, H_MAC), (0.4, H_MAC), (0.39, Z_TIERRA), (0, Z_TIERRA + 0.01)], n, col, "mob_hormigon")
        return
    fuera = [(0.33, -0.03), (0.36, 0.035), (0.425, 0.075), (0.462, 0.135), (R_MAC, 0.23), (R_MAC, 0.47), (0.468, 0.525), (0.448, 0.552), (0.42, H_MAC)]
    m.torno(fuera, n, col, "mob_hormigon")
    m.torno([(0.42, H_MAC), (0.398, 0.548), (0.388, 0.52), (0.382, Z_TIERRA - 0.03)], n, "#a6a299", "mob_hormigon")
    m.torno([(0.385, Z_TIERRA - 0.005), (0.25, Z_TIERRA + 0.012), (0.08, Z_TIERRA + 0.025), (0, Z_TIERRA + 0.02)], n, "#372a1f", "mob_hormigon")
    if L == 0:
        r = np.random.default_rng(3)
        for _ in range(14):  # guijarros, colillas y un vaso
            a, d = r.uniform(0, 6.28), r.uniform(0.08, 0.33)
            m.bola((d * math.cos(a), d * math.sin(a), Z_TIERRA + 0.015), (0.022, 0.018, 0.012),
                   ("#8a8276", "#cfc8b4", "#5d5248")[int(r.integers(0, 3))], "mob_hormigon", 6, 3)
        m.tubo([(0.2, 0.12, Z_TIERRA + 0.02), (0.25, 0.14, Z_TIERRA + 0.025)], 0.006, 5, "#d9d2bd")


# ---------------------------------------------------------------- cabeza y caja sueltas
def cabeza_sem(m, L, z, verde):
    ob.cabeza(m, L, z, verde)


def mastil_grant(m, L):
    """Esquina SE de Grant: mástil gris alto con brazo largo y cabeza de cobra, semáforo y caja peatonal,
    placa GRANT con «← 600» y la chapa china (Jon Porter, 3-08-1979). El brazo sale hacia +y."""
    alto = 9.4
    n = seg(L, 14, 8, 5)
    m.torno([(0.18, -0.06), (0.18, 0.06), (0.14, 0.1), (0.125, 0.5), (0.112, 0.56), (0.075, alto)] if L < 2 else [(0.13, -0.05), (0.075, alto)], n, GALV, "mob_metal")
    if L == 0:
        for a in range(4):
            bulon(m, 0.155 * math.cos(a * math.pi / 2 + .78), 0.155 * math.sin(a * math.pi / 2 + .78), 0.07, GALV_O, 0.014)
        m.caja((-0.126, 0, 0.34), (0.014, 0.09, 0.2), GALV_O, "mob_metal", bisel=0.004)
        m.torno([(0.09, alto - .02), (0.05, alto + .06), (0, alto + .08)], n, GALV, "mob_metal")
    pts = bezier(*map(np.array, [(0, 0, alto - 0.5), (0, 0.5, alto + 0.15), (0, 2.2, alto + 0.42), (0, 3.9, alto + 0.34)]), seg(L, 14, 8, 3))
    m.tubo(pts, np.linspace(0.06, 0.042, len(pts)), seg(L, 10, 6, 3), GALV, "mob_metal")
    if L < 2:
        m.tubo([(0, 0.06, alto - 1.3), (0, 1.5, alto + 0.22)], 0.022, seg(L, 6, 4, 3), GALV, "mob_metal")
    with m.en((0, 4.05, alto + 0.34)):
        m.tubo([(0, y, 0) for y in (-0.16, -0.05, 0.14, 0.34, 0.5, 0.58)], [0.055, 0.085, 0.14, 0.165, 0.125, 0.03],
               seg(L, 14, 8, 4), "#b9bcb6", "mob_metal", plano=0.62)
        if L < 2:
            m.bola((0, 0.3, -0.09), (0.115, 0.17, 0.085), "#d7dbcb", "mob_vidrio", seg(L, 12, 8, 4), 4)
    # semáforo mirando al oeste (los que suben hacia el este lo ven de frente al llegar) y otro al norte
    with m.en(giro=180):
        cabeza_sem(m, L, 4.35, True)
        ob.peatonal(m, L, 2.75, True)
    if L < 2:
        with m.en(giro=90):
            cabeza_sem(m, L, 4.35, False)
    # placa GRANT con su número encima y la china debajo, en un brazo corto
    zp = 5.55
    m.tubo([(0, 0, zp), (0, -0.62, zp)], 0.022, seg(L, 8, 5, 3), GALV_O, "mob_metal")
    chapa(m, (0, -0.55, zp + 0.01), 180, 0.86, 0.255, "g_GRANT", dos=True, L=L, tornillos=False)
    if L < 2:
        chapa(m, (0, -0.55, zp + 0.21), 180, 0.31, 0.13, "n600", dos=True, L=L, tornillos=False)
        chapa(m, (0, -0.55, zp - 0.2), 180, 0.58, 0.135, "chino_gr", dos=True, L=L, tornillos=False)
    for z in (1.9, 3.3, 5.5):
        abrazadera(m, z, 0.112 - 0.0042 * z, L)
    if L == 0:
        papel(m, (-0.117, 0, 1.45), 180, 0.13, 0.17, 0, 0.05)
        m.pegatina((0.0, -0.112, 1.72), -90, 0.09, 0.11, ob.A["pegatina0"])


def poste_ne_grant(m, L):
    """Semáforo NE de Grant (3-08-1979): poste verde casi negro, cabeza de tres lentes, CALIFORNIA «← 700» con la china,
    caja DONT WALK y la señal de giro. La placa mira al sur."""
    alto = 4.5
    ob.poste_sem(m, L, alto)
    with m.en(giro=270):
        cabeza_sem(m, L, 4.12, False)
    with m.en(giro=180):
        cabeza_sem(m, L, 4.12, True)
    with m.en((0, -0.14, 0)):
        chapa(m, (0.0, 0, 3.4), 270, 0.92, 0.206, "g_CALIFORNIA", dos=True, L=L, tornillos=False)
        if L < 2:
            chapa(m, (0.0, 0, 3.575), 270, 0.33, 0.138, "n700", dos=True, L=L, tornillos=False)
            chapa(m, (0.0, 0, 3.225), 270, 0.6, 0.14, "chino_cal", dos=True, L=L, tornillos=False)
    with m.en((0, 0, 0)):
        with m.en(giro=270):
            ob.peatonal(m, L, 2.82, False)
    chapa(m, (-0.11, 0, 2.3), 180, 0.55, 0.55, "giro", L=L)
    if L == 0:
        papel(m, (0.0, -0.105, 1.55), 270, 0.12, 0.16, 3, -0.06)


def senal_en_poste(clave, w, h, z, r=0.1, dos=False):
    """Chapa abrazada a un poste ajeno; mira a +x."""
    def f(m, L):
        chapa(m, (r + 0.028, 0, z), 0, w, h, clave, dos=dos, L=L)
        if L < 2:
            for dz in (h * 0.3, -h * 0.3):
                m.torno([(r + 0.006, z + dz - .016), (r + 0.006, z + dz + .016)], seg(L, 10, 6, 4), "#5a5c55", "mob_metal")
                m.caja((r + 0.012, 0, z + dz), (0.022, 0.035, 0.03), "#5a5c55", "mob_metal")
    return f


def rombo_en_poste(m, L):
    """Rombo de peatones de 0,75 m con plaquita y cartel pegado, en la farola (Tim Welsh, 1983)."""
    h = 0.375
    u0, v0, u1, v1 = ob.A["peaton"]
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    with m.en((0.13, 0, 3.2)):
        P = [(0.007, 0, -h), (0.007, h, 0), (0.007, 0, h), (0.007, -h, 0)]
        m.cara(P, "#ffffff", "mob_rotulo", [(um, v1), (u1, vm), (um, v0), (u0, vm)])
        m.cara([(-0.007, y, z) for _, y, z in P][::-1], "#8f9290", "mob_metal")
        for a, b in zip(P, P[1:] + P[:1]):
            m.cara([(-0.007, a[1], a[2]), (-0.007, b[1], b[2]), b, a], "#8a6a14", "mob_metal")
    chapa(m, (0.13, 0, 2.62), 0, 0.45, 0.3, "papel3", L=L)
    if L < 2:
        papel(m, (0.12, 0, 2.0), 0, 0.25, 0.35, 3, 0.03)
        abrazadera(m, 2.9, 0.098, L)


def placa_blanca(m, L):
    """Placa blanca de 40 x 50 cm a 2,8 m en la farola."""
    chapa(m, (0.128, 0, 2.8), 0, 0.4, 0.5, "aparcar_rojo", L=L)


def placa_california_farola(m, L):
    chapa(m, (0.13, 0, 3.0), 0, 0.62, 0.15, "g_CALIFORNIA", L=L)


def placa_kearny(m, L):
    """KEARNY con «500 →» en el poste del semáforo NE (1979)."""
    with m.en((0, -0.14, 0)):
        chapa(m, (0, 0, 3.05), 270, 0.9, 0.24, "g_KEARNY", dos=True, L=L, tornillos=False)
        if L < 2:
            chapa(m, (0, 0, 3.24), 270, 0.33, 0.138, "n500", dos=True, L=L, tornillos=False)


def poste_senal(paneles, alto, col=GALV, base_negra=0.0, r=0.03, ladeo=0.0, extra=None):
    """Poste de señal. paneles = [(clave, w, h, z, desvío_y)], miran a +x."""
    def f(m, L):
        n = seg(L, 9, 6, 3)
        top = (0, math.tan(ladeo) * alto, alto)
        m.tubo([(0, 0, -0.05), top], r, n, col, "mob_metal")
        if base_negra:
            m.tubo([(0, 0, -0.04), (0, math.tan(ladeo) * base_negra, base_negra)], r + 0.003, n, "#17181a", "mob_metal", tapas=False)
        if L < 2:
            m.torno([(r + 0.028, -0.03), (r + 0.018, 0.012), (r, 0.03)], n, "#6d6a62", "mob_hormigon")  # rosco de cemento
        for i, (clave, w, h, z, dy) in enumerate(paneles):
            chapa(m, (r + 0.012 + 0.004 * i, dy + math.tan(ladeo) * z, z), 0, w, h, clave, L=L)
            abrazadera(m, z - h * 0.3, r, L)
        if extra:
            extra(m, L)
    return f


def peg(z, n, r=0.033, ang=180):
    def f(m, L):
        if L == 0:
            with m.en(giro=ang):
                papel(m, (r, 0, z), 0, 0.05, 0.13, n, 0.08)
    return f


# ---------------------------------------------------------------- cabina de teléfono de marco dorado (1979)
def cabina_oro(m, L):
    a, h = 0.45, 2.3
    m.caja((0, 0, 0.035), (0.92, 0.92, 0.09), "#7d7b72", "mob_hormigon", bisel=0.012 if L == 0 else 0)
    if L == 2:
        m.caja((0, 0, 1.2), (0.86, 0.86, 2.2), "#5a5a48", "mob_vidrio")
        m.caja((0, 0, 2.2), (0.9, 0.9, 0.2), "#e6e3d6")
        return
    for x in (-a + 0.03, a - 0.03):
        for y in (-a + 0.03, a - 0.03):
            m.caja((x, y, 1.18), (0.055, 0.055, 2.2), DORADO, "mob_oro", bisel=0.01 if L == 0 else 0)
    for z, g in ((0.11, 0.07), (0.98, 0.04), (2.05, 0.05)):
        for giro in (90, 180, 270):
            with m.en(giro=giro):
                m.caja((a - 0.03, 0, z), (0.04, 0.84, g), DORADO, "mob_oro")
    for giro in (90, 180, 270):  # tres lados de luna
        with m.en(giro=giro):
            x = a - 0.035
            for z0, z1 in ((0.145, 0.96), (1.0, 2.025)):
                q = [(x, -0.39, z0), (x, 0.39, z0), (x, 0.39, z1), (x, -0.39, z1)]
                # luna: solo un marco interior y reflejos, para que se vea el aparato
                for y0, y1 in ((-0.39, -0.34), (0.34, 0.39), (-0.015, 0.015)):
                    m.caja((x, (y0 + y1) / 2, (z0 + z1) / 2), (0.012, y1 - y0, z1 - z0), "#c9b16c", "mob_oro")
                if giro == 180:
                    m.cara(q, "#2b3430", "mob_vidrio")
                    m.cara(q[::-1], "#2b3430", "mob_vidrio")
    # frente: puerta plegada hacia dentro
    for y, gg in ((-0.3, 24), (-0.13, -24)):
        with m.en((a - 0.1, y, 0), gg):
            for dy in (-0.085, 0.085):
                m.caja((0, dy, 1.08), (0.03, 0.022, 1.92), DORADO, "mob_oro")
            for z in (0.14, 1.0, 2.02):
                m.caja((0, 0, z), (0.03, 0.17, 0.03), DORADO, "mob_oro")
    # banda blanca con rótulo por los cuatro lados y tejadillo
    m.caja((0, 0, 2.2), (0.9, 0.9, 0.2), "#e6e3d6", bisel=0.02 if L == 0 else 0)
    for giro in (0, 90, 180, 270):
        with m.en(giro=giro):
            m.cara([(0.452, -0.36, 2.115), (0.452, 0.36, 2.115), (0.452, 0.36, 2.285), (0.452, -0.36, 2.285)], "#ffffff", "mob_rotulo2", A["telefono"])
    m.caja((0, 0, 2.325), (0.96, 0.96, 0.05), DORADO, "mob_oro", bisel=0.015 if L == 0 else 0)
    # aparato y repisa
    m.caja((-0.31, 0.05, 1.42), (0.14, 0.26, 0.48), "#22231f", "mob_metal", bisel=0.02 if L == 0 else 0)
    m.cara([(-0.238, -0.075, 1.19), (-0.238, 0.175, 1.19), (-0.238, 0.175, 1.65), (-0.238, -0.075, 1.65)], "#ffffff", "mob_rotulo2", A["aparato"])
    m.caja((-0.28, 0.05, 1.05), (0.24, 0.4, 0.03), "#8f9288", "mob_metal")
    if L == 0:
        m.tubo([(-0.23, -0.1, 1.5), (-0.2, -0.13, 1.45), (-0.2, -0.13, 1.3), (-0.23, -0.1, 1.26)], 0.022, 7, "#141412", "mob_vidrio")
        m.tubo([(-0.23, -0.1, 1.27), (-0.24, -0.14, 1.0), (-0.26, -0.06, 1.14), (-0.25, -0.02, 1.2)], 0.007, 5, "#2a2b27", "mob_metal")


# ---------------------------------------------------------------- cabina de pagoda (Chinatown)
def tejado(m, L, z, R, h, col, vuelo=0.06):
    """Tejadillo de cuatro aguas con las esquinas levantadas."""
    r = R * 0.42
    esq = [(R, R), (-R, R), (-R, -R), (R, -R)]
    for i in range(4):
        (x0, y0), (x1, y1) = esq[i], esq[(i + 1) % 4]
        med = ((x0 + x1) / 2 * 0.93, (y0 + y1) / 2 * 0.93, z)
        a, b = (x0, y0, z + vuelo), (x1, y1, z + vuelo)
        c, d = (x1 * r / R, y1 * r / R, z + h), (x0 * r / R, y0 * r / R, z + h)
        for cara in ([a, med, d], [med, c, d], [med, b, c]):
            m.cara(cara, col, "mob_metal")
        for cara in ([a, med, (0, 0, z + 0.02)], [med, b, (0, 0, z + 0.02)]):
            m.cara(cara[::-1], "#5a1712")
        if L < 2:
            m.tubo([(x0 * r / R, y0 * r / R, z + h), (x0 * .75, y0 * .75, z + h * .35), (x0 * 1.04, y0 * 1.04, z + vuelo + .02)], [.022, .02, .014], 5, "#b4461f")
            if L == 0:
                for k in range(1, 8):  # canales de teja
                    f = k / 8
                    p0 = np.array(a) * (1 - f) + np.array(b) * f
                    p1 = np.array(d) * (1 - f) + np.array(c) * f
                    p0[2] = z + vuelo * abs(2 * f - 1)
                    m.tubo([tuple(p0 + (0, 0, .008)), tuple(p1 + (0, 0, .008))], 0.016, 5, "#cc5a26", "mob_metal")
    m.prisma([(r, r), (-r, r), (-r, -r), (r, -r)], z + h - 0.01, z + h + 0.035, "#8d2a24")


def cabina_pagoda(m, L):
    rojo, neg = "#8d2a24", "#181512"
    a = 0.43
    m.caja((0, 0, 0.04), (0.92, 0.92, 0.1), "#6f6d66", "mob_hormigon", bisel=0.012 if L == 0 else 0)
    if L < 2:
        for x in (-a + .035, a - .035):
            for y in (-a + .035, a - .035):
                m.caja((x, y, 1.14), (0.07, 0.07, 2.12), rojo, bisel=0.012 if L == 0 else 0)
        for giro in (90, 180, 270):
            with m.en(giro=giro):
                m.caja((a - .04, 0, 0.53), (0.035, 0.73, 0.85), neg)
                m.caja((a - .02, 0, 0.53), (0.012, 0.6, 0.66), rojo, bisel=0.004)
                for z in (0.98, 2.06):
                    m.caja((a - .035, 0, z), (0.05, 0.75, 0.05), "#c29442", "mob_oro")
                for y in (-0.24, -0.08, 0.08, 0.24):
                    m.caja((a - .035, y, 1.52), (0.022, 0.018, 1.05), rojo)
    else:
        m.caja((0, 0, 1.15), (0.82, 0.82, 2.15), rojo)
    m.caja((0, 0, 2.17), (0.88, 0.88, 0.16), rojo, bisel=0.02 if L == 0 else 0)
    for giro in (0, 90, 180, 270):
        with m.en(giro=giro):
            m.cara([(0.442, -0.34, 2.1), (0.442, 0.34, 2.1), (0.442, 0.34, 2.24), (0.442, -0.34, 2.24)], "#ffffff", "mob_rotulo2", A["telefono_rojo"])
    tejado(m, L, 2.26, 0.6, 0.17, "#c2521f")
    m.caja((0, 0, 2.47), (0.42, 0.42, 0.11), neg)
    tejado(m, L, 2.53, 0.38, 0.15, "#c2521f", 0.05)
    m.torno([(0.05, 2.71), (0.028, 2.75), (0.042, 2.79), (0.006, 2.88), (0, 2.88)], seg(L, 8, 6, 4), "#c29442", "mob_oro")
    if L < 2:
        m.caja((-0.3, 0, 1.42), (0.14, 0.26, 0.48), "#22231f", "mob_metal", bisel=0.02 if L == 0 else 0)
        m.cara([(-0.228, -0.125, 1.19), (-0.228, 0.125, 1.19), (-0.228, 0.125, 1.65), (-0.228, -0.125, 1.65)], "#ffffff", "mob_rotulo2", A["aparato"])


# ---------------------------------------------------------------- enseres de acera
def papelera_arido(m, L):
    """Papelera cuadrada de árido con capucha de dos bocas (Grant, junto a la iglesia)."""
    b = 0.025 if L == 0 else 0
    m.caja((0, 0, 0.42), (0.6, 0.6, 0.86), "#8a6f55", "mob_hormigon", bisel=b)
    if L == 2:
        m.caja((0, 0, 0.98), (0.56, 0.56, 0.28), "#7d7460")
        return
    m.caja((0, 0, 0.87), (0.63, 0.63, 0.045), "#5b564a", "mob_metal", bisel=0.01 if L == 0 else 0)
    for x in (-0.25, 0.25):
        for y in (-0.25, 0.25):
            m.caja((x, y, 0.98), (0.05, 0.05, 0.2), "#7d7460", "mob_metal")
    m.caja((0, 0, 0.93), (0.44, 0.44, 0.06), "#15140f")
    m.caja((0, 0, 1.1), (0.6, 0.6, 0.075), "#7d7460", "mob_metal", bisel=0.02 if L == 0 else 0)
    if L == 0:
        papel(m, (0.302, 0.05, 0.55), 0, 0.14, 0.18, 1, 0.04)
        m.caja((0.303, -0.12, 0.34), (0.006, 0.05, 0.035), "#d8d2c0")  # papel arrancado


def expendedor_amarillo(m, L):
    ob.expendedor(m, L, "chronicle", "#c9a21c")
    if L < 2:
        m.cara([(0.2035, -0.17, 0.55), (0.2035, 0.17, 0.55), (0.2035, 0.17, 1.0), (0.2035, -0.17, 1.0)], "#ffffff", "mob_rotulo2", A["diario_amarillo"])


def expendedor_blanco_patas(m, L):
    """Caja blanca de periódico sobre patas finas (junto al semáforo NE, 1979)."""
    m.caja((0, 0, 0.93), (0.4, 0.62, 0.44), "#dedcd2", "mob_metal", bisel=0.02 if L == 0 else 0)
    for x in (-0.16, 0.16):
        for y in (-0.26, 0.26):
            m.tubo([(x * 1.25, y * 1.1, -0.01), (x, y, 0.72)], 0.016, seg(L, 6, 4, 3), "#d8d6cc", "mob_metal")
    if L < 2:
        m.cara([(0.202, -0.26, 0.76), (0.202, 0.26, 0.76), (0.202, 0.26, 1.09), (0.202, -0.26, 1.09)], "#ffffff", "mob_rotulo", ob.A["chronicle"])
        m.tubo([(-0.2, -0.28, 0.3), (-0.2, 0.28, 0.3)], 0.012, 5, "#b9b7ac", "mob_metal")


def caballete(m, L):
    """Caballete de anuncios blanco (0,6 x 1,1 m) con carteles por las dos caras."""
    for s in (1, -1):
        with m.en(giro=0 if s > 0 else 180):
            for y in (-0.3, 0.3):
                m.tubo([(0.27, y, -0.005), (0.015, y, 1.1)], 0.016, seg(L, 6, 4, 3), "#dcdad0", "mob_metal")
            x = lambda z: 0.27 - 0.255 * z / 1.1
            q = [(x(0.22) + .012, -0.28, 0.22), (x(0.22) + .012, 0.28, 0.22), (x(1.04) + .012, 0.28, 1.04), (x(1.04) + .012, -0.28, 1.04)]
            u0, v0, u1, v1 = A["caballete"]
            m.cara(q, "#ffffff", "mob_rotulo2", [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
            m.cara([(a - .01, b, c) for a, b, c in q][::-1], "#cfccc0")
            if L == 0:
                m.tubo([(x(0.2), -0.3, 0.2), (x(0.2), 0.3, 0.2)], 0.012, 5, "#dcdad0", "mob_metal")


def expositor_rojo(m, L):
    """Expositor o papelera rojo anaranjado de 0,5 x 1 m (Grant NO, 1979)."""
    rojo = "#b8451f"
    m.caja((0, 0, 0.55), (0.42, 0.5, 0.9), rojo, "mob_metal", bisel=0.03 if L == 0 else 0)
    for x in (-0.17, 0.17):
        for y in (-0.2, 0.2):
            m.caja((x, y, 0.05), (0.035, 0.035, 0.12), "#2a2b27", "mob_metal")
    if L < 2:
        m.caja((0, 0, 1.02), (0.46, 0.54, 0.04), "#8d3316", "mob_metal")
        for z in (0.35, 0.62, 0.9):
            m.caja((0.215, 0, z), (0.014, 0.46, 0.022), "#2a1d17", "mob_metal")
        m.pegatina((0.212, 0.08, 0.75), 0, 0.16, 0.2, ob.A["pegatina1"])


def cono(m, L):
    n = seg(L, 14, 8, 5)
    m.caja((0, 0, 0.018), (0.38, 0.38, 0.05), "#22211e", "mob_pintura", bisel=0.04 if L == 0 else 0)
    m.torno([(0.14, 0.04), (0.105, 0.24), (0.078, 0.38)], n, "#e0601c")
    m.torno([(0.078, 0.38), (0.058, 0.5)], n, "#e8e4d8")
    m.torno([(0.058, 0.5), (0.022, 0.7), (0, 0.7)], n, "#e0601c")


def caja_verde(m, L):
    """Prisma verde muy oscuro de 0,35 x 0,35 x 1,5 m (acera de Mason, 1971)."""
    m.caja((0, 0, 0.73), (0.35, 0.35, 1.54), "#1f2b22", "mob_metal", bisel=0.025 if L == 0 else 0)
    if L == 2:
        return
    m.caja((0, 0, 1.52), (0.39, 0.39, 0.035), "#1a241c", "mob_metal", bisel=0.008)
    m.caja((0.178, 0, 0.9), (0.008, 0.29, 0.9), "#26342a", "mob_metal", bisel=0.003)
    if L == 0:
        for z in (0.55, 1.25):
            m.caja((0.183, -0.13, z), (0.01, 0.018, 0.07), "#6c6a5a", "mob_metal")
        m.caja((0.185, 0.1, 0.95), (0.012, 0.022, 0.05), "#8f8c7a", "mob_metal")
        papel(m, (0.184, -0.02, 1.12), 0, 0.11, 0.14, 1, -0.07)


def armario_bordillo(m, L):
    """Armario o expendedor verde muy oscuro de 0,6 x 0,5 x 1,2 m (bordillo norte hacia s 675, 1979)."""
    m.caja((0, 0, 0.66), (0.5, 0.6, 1.12), "#232f27", "mob_metal", bisel=0.03 if L == 0 else 0)
    m.caja((0, 0, 0.05), (0.42, 0.52, 0.14), "#14170f", "mob_hormigon")
    if L == 2:
        return
    m.caja((0, 0, 1.235), (0.54, 0.64, 0.035), "#1b251e", "mob_metal", bisel=0.01)
    for y in (-0.145, 0.145):
        m.caja((0.253, y, 0.68), (0.008, 0.27, 0.95), "#2a382f", "mob_metal", bisel=0.003)
    if L == 0:
        for y in (-0.025, 0.025):
            m.caja((0.262, y, 0.72), (0.014, 0.012, 0.09), "#85847a", "mob_metal")
        for z in (1.02, 1.07, 1.12):
            m.caja((0.26, 0.14, z), (0.008, 0.18, 0.018), "#0d0f0c")
        papel(m, (0.26, -0.15, 0.85), 0, 0.17, 0.22, 2, 0.05)
        m.pegatina((0.0, 0.305, 0.8), 90, 0.11, 0.14, ob.A["pegatina0"])


def quiosco_bombillas(m, L):
    """Cubierta plana negra con bombillas en el canto, sobre dos pies (Kearny, 1979; uso no identificado)."""
    for y in (-1.05, 1.05):
        m.tubo([(0, y, -0.05), (0, y, 2.3)], 0.045, seg(L, 10, 6, 4), "#17181a", "mob_metal")
        if L < 2:
            m.torno([(0.11, -0.04), (0.09, 0.03), (0.05, 0.06)], 8, "#17181a", "mob_metal", c=(0, y, 0))
    m.caja((0, 0, 2.37), (1.2, 2.5, 0.15), "#141413", "mob_metal", bisel=0.02 if L == 0 else 0)
    if L < 2:
        pts = [(x, y) for x in (-0.6, 0.6) for y in np.linspace(-1.18, 1.18, 14)] + [(x, y) for y in (-1.25, 1.25) for x in np.linspace(-0.48, 0.48, 6)]
        for x, y in pts:
            m.bola((x * 1.015, y * 1.008, 2.34), 0.028 if L == 0 else 0.035, "#f2e3b0", "mob_vidrio", seg(L, 8, 5, 4), seg(L, 5, 3, 3))


def bolardo_blanco(m, L):
    m.torno([(0.085, -0.04), (0.08, 0.05), (0.055, 0.08), (0.05, 0.72), (0.062, 0.74), (0.062, 0.78), (0.035, 0.82), (0, 0.83)],
            seg(L, 12, 7, 4), "#e2dfd3", "mob_metal")


def bolardo_negro_cable(m, L):
    """Poste negro de 0,92 m y 12 cm con un cable inclinado desde la punta (HAER 1981)."""
    m.torno([(0.09, -0.04), (0.06, 0.03), (0.06, 0.9), (0.04, 0.92), (0, 0.925)], seg(L, 12, 7, 4), "#17181a", "mob_metal")
    if L < 2:
        m.tubo([(0, 0, 0.9), (0, 1.3, -0.005)], 0.008, 4, "#2a2b27", "mob_metal")
        m.torno([(0.03, -0.02), (0.012, 0.03), (0, 0.035)], 6, "#3a3b36", "mob_metal", c=(0, 1.3, 0))


def farola_globo(m, L):
    """Poste negro de 3,5 m con globo blanco (acera de Mason ante el Mark Hopkins, 1974)."""
    n = seg(L, 12, 7, 4)
    m.torno([(0.15, -0.05), (0.15, 0.1), (0.09, 0.16), (0.075, 0.5), (0.085, 0.55), (0.05, 0.62), (0.036, 3.1), (0.07, 3.16), (0.05, 3.22), (0.11, 3.26)], n, "#17181a", "mob_metal")
    m.bola((0, 0, 3.47), 0.23, "#eeeadb", "mob_vidrio", seg(L, 16, 10, 6), seg(L, 10, 6, 4))
    if L < 2:
        m.torno([(0.1, 3.68), (0.06, 3.72), (0.02, 3.73), (0.035, 3.77), (0, 3.8)], n, "#17181a", "mob_metal")


def banco_madera(m, L):
    """Banco largo de madera roja parda de 4 m, en lo alto de la escalera de la plaza (1979). Largo en y."""
    mad = "#7a3b28"
    for i, (x, z) in enumerate(((-0.11, 0.45), (0.01, 0.45), (0.13, 0.45))):
        m.caja((x, 0, z), (0.11, 4.0, 0.05), lin(mad, (1.0, 0.86, 1.12)[i]), bisel=0.008 if L == 0 else 0)
    for i, z in enumerate((0.66, 0.79)):
        m.caja((-0.21, 0, z), (0.04, 4.0, 0.11), lin(mad, (0.92, 1.06)[i]), bisel=0.008 if L == 0 else 0)
    for y in (-1.8, -0.6, 0.6, 1.8):
        for x in (-0.19, 0.14):
            m.caja((x, y, 0.2), (0.055, 0.055, 0.46), "#33261f", "mob_metal")
        m.caja((-0.2, y, 0.64), (0.035, 0.05, 0.46), "#33261f", "mob_metal")
        if L == 0:
            m.caja((-0.02, y, 0.405), (0.34, 0.05, 0.04), "#33261f", "mob_metal")


def felpudo(m, L):
    """Felpudo oscuro de 3 x 1 m. Largo en y."""
    m.caja((0, 0, 0.0), (1.0, 3.0, 0.03), "#24201b", "mob_hormigon", bisel=0.012 if L == 0 else 0)
    if L == 0:
        for x in (-0.42, 0.42):
            m.caja((x, 0, 0.018), (0.05, 2.86, 0.006), "#4a3628", "mob_hormigon")
        for y in (-1.41, 1.41):
            m.caja((0, y, 0.018), (0.86, 0.05, 0.006), "#4a3628", "mob_hormigon")


def hierbas(m, L):
    """Mata de hierba seca en la junta, al pie de un poste."""
    r = np.random.default_rng(5)
    for i in range(seg(L, 34, 12, 4)):
        a, d = r.uniform(0, 6.28), r.uniform(0.11, 0.24)
        p = np.array((d * math.cos(a), d * math.sin(a), -0.004))
        punta = p + np.array((r.uniform(-.04, .04), r.uniform(-.04, .04), r.uniform(.04, .12)))
        lat = np.array((-math.sin(a), math.cos(a), 0)) * 0.008
        col = ("#6c7438", "#8a8450", "#56602c", "#9c8f5c")[int(r.integers(0, 4))]
        m.cara([p - lat, p + lat, punta], col)
        m.cara([punta, p + lat, p - lat], col)


def esquina_mason(m, L):
    """California con Mason: poste único oscuro de 9 m, farola de cuello largo, semáforo y caja peatonal (sfm005-00851, 1971).
    El brazo sale hacia +y (la calzada está en -y: se gira al colocarlo)."""
    col = "#2c322c"
    ob.poste_california(m, L, col, 8.6)
    pts = bezier(*map(np.array, [(0, 0, 8.5), (0.0, 0, 9.5), (0.9, 0, 9.75), (2.4, 0, 9.35)]), seg(L, 14, 8, 3))
    m.tubo(pts, np.linspace(0.058, 0.036, len(pts)), seg(L, 10, 6, 3), col, "mob_metal")
    m.tubo([(x, 0, 9.35 - 0.12 * (x - 2.36)) for x in (2.36, 2.46, 2.64, 2.86, 3.02, 3.1)], [0.055, 0.085, 0.14, 0.17, 0.13, 0.03],
           seg(L, 14, 8, 4), "#b9bcb6", "mob_metal", plano=0.62)
    if L < 2:
        m.bola((2.86, 0, 9.19), (0.17, 0.115, 0.085), "#d7dbcb", "mob_vidrio", seg(L, 12, 8, 4), 4)
    for giro, verde in ((270, True), (0, False)):
        with m.en(giro=giro):
            cabeza_sem(m, L, 3.95, verde)
            if L < 2:
                ob.peatonal(m, L, 2.82, verde)


def placas_mason(m, L):
    """Poste fino con dos láminas cruzadas, CALIFORNIA arriba y MASON debajo, y bolita."""
    m.torno([(0.06, -0.05), (0.045, 0.05), (0.038, 3.0)], seg(L, 10, 6, 4), "#2c322c", "mob_metal")
    chapa(m, (0, 0, 3.22), 270, 0.8, 0.18, "g_CALIFORNIA", dos=True, L=L, tornillos=False)
    chapa(m, (0, 0, 3.02), 180, 0.62, 0.18, "g_MASON", dos=True, L=L, tornillos=False)
    m.caja((0, 0, 3.12), (0.07, 0.07, 0.03), "#2c322c", "mob_metal")
    m.bola((0, 0, 3.365), 0.04, "#c9c6b6", "mob_metal", seg(L, 10, 6, 4), seg(L, 6, 4, 3))
    m.tubo([(0, 0, 3.3), (0, 0, 3.35)], 0.014, 6, "#2c322c", "mob_metal")


def farola_alarma_casita(m, L):
    """Poste rojo de alarma de base ancha, anillo claro y casita de tejado a dos aguas (Jon Porter, 3-08-1979)."""
    rojo = "#b3261e"
    n = seg(L, 12, 7, 4)
    m.torno([(0.15, -0.05), (0.15, 0.09), (0.085, 0.16), (0.065, 0.24), (0.052, 1.08)], n, rojo)
    m.torno([(0.058, 1.08), (0.058, 1.2)], n, "#e4e0d2")
    m.torno([(0.075, 1.2), (0.09, 1.26)], n, rojo)
    m.caja((0, 0, 1.47), (0.24, 0.32, 0.43), rojo, bisel=0.02 if L == 0 else 0)
    ax, ay, z0, z1 = 0.165, 0.2, 1.67, 1.87
    for s in (1, -1):  # dos faldones
        q = [(ax, s * ay, z0), (-ax, s * ay, z0), (-ax, 0, z1), (ax, 0, z1)]
        m.cara(q if s > 0 else q[::-1], "#a5211b", "mob_metal")
        m.cara(q[::-1] if s > 0 else q, "#6d1510")
    for x, s in ((0.12, 1), (-0.12, -1)):  # hastiales
        t = [(x, -0.16, z0 + 0.0), (x, 0.16, z0), (x, 0, z1 - 0.02)]
        m.cara(t if s > 0 else t[::-1], rojo)
    if L == 2:
        return
    m.tubo([(-ax, 0, z1), (ax, 0, z1)], 0.016, 6, "#8d1c17", "mob_metal")
    m.cara([(0.122, -0.12, 1.53), (0.122, 0.12, 1.53), (0.122, 0.12, 1.64), (0.122, -0.12, 1.64)], "#ffffff", "mob_rotulo", ob.A["alarma"])
    m.caja((0.125, 0, 1.39), (0.012, 0.19, 0.2), "#99211b", bisel=0.004)
    if L == 0:
        m.tubo([(0.14, -0.045, 1.43), (0.148, 0.045, 1.43)], 0.012, 8, "#d8d2be", "mob_metal")
        for y in (-0.078, 0.078):
            for z in (1.31, 1.47):
                m.bola((0.132, y, z), 0.008, "#7a1712", n=6, m=4)
        for a in range(4):
            bulon(m, 0.125 * math.cos(a * math.pi / 2 + .78), 0.125 * math.sin(a * math.pi / 2 + .78), 0.1, "#8a3a26", 0.012)


def garita_detalles(m, L):
    """Lo que faltaba en el paño oeste de la garita (diapositiva de los años 70 y HAER 1981)."""
    R = 1.08
    ap = R * math.cos(math.radians(22.5))
    with m.en(giro=180):
        x = ap - 0.018
        m.cara([(x, -0.34, 2.36), (x, -0.16, 2.36), (x, -0.16, 2.96), (x, -0.34, 2.96)], "#ffffff", "mob_rotulo2", A["govern"])
    if L == 2:
        return
    with m.en(giro=180):
        # dos focos con visera
        m.caja((ap + 0.07, -0.01, 2.68), (0.16, 0.24, 0.52), "#20211d", "mob_metal", bisel=0.02 if L == 0 else 0)
        for dz, col, mat in ((0.12, "#e8a21c", "mob_luz"), (-0.13, "#16323a", "mob_vidrio")):
            a = np.linspace(0, 2 * math.pi, seg(L, 14, 8, 4), endpoint=False)
            m.cara([(ap + 0.153, -0.01 + 0.075 * math.cos(t), 2.68 + dz + 0.075 * math.sin(t)) for t in a], col, mat)
            for t0, t1 in zip(a[:len(a) // 2], a[1:len(a) // 2 + 1]):
                p = lambda t, xx: (xx, -0.01 + 0.095 * math.cos(t), 2.68 + dz + 0.095 * math.sin(t))
                q = [p(t0, ap + .148), p(t1, ap + .148), p(t1, ap + .25), p(t0, ap + .25)]
                m.cara(q, "#20211d", "mob_metal")
                m.cara(q[::-1], "#14150f", "mob_metal")
        # ojo de buey
        m.tubo([(ap - 0.03, 0.24, 2.75), (ap + 0.04, 0.24, 2.75)], 0.125, seg(L, 16, 8, 4), "#c2ad77", "mob_metal")
        a = np.linspace(0, 2 * math.pi, seg(L, 16, 8, 4), endpoint=False)
        m.cara([(ap + 0.043, 0.24 + 0.09 * math.cos(t), 2.75 + 0.09 * math.sin(t)) for t in a], "#cfd3c2", "mob_vidrio")
        # cartel en la ventana central
        x = ap - 0.038
        m.cara([(x, -0.24, 1.86), (x, 0.14, 1.86), (x, 0.14, 2.03), (x, -0.24, 2.03)], "#ffffff", "mob_rotulo2", A["cartel_garita"])
        if L == 0:
            for y, z in ((0.33, 1.95), (0.33, 1.73)):
                m.bola((ap + 0.012, y, z), 0.022, "#b59a56", "mob_oro", 8, 5)
    with m.en(giro=225):  # número 52 a la derecha del letrero
        x = ap - 0.012
        m.cara([(x, -0.17, 1.27), (x, 0.17, 1.27), (x, 0.17, 1.44), (x, -0.17, 1.44)], "#ffffff", "mob_calca2", A["num52"])


def con_pegatinas(lista):
    """Papeles pegados sobre un poste de farola: [(z, giro, papel, w, h)]."""
    def f(m, L):
            for z, g, n, w, h in lista[: 3 if L == 0 else 1]:
                with m.en(giro=g):
                    papel(m, (0.129 - 0.0064 * z, 0, z), 0, w, h, n, 0.07 * ((n % 3) - 1))
    return f
