"""Relieve modelado donde Unreal pegaba una foto: Soulé College (dos fachadas) y frente de Gallier Hall.

Las medidas salen en píxeles de las mismas fotos (Commons, CC BY 4.0, Ktkvtsh), ya enderezadas; nada de la foto va como textura.
"""
import math

import numpy as np
from kit import Hueco, Marco, triangular

LADRILLO, PIEDRA, MARCO, BASE = "#7e2b25", "#ddd6c4", "#e8e4d8", "#b3ab9c"
MARMOL, SOMBRA_MARMOL, GRANITO = "#d9d7d0", "#c4c1b8", "#a8a8a6"


# ------------------------------------------------------------ piezas sueltas

def placa(m, f, pts, c0, c1, slot, color):
    """Polígono (a, b) de la fachada con grueso, de c0 a c1: frente y cantos."""
    q = np.asarray(pts, float)
    g = sum(q[i, 0] * q[(i + 1) % len(q), 1] - q[(i + 1) % len(q), 0] * q[i, 1] for i in range(len(q)))
    if g < 0:
        q = q[::-1]
    T = np.asarray(triangular(q))
    m.tri(f.p(q[:, 0], q[:, 1], c1)[T], slot, color)
    for i in range(len(q)):
        a, b = q[i], q[(i + 1) % len(q)]
        m.cuad(np.array([f.p(a[0], a[1], c0), f.p(b[0], b[1], c0), f.p(b[0], b[1], c1), f.p(a[0], a[1], c1)]), slot, color)


def disco(m, f, a, b, r, c0, c1, slot, color, n=18):
    placa(m, f, [(a + r * math.cos(t), b + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)], c0, c1, slot, color)


def aro_moldura(m, f, a, b, r, grueso, c, slot, color, desde=0.0, hasta=360.0, n=24):
    t = np.radians(np.linspace(desde, hasta, n + 1))
    P = f.p(a + r * np.cos(t), b + r * np.sin(t), c)
    m.barras(P[:-1], P[1:], grueso, slot, color)


def voluta(m, f, a, b, R, c, sentido):
    """Espiral de la voluta jónica sobre su disco."""
    disco(m, f, a, b, R, c - .12, c, "c_marmol", MARMOL)
    t = np.linspace(0, 4.6 * math.pi, 46)
    r = R * (.95 - .8 * t / t[-1])
    P = f.p(a + sentido * r * np.cos(t + math.pi / 2), b + r * np.sin(t + math.pi / 2), c + .02)
    m.barras(P[:-1], P[1:], R * .14, "c_marmol", SOMBRA_MARMOL)


def palmeta(m, f, a, b, alto, c, slot="c_marmol", color=MARMOL):
    for k in range(-2, 3):
        g = math.radians(k * 24)
        h = alto * (1 - abs(k) * .16)
        P0, P1 = f.p(a, b, c), f.p(a + math.sin(g) * h, b + math.cos(g) * h, c)
        m.barras(P0, P1, alto * .17, slot, color)
    disco(m, f, a, b + alto * .08, alto * .16, c - .05, c + .05, slot, color, 8)


def cartela(m, f, a, b, w, h, c=0.0):
    """Cartela con óculo y hojarasca de piedra."""
    aro_moldura(m, f, a, b, w * .22, w * .07, c + .16, "c_piedra", PIEDRA)
    disco(m, f, a, b, w * .2, c, c + .05, "c_ventana", "#30373c")
    az = np.random.default_rng(int(a * 100) % 9973)
    for k in range(44):
        t = az.uniform(0, 2 * math.pi)
        x, y = a + math.cos(t) * w * az.uniform(.28, .46), b + math.sin(t) * h * az.uniform(.28, .46)
        disco(m, f, x, y, az.uniform(.05, .11), c, c + az.uniform(.06, .2), "c_piedra", PIEDRA, 7)
    m.caja(f, a - w * .56, a + w * .56, b - h * .62, b - h * .48, c, c + .3, "c_piedra", PIEDRA)
    for x in (a - w * .4, a + w * .4):
        m.caja(f, x - .09, x + .09, b - h * .9, b - h * .62, c, c + .18, "c_piedra", PIEDRA)


# ------------------------------------------------------------ Soulé College

class Foto:
    def __init__(self, ancho_px, alto_px, largo, alto):
        self.kx, self.ky, self.H = largo / ancho_px, alto / alto_px, alto_px

    def a(self, x):
        return x * self.kx

    def b(self, y):
        return (self.H - y) * self.ky

    def hueco(self, x0, x1, y0, y1, arco=False, prof=.3):
        w, h = (x1 - x0) * self.kx, (y1 - y0) * self.ky
        return Hueco(self.a((x0 + x1) / 2), self.b(y1), w, h, flecha=w / 2 if arco else 0.0, prof=prof)


def ventana_de_piedra(m, f, F, h, cuerpos=None, ancho=.09):
    m.ventana(f, h, "guillotina" if not h.flecha else "fija", color=MARCO, cuerpos=cuerpos, paneles=(1, 1))
    m.recercado(f, h, ancho, .05, slot="c_piedra", color=PIEDRA, hasta_abajo=False)
    m.caja(f, h.a - h.w / 2 - ancho, h.a + h.w / 2 + ancho, h.b - .12, h.b, 0, .12, "c_piedra", PIEDRA)


def cara_soule(m, f, F, L, H, d):
    altas, bajas, arcos, finas = [], [], [], []
    for x0, x1 in d["arriba"]:
        altas.append(F.hueco(x0, x1, d["y_arriba"][0], d["y_arriba"][1]))
    for x0, x1 in d["abajo"]:
        bajas.append(F.hueco(x0, x1, d["y_abajo"][0], d["y_abajo"][1]))
    for x0, x1, y0 in d["arcos"]:
        arcos.append(F.hueco(x0, x1, y0, d["y_pie_arco"], arco=True, prof=.34))
    for x0, x1 in d["estrechas"]:
        finas.append(F.hueco(x0, x1, d["y_estrecha"][0], d["y_estrecha"][1]))
    x0, x1, y0 = d["puerta"]
    puerta = F.hueco(x0, x1, y0, d["y_puerta"], arco=d["puerta_arco"], prof=.45)
    zocalo = F.b(d["y_zocalo"])
    todos = altas + bajas + arcos + finas + [puerta]
    m.muro(f, 0, L, -1.2, zocalo, [puerta], "c_sillar", BASE, c=.06)
    m.muro(f, 0, L, zocalo, H, todos, "c_ladrillo_rojo", LADRILLO)
    for h in altas + bajas:
        ventana_de_piedra(m, f, F, h, ancho=.07)
    for h in finas:
        ventana_de_piedra(m, f, F, h)
        y = h.b + h.h * .52
        m.caja(f, h.a - h.w / 2, h.a + h.w / 2, y - .18, y + .18, -h.prof, -h.prof + .12, "c_pintura", MARCO)
    for h in arcos:
        m.ventana(f, h, "fija", color=MARCO, cuerpos=(1, 2.4, 1), montante=h.w * .1)
        m.recercado(f, h, .34, .12, slot="c_piedra", color=PIEDRA, hasta_abajo=False)
        m.caja(f, h.a - .14, h.a + .14, h.b + h.h - .05, h.b + h.h + .55, 0, .24, "c_piedra", PIEDRA)         # clave
        y0, y1 = F.b(d["y_panel"][1]), F.b(d["y_panel"][0])                                                  # antepecho blanco entre los dos pisos
        m.caja(f, h.a - h.w / 2, h.a + h.w / 2, y0, y1, -h.prof, -h.prof + .14, "c_pintura", MARCO)
        m.caja(f, h.a - h.w * .3, h.a + h.w * .3, y0 + .22, y1 - .22, -h.prof + .14, -h.prof + .2, "c_pintura", "#d6d1c3")
        s = h.b + h.h - h.flecha                                                                             # impostas
        for lado in (-1, 1):
            x = h.a + lado * (h.w / 2 + .28)
            m.caja(f, x - .3, x + .3, s - .14, s + .06, 0, .18, "c_piedra", PIEDRA)
        m.caja(f, h.a - h.w / 2 - .14, h.a + h.w / 2 + .14, h.b - .16, h.b, 0, .16, "c_piedra", PIEDRA)
    m.puerta(f, puerta, hojas=2, color="#3d3024", paneles=((.08, .4, 0), (.48, .92, 0)), color_marco=PIEDRA, slot_marco="c_piedra")
    m.recercado(f, puerta, .42, .14, slot="c_piedra", color=PIEDRA)
    for y, v, al in d["cordones"]:                                                                          # (fila de la foto, vuelo, alto)
        m.cornisa(f, 0, L, F.b(y), vuelo=v, alto=al, slot="c_piedra", color=PIEDRA)
    m.cornisa(f, 0, L, F.b(d["y_cornisa"]), vuelo=.95, alto=.62, slot="c_piedra", color="#d9d0ba", dentellon=.16, mensula=.62)
    m.cornisa(f, 0, L, F.b(d["y_cornisa"]) - .55, vuelo=.2, alto=.42, slot="c_piedra", color="#b9a982", dentellon=.11)
    for x in d["mensulas"][0]:
        a, b = F.a(x), F.b(d["mensulas"][1])
        m.caja(f, a - .15, a + .15, b - .46, b, 0, .2, "c_piedra", PIEDRA, bisel=.04)
        disco(m, f, a, b - .24, .1, .2, .25, "c_piedra", "#c9c1ae", 8)
    for x, y in d["medallones"]:
        disco(m, f, F.a(x), F.b(y), .34, 0, .07, "c_piedra", PIEDRA)
        aro_moldura(m, f, F.a(x), F.b(y), .34, .09, .09, "c_piedra", PIEDRA)
    for x, y in d["cartelas"]:
        cartela(m, f, F.a(x), F.b(y), 1.9, 1.6)
    # pretil
    m.caja(f, 0, L, H, H + .5, -.3, .04, "c_ladrillo_rojo", LADRILLO, sin="")
    m.caja(f, 0, L, H + .5, H + .66, -.36, .12, "c_piedra", PIEDRA, sin="")


ESTE = dict(
    arriba=[(92, 167), (236, 292), (317, 374), (440, 494), (518, 575), (640, 697), (722, 778), (846, 922)], y_arriba=(193, 343),
    abajo=[(80, 137), (243, 339), (675, 770), (877, 936)], y_abajo=(962, 1130),
    arcos=[(238, 365, 470), (441, 573, 466), (648, 775, 470)], y_pie_arco=880, y_panel=(632, 690),
    estrechas=[(95, 150), (862, 917)], y_estrecha=(552, 848),
    puerta=(451, 563, 985), y_puerta=1196, puerta_arco=False, y_zocalo=1132,
    cordones=[(188, .2, .34), (372, .42, .36), (932, .3, .46), (1134, .12, .12)], y_cornisa=85,
    mensulas=([42, 124, 211, 300, 401, 506, 611, 712, 801, 888, 969], 374),
    medallones=[(401, 433), (611, 433)], cartelas=[(125, 482), (883, 482)])

NORTE = dict(
    arriba=[(62, 122), (190, 235), (258, 303), (380, 443), (520, 565), (585, 632), (708, 775), (1200, 1262), (1328, 1375), (1385, 1432), (1480, 1555),
            (1605, 1655), (1665, 1712), (1762, 1828)], y_arriba=(145, 262),
    abajo=[(80, 130), (222, 323), (400, 500), (580, 678), (782, 825), (1325, 1365), (1455, 1525), (1605, 1670), (1752, 1815), (1915, 1955)], y_abajo=(815, 968),
    arcos=[(200, 297, 382), (370, 467, 382), (542, 639, 382), (710, 805, 382), (945, 1087, 352), (1237, 1334, 382), (1357, 1454, 382),
           (1497, 1594, 382), (1657, 1754, 382)], y_pie_arco=742, y_panel=(524, 575),
    estrechas=[(66, 120), (1835, 1900)], y_estrecha=(450, 708),
    puerta=(1062, 1150, 820), y_puerta=1032, puerta_arco=True, y_zocalo=975,
    cordones=[(128, .2, .3), (282, .42, .34), (776, .3, .46), (977, .12, .12)], y_cornisa=72,
    mensulas=([20, 101, 182, 261, 345, 428, 512, 596, 680, 765, 1270, 1352, 1434, 1516, 1598, 1680, 1762, 1845, 1925], 286),
    medallones=[(340, 344), (510, 344), (677, 344), (1337, 350), (1478, 350), (1620, 350)], cartelas=[(98, 378), (1865, 385)])

SOULE_CARAS = (((-76.4, -13.9), (-72.5, 2.7)), ((-72.5, 2.7), (-111.1, 11.3)))
SOULE_ALTO = 20.2


def soule(m, z):
    for (p0, p1), datos, tam in zip(SOULE_CARAS, (ESTE, NORTE), ((1024, 1216), (2048, 1056))):
        f = Marco.entre(p0, p1, z)
        L = math.dist(p0, p1)
        F = Foto(*tam, L, SOULE_ALTO)
        cara_soule(m, f, F, L, SOULE_ALTO, datos)
        if datos is ESTE:                                                                    # dintel con el rótulo y su frontón curvo sobre la puerta
            a = F.a(507)
            m.caja(f, a - 2.0, a + 2.0, F.b(955), F.b(918), 0, .34, "c_piedra", PIEDRA)
            m.cornisa(f, a - 2.15, a + 2.15, F.b(918), vuelo=.45, alto=.2, slot="c_piedra", color=PIEDRA)
            placa(m, f, [(a - 1.9 + 3.8 * t, F.b(912) + .6 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)], 0, .3, "c_piedra", PIEDRA)
            letrero(m, f, a, F.b(938), "SOULE COLLEGE", .24, .36)
            for x in (a - 1.65, a + 1.65):
                placa(m, f, [(x - .12, F.b(958)), (x - .09, F.b(1018)), (x + .09, F.b(1018)), (x + .12, F.b(958))], 0, .3, "c_piedra", PIEDRA)
        else:                                                                                # frontón del cuerpo central
            a, b0, b1 = F.a(1085), F.b(262), F.b(160)
            x0, x1 = F.a(855), F.a(1312)
            placa(m, f, [(x0 + .5, b0), (x1 - .5, b0), (a, b1 - .35)], 0, .22, "c_ladrillo_rojo", LADRILLO)
            for q in ([(x0, b0), (a, b1), (a, b1 - .35), (x0 + .6, b0)], [(a, b1), (x1, b0), (x1 - .6, b0), (a, b1 - .35)]):
                placa(m, f, q, 0, .8, "c_piedra", PIEDRA)
            m.caja(f, F.a(955), F.a(1108), F.b(308), F.b(282), 0, .3, "c_piedra", PIEDRA)
            letrero(m, f, F.a(1031), F.b(303), "SOULE COLLEGE", .21, .32)
            for x in (900, 1210):
                placa(m, f, [(F.a(x) - .35, F.b(268)), (F.a(x) - .1, F.b(378)), (F.a(x) + .15, F.b(370)), (F.a(x) + .35, F.b(268))], 0, .5, "c_piedra", PIEDRA)
                voluta_piedra(m, f, F.a(x), F.b(285), .34, .56)
            for x, y in ((880, 222), (1078, 135), (1285, 208)):
                palmeta(m, f, F.a(x), F.b(y), .75, .5, "c_piedra", PIEDRA)


def voluta_piedra(m, f, a, b, R, c):
    t = np.linspace(0, 4 * math.pi, 36)
    r = R * (1 - .8 * t / t[-1])
    P = f.p(a + r * np.cos(t), b + r * np.sin(t), c)
    m.barras(P[:-1], P[1:], R * .28, "c_piedra", PIEDRA)


# letras de piedra de trazo recto, en una caja de 1 x 1
TRAZOS = {"S": [(1, 1, 0, 1), (0, 1, 0, .5), (0, .5, 1, .5), (1, .5, 1, 0), (1, 0, 0, 0)], "O": [(0, 0, 1, 0), (1, 0, 1, 1), (1, 1, 0, 1), (0, 1, 0, 0)],
          "U": [(0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 1, 1)], "L": [(0, 1, 0, 0), (0, 0, 1, 0)], "E": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0), (0, .5, .7, .5)],
          "C": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)], "G": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 1, .45), (1, .45, .5, .45)]}


def letrero(m, f, a, b, texto, w, h):
    x = a - len(texto) * w * .72
    for letra in texto:
        for x0, y0, x1, y1 in TRAZOS.get(letra, []):
            with m.en(0):
                m.barras(f.p(x + x0 * w, b + y0 * h, .36), f.p(x + x1 * w, b + y1 * h, .36), .045, "c_hierro", "#4a4438")
        x += w * 1.44


# ------------------------------------------------------------ Gallier Hall: frente

def figura(m, f, a, b, alto, c, sentada=False, brazo=0):
    """Figura de mármol del tímpano: paños, torso, cabeza y brazos."""
    k = alto / 1.9
    q = f.p(a, b, c)
    centro = (float(q[0]), float(q[1]), float(q[2]))
    m.torno(centro, [(.001, 0), (.34 * k, 0), (.26 * k, .5 * k), (.21 * k, 1.0 * k), (.25 * k, 1.35 * k), (.2 * k, 1.5 * k), (.07 * k, 1.58 * k)], "c_marmol", MARMOL, n=12, suave=60)
    m.torno(centro, [(.001, 1.55 * k), (.11 * k, 1.62 * k), (.13 * k, 1.74 * k), (.09 * k, 1.86 * k), (.001, 1.9 * k)], "c_marmol", MARMOL, n=10, suave=60)
    for lado in (-1, 1):
        sube = .35 if lado == brazo else -.42
        m.barras(f.p(a + lado * .2 * k, b + 1.42 * k, c), f.p(a + lado * .52 * k, b + (1.42 + sube) * k, c + .08), .11 * k, "c_marmol", MARMOL)
    if sentada:
        m.barras(f.p(a, b + .5 * k, c), f.p(a + .62 * k * sentada, b + .42 * k, c + .1), .3 * k, "c_marmol", MARMOL)
        m.barras(f.p(a + .62 * k * sentada, b + .42 * k, c + .1), f.p(a + .72 * k * sentada, b, c + .12), .2 * k, "c_marmol", MARMOL)


def gallier_frente(m, z):
    p0, p1 = (-71.8, 15.9), (-67.3, 36.1)
    f = Marco.entre(p0, p1, z)
    L = math.dist(p0, p1)
    S = lambda x: L / 2 + (x - 948) / 55.8
    Z = lambda y: (1345 - y) / 55.8
    a0, a1 = S(394), S(1508)
    zc, ze, za = Z(455), Z(262), Z(92)
    # entablamento: arquitrabe de tres fajas, friso, dentellones y cornisa
    for k, (b0, b1) in enumerate(((zc, zc + .38), (zc + .38, zc + .8), (zc + .8, zc + 1.25))):
        m.caja(f, S(432), S(1470), b0, b1, -.6, .06 + .05 * k, "c_marmol", MARMOL, sin="")
    m.cornisa(f, S(432), S(1470), zc + 1.25, vuelo=.14, alto=.16, slot="c_marmol", color=MARMOL)
    m.caja(f, S(432), S(1470), zc + 1.41, ze - .95, -.6, .08, "c_marmol", MARMOL, sin="")
    m.dentellones(f, S(420), S(1482), ze - .95, .14, .24, .22, .12, "c_marmol", MARMOL) if hasattr(m, "_no") else None
    for i in range(int((S(1482) - S(420)) / .3)):
        x = S(420) + .3 * i
        m.caja(f, x, x + .17, ze - .95, ze - .68, 0, .34, "c_marmol", MARMOL)
    m.cornisa(f, a0, a1, ze - .68, vuelo=.66, alto=.62, slot="c_marmol", color=MARMOL)
    # tímpano rehundido
    am = S(945)
    placa(m, f, [(a0 + .5, ze - .1), (a1 - .5, ze - .1), (am, za - .45)], -.4, -.12, "c_marmol", "#cfccc3")
    for x0, x1 in ((a0, am), (am, a1)):
        b0, b1 = (ze, za) if x0 == a0 else (za, ze)
        placa(m, f, [(x0, b0), (x1, b1), (x1, b1 - .3), (x0, b0 - .3)], -.3, .5, "c_marmol", MARMOL)
        placa(m, f, [(x0, b0 + .16), (x1, b1 + .16), (x1, b1), (x0, b0)], -.3, .68, "c_marmol", MARMOL)
        placa(m, f, [(x0, b0 - .3), (x1, b1 - .3), (x1, b1 - .48), (x0, b0 - .48)], -.3, .24, "c_marmol", SOMBRA_MARMOL)
        largo = math.hypot(x1 - x0, b1 - b0)
        n = int(largo / .62)
        for i in range(1, n):
            t = i / n
            palmeta(m, f, x0 + (x1 - x0) * t, b0 + (b1 - b0) * t + .16, .3, .6)
    for x, y, alto in ((a0 + .1, ze + .1, .9), (am, za + .15, 1.15), (a1 - .1, ze + .1, .9)):        # acróteras
        palmeta(m, f, x, y, alto, .4)
    # las figuras de Launitz: la Justicia en pie, dos sentadas, el águila y los remates tumbados
    base = ze - .05
    figura(m, f, am, base, 2.25, .12, brazo=1)
    figura(m, f, am - 1.75, base, 1.65, .12, sentada=-1, brazo=1)
    figura(m, f, am + 1.75, base, 1.65, .12, sentada=1, brazo=-1)
    figura(m, f, am - 3.1, base, .95, .1, sentada=-1)
    figura(m, f, am + 3.0, base, .85, .1, sentada=1)
    for x, s in ((am - 4.3, -1), (am + 4.2, 1)):
        disco(m, f, x, base + .3, .24, -.1, .2, "c_marmol", MARMOL, 10)
        placa(m, f, [(x, base + .45), (x + s * .9, base + .25), (x + s * .5, base + .1), (x, base + .15)], -.1, .16, "c_marmol", MARMOL)
    # capiteles: volutas grandes
    for x in (453, 650, 845, 1042, 1240, 1443):
        for lado in (-1, 1):
            voluta(m, f, S(x) + lado * .78, zc - .5, .36, -.9 + .86, lado)
        m.caja(f, S(x) - .8, S(x) + .8, zc - .46, zc - .26, -1.6, -.12, "c_marmol", MARMOL, sin="")
    # puerta de cuarterones con su cerco y su cornisa
    g = f.mueve(c=-4.5)
    h = Hueco(S(945), 5.1, 2.4, Z(668) - 5.1, prof=.12)
    m.puerta(g, h, hojas=2, color="#6b665c", paneles=((.05, .3, 0), (.36, .64, 0), (.7, .96, 0)), color_marco=MARMOL, slot_marco="c_marmol")
    m.recercado(g, h, .4, .14, slot="c_marmol", color=MARMOL)
    m.cornisa(g, h.a - 1.9, h.a + 1.9, h.b + h.h + .5, vuelo=.4, alto=.4, slot="c_marmol", color=MARMOL)
    palmeta(m, g, h.a, h.b + h.h + .9, .7, .1)
    # llagas de sillería en los pedestales y en los plintos de la escalinata
    for x in (453, 650, 845, 1042, 1240, 1443):
        m.sillares(f, S(x) - 1.0, S(x) + 1.0, .02, 4.85, .62, 1.05, "c_granito_claro", GRANITO, saliente=.05, junta=.035, c=.06)
    for x in (282, 1595):
        m.sillares(f, S(x) - 1.8, S(x) + 1.8, .02, 3.6, .6, 1.2, "c_granito_claro", GRANITO, saliente=.05, junta=.035, c=3.11)


# costados (foto del NPS de 1973): sótano de granito, pilastras, tres ventanas altas en cada tramo y entablamento corrido
GALLIER_COSTADOS = (((-131.9, 26.0), (-120.9, 23.6)), ((-120.8, 24.4), (-91.5, 17.9)), ((-91.8, 16.7), (-80.3, 14.1)), ((-79.5, 17.6), (-71.8, 15.9)),
                    ((-80.3, 14.1), (-79.5, 17.6)), ((-73.8, 42.2), (-125.7, 53.6)), ((-67.3, 36.1), (-74.8, 37.7)), ((-74.8, 37.7), (-73.8, 42.2)),
                    ((-125.7, 53.6), (-131.9, 26.0)))


def gallier_costados(m, z):
    for p0, p1 in GALLIER_COSTADOS:
        f = Marco.entre(p0, p1, z)
        L = math.dist(p0, p1)
        n = max(1, round(L / 4.3)) if L > 5 else (1 if L > 2.6 else 0)
        paso = L / max(n, 1)
        huecos, bajos = [], []
        for i in range(n):
            a = paso * (i + .5)
            w = min(1.5, paso * .42)
            huecos += [Hueco(a, 6.0, w, 3.9, prof=.3), Hueco(a, 11.3, w, 3.6, prof=.3)]
            bajos.append(Hueco(a, 1.0, w, 2.5, prof=.45))
        m.muro(f, 0, L, -1.2, 5.1, bajos, "c_granito_claro", GRANITO)
        m.sillares(f, 0, L, .02, 4.8, .6, 1.25, "c_granito_claro", GRANITO, saliente=.045, junta=.035, huecos=bajos)
        m.cornisa(f, 0, L, 4.8, vuelo=.24, alto=.34, slot="c_granito_claro", color=GRANITO)
        m.muro(f, 0, L, 5.1, 19.4, huecos, "c_marmol", MARMOL)
        for h in bajos:
            m.ventana(f, h, "guillotina", color="#d8d4c8", paneles=(3, 2))
        for h in huecos:
            m.ventana(f, h, "guillotina", color="#e2ded2", paneles=(3, 2))
            m.recercado(f, h, .2, .08, slot="c_marmol", color=MARMOL, hasta_abajo=False)
            m.caja(f, h.a - h.w / 2 - .28, h.a + h.w / 2 + .28, h.b - .16, h.b, 0, .18, "c_marmol", MARMOL)
            m.caja(f, h.a - h.w / 2 - .34, h.a + h.w / 2 + .34, h.b + h.h + .22, h.b + h.h + .38, 0, .22, "c_marmol", MARMOL)
        for i in range(n + 1):                                                  # pilastras entre tramos
            a = min(max(paso * i, .42), L - .42) if L > 1.6 else L / 2
            if L > 2.6:
                m.caja(f, a - .42, a + .42, 5.1, 15.55, 0, .16, "c_marmol", MARMOL)
                m.caja(f, a - .5, a + .5, 5.1, 5.55, 0, .24, "c_marmol", MARMOL)
                m.caja(f, a - .52, a + .52, 15.55, 15.95, 0, .28, "c_marmol", MARMOL)
        m.caja(f, 0, L, 15.95, 17.2, 0, .14, "c_marmol", MARMOL, sin="")
        m.cornisa(f, 0, L, 17.2, vuelo=.14, alto=.16, slot="c_marmol", color=MARMOL)
        for i in range(int(L / .3)):
            m.caja(f, .3 * i, .3 * i + .17, 18.45, 18.72, 0, .34, "c_marmol", MARMOL)
        m.cornisa(f, 0, L, 18.73, vuelo=.66, alto=.62, slot="c_marmol", color=MARMOL)
        for i in range(1, int(L / .65)):
            palmeta(m, f, i * .65, 19.35, .32, .5)
        m.caja(f, 0, L, 19.35, 20.0, -.5, -.12, "c_marmol", MARMOL, sin="")


def gallier_chimeneas(m, z):
    """Las chimeneas de la foto de 1973, sobre los dos costados largos (sitios aproximados)."""
    for p0, p1 in (GALLIER_COSTADOS[1], GALLIER_COSTADOS[5]):
        f = Marco.entre(p0, p1, z)
        L = math.dist(p0, p1)
        for t in (.3, .65, .92):
            x = L * t
            m.caja(f, x - .55, x + .55, 19.3, 21.0, -1.7, -.8, "c_marmol", MARMOL, sin="")
            m.caja(f, x - .68, x + .68, 21.0, 21.24, -1.82, -.68, "c_marmol", MARMOL, sin="")
