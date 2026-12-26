"""Monumentos, fuentes y esculturas de Hermann Park a finales de 1994. Uso: python gen.py [nombres de mallas]"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "D:/dev/hermann-park-1994/salida/monumentos")
from comun import *  # noqa: E402,F403

pz = Pieza("monumentos")
rng = np.random.default_rng(1925)
pz.material("monumentos_agua", tipo="agua", color=[.03, .06, .06])
AGUA = "monumentos_agua"


def anillo(m, cx, cy, z, perfil, slot, color, n=64, arco=(0, 360)):
    m.torno((cx, cy, z), perfil, slot, color, n=n, arco=arco)


# ================================================================ arco y estatua ecuestre de Sam Houston
SX, SY = 2.2, -2.6
SZ = cota(SX, SY) + .15                                  # suelo del arco, en lo alto del montículo
GRANITO, BRONCE = "#c4c3bd", "#343a35"
ALTO, ANCHO, FONDO = 7.45, 5.6, 2.8
arco = pz.malla("arco_sam_houston")
sur = Marco((SX - ANCHO / 2 + .35, SY - FONDO / 2, SZ), (1, 0))
norte = Marco((SX + ANCHO / 2 - .35, SY + FONDO / 2, SZ), (-1, 0))
W = ANCHO - .7
vano = Hueco(W / 2, 0, 1.96, 4.15, flecha=.98, prof=FONDO / 2)
for f in (sur, norte):
    arco.muro(f, 0, W, 0, 5.45, [vano], "c_granito_claro", GRANITO, orla=.3)
    # arquivolta con celosía tallada y clave con la estrella
    n = 28
    for r0, r1, c in ((.98, 1.06, .09), (1.06, 1.36, .05), (1.36, 1.44, .09)):
        t = np.linspace(0, math.pi, n + 1)
        for t0, t1 in zip(t[:-1], t[1:]):
            q = [(W / 2 + r * math.cos(a), 3.17 + r * math.sin(a)) for r, a in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
            arco.cuad([[f.p(a, b, c) for a, b in q]], "c_granito_claro", GRANITO)
        for lado in (-1, 1):
            arco.caja(f, *sorted((W / 2 + lado * r0, W / 2 + lado * r1)), 0, 3.17, 0, c, "c_granito_claro", GRANITO)
    with arco.en(0):
        for i in range(34):
            for s in (1, -1):
                a0 = math.pi * i / 34
                a1 = a0 + math.pi / 34 * 2 * s
                if 0 <= a1 <= math.pi:
                    arco.barras(f.p(W / 2 + 1.07 * math.cos(a0), 3.17 + 1.07 * math.sin(a0), .06), f.p(W / 2 + 1.35 * math.cos(a1), 3.17 + 1.35 * math.sin(a1), .06), .028, "c_granito_claro", "#b4b3ad")
    for lado in (-1, 1):                                         # ménsulas de arranque
        a = W / 2 + lado * 1.2
        arco.caja(f, a - .24, a + .24, 1.05, 1.62, 0, .2, "c_granito_claro", GRANITO, bisel=.05)
    arco.caja(f, W / 2 - .2, W / 2 + .2, 4.14, 4.72, 0, .2, "c_granito_claro", GRANITO, bisel=.04)
    est_ = [(W / 2 + r * math.sin(i * math.pi / 5), 4.43 + r * math.cos(i * math.pi / 5)) for i, r in zip(range(10), [.19, .075] * 5)]
    for i in range(10):
        arco.tri([[f.p(W / 2, 4.43, .27), f.p(*est_[(i + 1) % 10], .21), f.p(*est_[i], .21)]], "c_granito_claro", "#d4d3cd")
    # zócalos de las pilastras
    for a0, a1 in ((0, W / 2 - .98), (W / 2 + .98, W)):
        arco.caja(f, a0 - .1, a1, 0, 1.15, 0, .22, "c_granito_claro", GRANITO, bisel=.04)
for x, lado in ((SX - ANCHO / 2 + .35, -1), (SX + ANCHO / 2 - .35, 1)):
    f = Marco((x, SY + lado * FONDO / 2, SZ), (0, -lado))
    arco.muro(f, 0, FONDO, 0, 5.45, [], "c_granito_claro", GRANITO)
    # columna adosada en cada costado, redondeada
    c_ = (x, SY, SZ)
    arco.torno(c_, [(1.18, 0), (1.18, 1.15), (.98, 1.2), (.88, 1.5), (.76, 1.6), (.74, 5.45)], "c_granito_claro", GRANITO, n=40)
# friso, cornisa y remate (planta alargada con los extremos redondos)


def planta(crece):
    a = ANCHO / 2 - .35
    r = .78 + crece
    pts = [(SX + a + r * math.cos(t), SY + (FONDO / 2 + crece) / r * r * math.sin(t) * ((FONDO / 2 + crece) / r)) for t in np.linspace(-math.pi / 2, math.pi / 2, 14)]
    pts = [(SX + a + r * math.cos(t), SY + (FONDO / 2 + crece) * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 16)]
    pts += [(SX - a - r * math.cos(t), SY - (FONDO / 2 + crece) * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 16)]
    return pts


for h0, h1, crece, col in ((5.45, 5.55, .1, GRANITO), (5.55, 6.12, .02, "#bfbeb7"), (6.12, 6.3, .12, GRANITO), (6.3, 6.55, .28, GRANITO), (6.55, 6.95, .45, GRANITO),
                           (6.95, 7.05, .25, GRANITO), (7.05, 7.45, -.1, GRANITO)):
    losa(arco, planta(crece), SZ + h0, SZ + h1, "c_granito_claro", col)
    placa(arco, [(x, y, SZ + h0) for x, y in planta(crece)], "c_granito_claro", col, arriba=(0, 0, -1))
# relieve del friso: rosetas y palmetas
with arco.en(0, 1):
    pts = np.array(planta(.03) + planta(.03)[:1])
    largo = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    n = int(largo[-1] / .34)
    for i in range(n):
        s = (i + .5) * largo[-1] / n
        x, y = np.interp(s, largo, pts[:, 0]), np.interp(s, largo, pts[:, 1])
        x2, y2 = np.interp(s + .05, largo, pts[:, 0]), np.interp(s + .05, largo, pts[:, 1])
        d = arr(x2 - x, y2 - y, 0)
        d /= np.linalg.norm(d)
        fuera = arr(d[1], -d[0], 0)
        cen = arr(x, y, SZ + 5.83)
        k_ = arr(0, 0, 1)
        if i % 2 == 0:
            aro = [cen + d * .13 * math.cos(t) + k_ * .2 * math.sin(t) + fuera * .02 for t in np.linspace(0, 2 * math.pi, 13)]
            arco.barras(aro[:-1], aro[1:], .045, "c_granito_claro", GRANITO)
            for t in np.linspace(0, 2 * math.pi, 7)[:-1]:
                arco.barras([cen + fuera * .04], [cen + d * .09 * math.cos(t) + k_ * .13 * math.sin(t) + fuera * .02], .035, "c_granito_claro", GRANITO)
        else:
            for a_ in (-.9, -.45, 0, .45, .9):
                arco.barras([cen - k_ * .2], [cen + d * math.sin(a_) * .16 + k_ * (math.cos(a_) * .36 - .18) + fuera * .02], .03, "c_granito_claro", GRANITO)
# nombre en los costados
for texto, x, lado in (("HOUSTON", SX - ANCHO / 2 + .35, -1), ("SAM", SX + ANCHO / 2 - .35, 1)):
    ran, prop = rotulo(pz, "nombre_" + texto.lower(), [texto], "#3c3b36", 128, negrita=True)
    h = .36
    ang = h * prop / .76
    a0 = (math.pi + .55 if lado < 0 else -.75) - ang / 2
    n = 20
    for i in range(n):
        t0, t1 = a0 + ang * i / n, a0 + ang * (i + 1) / n
        q = [arr(x + .752 * math.cos(t), SY + .752 * math.sin(t), SZ + z) for t, z in ((t0, 4.2), (t1, 4.2), (t1, 4.2 + h), (t0, 4.2 + h))]
        arco.cuad([q], ran, UV=[[i / n, 1], [(i + 1) / n, 1], [(i + 1) / n, 0], [i / n, 0]])
# placas de bronce dentro del paso
for x, lado in ((SX - .975, 1), (SX + .975, -1)):
    arco.caja(Marco((x, SY + lado * .5, SZ), (0, -lado)), 0, 1.0, 1.5, 2.5, 0, .04, "c_bronce", "#4a4132", sin="")
# escalinatas al norte y al sur con sus muretes
for lado in (-1, 1):
    f = Marco((SX - 3.7 * -lado, SY + lado * (FONDO / 2 + .3), SZ), (-lado, 0)) if False else Marco((SX + 3.7 * lado, SY + lado * (FONDO / 2 + .2), SZ), (-lado, 0))
    for i in range(8):
        arco.caja(f, .55, 6.85, -1.6, -i * .16, 0 if i == 0 else .9 + (i - 1) * .36, .9 + i * .36, "c_granito_claro", "#bcbbb5", sin="", bisel=.012)
    for a0, a1 in ((0, .55), (6.85, 7.4)):
        arco.caja(f, a0, a1, -1.6, .55, -.2, .7, "c_granito_claro", GRANITO, sin="", bisel=.04)
        arco.caja(f, a0, a1, -1.6, .1, .7, 2.6, "c_granito_claro", GRANITO, sin="", bisel=.04)
        arco.caja(f, a0 - .05, a1 + .05, .55, .95, -.15, .5, "c_granito_claro", GRANITO, sin="", bisel=.06)
    arco.caja(f, -.01, 7.41, -1.6, -.001, -.25, 0, "c_granito_claro", "#b4b3ad", sin="")

# ------------------------------------------------ jinete: se traza sobre la foto de frente (64 px = 1 m, el caballo mira al este)
jin = pz.malla("estatua_sam_houston")
TOPE = SZ + ALTO + .22
arco.caja(Marco((SX, SY, SZ + ALTO), (1, 0)), -2.7, 2.7, 0, .22, -.95, .95, "c_bronce", "#2c302c", sin="", bisel=.06)


def W_(px, py, d=0.0):
    return arr(SX + (px - 478) / 64, SY + d, TOPE + (610 - py) / 64)


e = Escultura()


def cad(puntos, radios, k=.09):
    """puntos (px, py, d), radios en px."""
    e.cadena([W_(*p) for p in puntos], [r / 64 for r in radios], k)


def eli(p, rx, ry, rd, giro=0.0, k=.14):
    e.elipse(W_(*p), (rx / 64, rd, ry / 64), k, giro)


eli((478, 463, 0), 84, 41, .55, 0, .2)                          # barril
eli((410, 455, 0), 46, 46, .60, 0, .2)                          # grupa
eli((555, 462, 0), 40, 47, .50, -20, .2)                        # pecho
eli((535, 438, 0), 40, 28, .36, -25, .18)                       # cruz
cad([(555, 448, 0), (578, 412, 0), (600, 388, 0), (624, 382, 0)], [40, 31, 24, 19], .14)      # cuello arqueado
cad([(628, 388, 0), (634, 420, 0), (627, 458, 0), (622, 470, 0)], [21, 17, 11, 10], .08)      # cabeza
eli((628, 410, 0), 15, 24, .2, 15, .08)                          # quijada
for d in (-.14, .14):
    cad([(634, 384, d), (646, 362, d * 1.5)], [7, 2], .03)       # orejas
    eli((636, 400, d * 1.25), 6, 5, .05, 0, .03)                 # ojos
    eli((621, 470, d * .5), 6, 7, .05, 0, .02)                   # ollares
for i in range(16):                                              # crin a mechones
    t = i / 15
    px, py = np.interp(t, [0, .35, .7, 1], [532, 566, 603, 635]), np.interp(t, [0, .35, .7, 1], [410, 372, 362, 380])
    cad([(px, py, .05), (px - 6 + 14 * t, py + 20 + 10 * math.sin(i), .2 * (-1) ** i)], [10, 3], .05)
# cola
for d, dx, dy in ((0, 0, 0), (.12, 8, 14), (-.12, -4, 8), (.05, 16, 24)):
    cad([(384, 432, 0), (352, 424, d * .5), (325, 452 + dy * .4, d), (308 + dx * .5, 488 + dy * .6, d), (282 + dx, 520 - dy * .3, d)], [13, 15, 16, 12, 3], .08)
# patas: delantera cercana levantada, delantera lejana apoyada, traseras
for pts, rad in (
        ([(562, 468, -.3), (592, 496, -.33), (628, 514, -.34), (612, 545, -.33), (590, 562, -.33)], [28, 17, 11, 7, 8]),
        ([(545, 472, .28), (553, 522, .3), (557, 555, .3), (572, 588, .3), (582, 602, .3)], [27, 14, 10, 7, 9]),
        ([(408, 462, -.34), (388, 515, -.36), (398, 533, -.36), (436, 562, -.34), (444, 585, -.34)], [34, 16, 11, 7, 8]),
        ([(398, 460, .32), (388, 505, .34), (358, 527, .34), (342, 582, .32), (338, 603, .32)], [34, 17, 12, 7, 9])):
    cad(pts, rad, .07)
    x, y, d = pts[-1]
    x0, y0, _ = pts[-2]
    v_ = arr(x - x0, y - y0)
    v_ /= np.linalg.norm(v_)
    cad([(x - v_[0] * 4, y - v_[1] * 4, d), (x + v_[0] * 9, y + v_[1] * 9, d)], [9, 12], .025)          # casco
    cad([(pts[2][0], pts[2][1], pts[2][2]), (pts[2][0] + 1, pts[2][1] + 1, pts[2][2])], [12, 12], .04)  # corvejón / rodilla
esculpe(jin, e, "c_bronce", BRONCE, (.05, .1, .2))

e = Escultura()
for lado in (-1, 1):
    d = .5 * lado
    cad([(466, 420, .2 * lado), (503, 437, d), (492, 488, d * 1.08), (490, 508, d * 1.1)], [21, 15, 11, 9], .07)     # muslo y bota
    cad([(488, 508, d * 1.1), (512, 514, d * 1.1)], [9, 7], .04)                                                     # pie
    cad([(496, 462, d * 1.06), (492, 488, d * 1.1)], [14, 12], .03)                                                  # caña alta de la bota
cad([(466, 416, 0), (474, 385, 0), (488, 345, 0), (493, 327, 0)], [25, 22, 25, 17], .12)                             # tronco
cad([(492, 322, -.33), (492, 322, .33)], [13, 13], .1)                                                               # hombros
cad([(494, 320, 0), (495, 305, 0)], [9, 8], .05)
eli((497, 294, 0), 11, 14, .165, 0, .05)                                                                             # cabeza
cad([(503, 299, 0), (505, 312, 0)], [8, 5], .04)                                                                     # barba
cad([(508, 291, 0), (511, 295, 0)], [3, 3], .02)                                                                     # nariz
eli((493, 281, 0), 27, 4.5, .40, -4, .03)                                                                            # ala del sombrero
cad([(490, 280, 0), (491, 268, 0)], [14, 11], .03)                                                                   # copa
cad([(495, 325, -.34), (528, 314, -.5), (558, 304, -.56), (574, 301, -.58)], [15, 11, 9, 7], .05)                    # brazo derecho, señalando
eli((579, 301, -.59), 9, 7, .09, 0, .03)
cad([(582, 298, -.59), (592, 303, -.59)], [3.2, 2.6], .01)
cad([(488, 327, .36), (500, 368, .45), (522, 392, .28), (530, 398, .2)], [14, 11, 9, 7], .05)                        # brazo de las riendas
for d, dx in ((-.3, 0), (0, -12), (.3, -4), (-.15, 8), (.16, -9)):                                                    # capa con pliegues
    cad([(487, 318, d * .7), (452 + dx, 338, d), (428 + dx, 370, d * 1.25), (414 + dx, 408, d * 1.45)], [13, 19, 18, 9], .09)
cad([(455, 410, -.42), (430, 414, -.4)], [8, 5], .06)
esculpe(jin, e, "c_bronce", "#3b403a", (.034, .08, .17))
# silla, mandil, cincha, riendas y sable
for lado in (-1, 1):
    pts = [(420, 418), (480, 420), (482, 468), (422, 466)]
    placa(jin, [W_(px, py, .575 * lado) for px, py in pts], "c_bronce", "#46483c", arriba=(0, lado, 0))
    with jin.en(0):
        jin.barras([W_(px, py, .59 * lado) for px, py in pts], [W_(px, py, .59 * lado) for px, py in pts[1:] + pts[:1]], .03, "c_bronce", "#505244")
        jin.barras(W_(530, 397, .2 * lado), W_(618, 452, .17 * lado), .025, "c_bronce", "#20241f")
        jin.barras([W_(626, 395, .2 * lado), W_(626, 440, .17 * lado)], [W_(640, 430, .2 * lado), W_(610, 450, .17 * lado)], .03, "c_bronce", "#20241f")
    jin.barras(W_(505, 425, .57 * lado), W_(505, 500, .3 * lado), .035, "c_bronce", "#262a25")
jin.barras(W_(455, 425, -.62), W_(428, 546, -.66), .06, "c_bronce", "#23261f", lados=6)

# ---------------------------------------------------------------- glorieta: bordillos de la calzada, del césped y del paseo circular
glo = pz.malla("glorieta")
for r, ancho in ((50.0, .3), (41.5, .3)):
    bordillo(glo, circulo(SX, SY, r, 140), ancho, .16, "c_hormigon", "#c0bcb0", cerrado=True)
for a0, a1 in ((-75, 75), (105, 255)):                            # paseo circular interior, cortado por el eje norte-sur
    for r in (18.4, 20.4):
        bordillo(glo, circulo(SX, SY, r, 50, a0, a1), .16, .07, "c_hormigon", "#b4b0a4")
for x in (-5.5, 5.5):
    for y0, y1 in ((10.0, 41.3), (-41.3, -10.0)):
        bordillo(glo, np.column_stack([np.full(24, SX + x), np.linspace(SY + y0, SY + y1, 24)]), .18, .09, "c_hormigon", "#b4b0a4")

# ================================================================ fuente Mecom (1964): el agua la anima el motor
mec = pz.malla("fuente_mecom")
MX, MY = 2.6, 270.3
ang = math.atan2(34.0, 23.6)
ex = arr(math.cos(ang), math.sin(ang))
ey = arr(-ex[1], ex[0])


def capsula(largo, ancho, n=24):
    r = ancho / 2
    a = largo / 2 - r
    pts = [ex * (a + r * math.cos(t)) + ey * r * math.sin(t) for t in np.linspace(-math.pi / 2, math.pi / 2, n)]
    pts += [ex * (-a - r * math.cos(t)) - ey * r * math.sin(t) for t in np.linspace(-math.pi / 2, math.pi / 2, n)]
    return [(MX + p[0], MY + p[1]) for p in pts]


mz = cota(MX, MY)


def muro_curvo(m, pol, z0, z1, grueso, slot, color):
    p = np.asarray(pol, float)
    cen = p.mean(0)
    d = p - cen
    q = cen + d * (1 - grueso / np.linalg.norm(d, axis=1, keepdims=True))
    n = len(p)
    for i in range(n):
        j = (i + 1) % n
        fuera = np.r_[d[i] + d[j], 0]
        placa(m, [(*p[i], z0), (*p[j], z0), (*p[j], z1), (*p[i], z1)], slot, color, arriba=fuera)
        placa(m, [(*q[i], z0), (*q[j], z0), (*q[j], z1), (*q[i], z1)], slot, color, arriba=-fuera)
        placa(m, [(*p[i], z1), (*p[j], z1), (*q[j], z1), (*q[i], z1)], slot, color)


muro_curvo(mec, capsula(57, 25), mz - .1, mz + .75, .7, "c_hormigon", "#d3c6ab")
muro_curvo(mec, capsula(57.5, 25.5), mz + .55, mz + .8, 1.1, "c_hormigon", "#dbcfb6")
muro_curvo(mec, capsula(46, 16), mz, mz + 1.15, .5, "c_hormigon", "#d3c6ab")
for largo, ancho, h in ((56, 24, .55), (45, 15, 1.0)):
    p = capsula(largo, ancho)
    T = kit.triangular(np.asarray(p))
    q = np.column_stack([p, np.full(len(p), mz + h)])[T]
    if (np.cross(q[0, 1] - q[0, 0], q[0, 2] - q[0, 0]))[2] < 0:
        q = q[:, ::-1]
    mec.tri(q, AGUA)
for a, r_, n_ in ((0, 3.4, 24), (20.0, 1.9, 14), (-20.0, 1.9, 14)):          # tres grupos de bocas
    c = arr(MX, MY) + ex * a
    mec.torno((c[0], c[1], mz + .9), [(r_ * .45, 0), (r_ * .5, .5), (.3, .55), (.2, 1.0), (.01, 1.02)], "c_hormigon", "#c8bb9f", n=24)
    for i in range(n_):
        t = 2 * math.pi * i / n_
        o = arr(c[0] + r_ * math.cos(t), c[1] + r_ * math.sin(t), mz + .9)
        mec.barras(o, o + arr(math.cos(t) * .12, math.sin(t) * .12, .4), .11, "c_bronce", "#5a5440", lados=8)
ran, prop = rotulo(pz, "mecom", ["MECOM  FOUNTAIN"], "#3a352c", 96, negrita=True)
# rótulo en el canto del vaso, mirando al sureste
c = arr(MX, MY) - ey * 12.79
f = Marco((c[0] - ex[0] * .28 * prop / 2, c[1] - ex[1] * .28 * prop / 2, mz), (ex[0], ex[1]))
if f.n[0] < f.n[1]:
    f = Marco((c[0] + ex[0] * .28 * prop / 2, c[1] + ex[1] * .28 * prop / 2, mz), (-ex[0], -ex[1]))
cartel(mec, f, 0, .2, .32 * prop, .32, .02, ran)

# ================================================================ columnata Mecom-Rockwell: las 20 columnas del teatro de 1923
col = pz.malla("columnata")
CX, CY = 90.0, 168.0
cz = cota(CX, CY)
CAL = "#cfc5ad"
for r, h in ((10.4, .18), (9.9, .36)):
    anillo(col, CX, CY, cz, [(r, -.1), (r, h), (r - .55, h)], "c_piedra", "#bdb5a2", 80)
anillo(col, CX, CY, cz, [(9.35, .36), (7.6, .36), (7.6, .1)], "c_piedra", "#bdb5a2", 80)
for i in range(20):
    t = 2 * math.pi * (i + .5) / 20
    f = Marco((CX + 8.6 * math.cos(t), CY + 8.6 * math.sin(t), cz + .36), (-math.sin(t), math.cos(t)))
    col.columna(f, 0, 0, 5.3, .36, "dorico", "c_piedra", CAL, estrias=12, basa=False)
for perfil in ([(8.2, 5.66), (8.2, 6.2), (8.12, 6.2), (8.12, 6.32)], [(9.08, 6.32), (9.08, 6.2), (9.0, 6.2), (9.0, 5.66)]):
    anillo(col, CX, CY, cz, perfil[::-1], "c_piedra", CAL, 100)
anillo(col, CX, CY, cz, [(9.0, 5.66), (8.2, 5.66)], "c_piedra", CAL, 100)
anillo(col, CX, CY, cz, [(9.08, 6.32), (9.25, 6.36), (9.25, 6.56), (7.95, 6.56), (7.95, 6.36), (8.12, 6.32)], "c_piedra", CAL, 100)
anillo(col, CX, CY, cz, [(9.0, 6.2), (9.0, 6.32)], "c_piedra", CAL, 100)
anillo(col, CX, CY, cz, [(8.2, 6.32), (8.2, 6.2)], "c_piedra", CAL, 100)
anillo(col, CX, CY, cz, [(5.3, -.1), (5.3, .55), (4.8, .55), (4.8, .2)], "c_piedra", CAL, 64)
anillo(col, CX, CY, cz, [(4.8, .42), (.01, .42)], AGUA, None, 64)
anillo(col, CX, CY, cz, [(.7, 0), (.6, .7), (.25, .8), (.2, 1.1), (.6, 1.2), (.01, 1.3)], "c_piedra", CAL, 24)

# Sin plaza «Cancer, There Is Hope» (1993): en 1983 el triángulo es césped.

# ================================================================ estatua de Dick Dowling (mármol sobre granito, en la entrada de Cambridge)
dow = pz.malla("dick_dowling")
X, Y = 15.2, -1390.3
z = cota(X, Y)
f = Marco((X, Y, z), (-1, 0))                                     # mira al norte, hacia el parque (supuesto)
GR = "#b7a89c"
for w, h0, h1 in ((2.0, 0, .35), (1.6, .35, .7), (1.15, .7, 1.9), (1.3, 1.9, 2.15), (.82, 2.15, 4.9), (1.0, 4.9, 5.15), (.9, 5.15, 5.35), (.62, 5.35, 6.1)):
    dow.caja(f, -w, w, h0, h1, -w, w, "c_granito", GR, sin="", bisel=.04)
ran, prop = rotulo(pz, "dowling", ["DICK DOWLING"], "#3a302a", 96, negrita=True)
cartel(dow, f, -.11 * prop, 1.2, .22 * prop, .22, 1.155, ran)
e = figura(2.4, (X, Y, z + 6.1), giro=180, brazos="sable", capa=False)
base = arr(X, Y, z + 6.1)
esculpe(dow, e, "c_marmol", "#d9d6cf", (.02, .055, .12))
dow.barras(base + arr(.38, .27, 1.32), base + arr(.45, .34, .02), .07, "c_marmol", "#cfccc4", lados=8)      # sable apoyado
dow.barras(base + arr(.26, .26, 1.34), base + arr(.52, .26, 1.34), .05, "c_marmol", "#cfccc4")
for d_ in (-.04, .04):                                                                                       # prismáticos
    dow.barras(base + arr(-.40 + d_, .30, 1.27), base + arr(-.40 + d_, .46, 1.29), .075, "c_marmol", "#cfccc4", lados=8)

# ================================================================ casa de troncos de los pioneros (1936)
cas = pz.malla("casa_pioneros")
X, Y = -272.5, -1048.5
z = cota(X, Y)
f = Marco((X - 4.5, Y - 3.0, z), (1, 0))                          # a: oeste-este, c: hacia el sur
TR = "#6e5138"


def tronco(a, b, color):
    cas.barras(a, b, .30, "c_madera", color, lados=8)


def P_(a, b, c):
    return f.p(a, b, c)


for i in range(11):
    h = .25 + i * .26
    col_ = varia(TR, .14, rng)
    if h > 2.25:
        tronco(P_(-.25, h, 0), P_(9.25, h, 0), col_)
    else:
        for a0, a1 in ((-.25, 1.3), (2.3, 3.9), (5.1, 6.7), (7.7, 9.25)):
            tronco(P_(a0, h, 0), P_(a1, h, 0), col_)
        if h < .95:
            for a0, a1 in ((1.3, 2.3), (6.7, 7.7)):
                tronco(P_(a0, h, 0), P_(a1, h, 0), col_)
    tronco(P_(-.25, h, -5.5), P_(9.25, h, -5.5), varia(TR, .14, rng))
    for a in (0, 9):
        tronco(P_(a, h + .13, .25), P_(a, h + .13, -5.75), varia(TR, .14, rng))
for a0, a1, b0, b1 in ((1.3, 2.3, .95, 2.25), (6.7, 7.7, .95, 2.25), (3.9, 5.1, 0, 2.3)):
    cas.caja(f, a0, a1, b0, b1, -.14, -.08, "c_negro" if b0 else "c_madera_tabla", "#20242a" if b0 else "#4c3624")
    cas.cajas(f, [(a0 - .06, a0, b0, b1, -.1, .18), (a1, a1 + .06, b0, b1, -.1, .18), (a0, a1, b1, b1 + .08, -.1, .18)], "c_madera", "#8a7258")
for a in (0, 9):                                                  # hastiales
    for i in range(8):
        h = 3.1 + i * .22
        w = 2.75 * (1 - (i + .5) / 8.6)
        tronco(P_(a, h, -2.75 - w), P_(a, h, -2.75 + w), varia(TR, .14, rng))
TEJA = "#6a5a48"
for c_alero, s in ((.55, 1), (-6.05, -1)):
    q = [P_(-.6, 2.9, c_alero), P_(9.6, 2.9, c_alero), P_(9.6, 4.95, -2.75), P_(-.6, 4.95, -2.75)]
    placa(cas, q, "c_madera_tabla", TEJA)
    placa(cas, [p - (0, 0, .09) for p in q], "c_madera_tabla", "#4a3c30", arriba=(0, 0, -1))
    for i in range(14):                                           # hiladas de tablilla
        t0, t1 = i / 14, (i + 1) / 14
        with cas.en(0):
            cas.barras(P_(-.6, 2.93 + 2.05 * t0, c_alero + (-2.75 - c_alero) * t0), P_(9.6, 2.93 + 2.05 * t0, c_alero + (-2.75 - c_alero) * t0), .045, "c_madera_tabla", "#584a3a")
q = [P_(-.3, 2.75, 2.5), P_(9.3, 2.75, 2.5), P_(9.3, 2.95, .4), P_(-.3, 2.95, .4)]       # porche
placa(cas, q, "c_madera_tabla", TEJA)
placa(cas, [p - (0, 0, .07) for p in q], "c_madera_tabla", "#4a3c30", arriba=(0, 0, -1))
for a in (0, 3.0, 6.0, 9.0):
    tronco(P_(a, 0, 2.3), P_(a, 2.75, 2.3), TR)
cas.caja(f, -.3, 9.3, -.1, .14, 0, 2.5, "c_madera_tabla", "#6b543c", sin="")
for h0, h1, w, dd in ((0, 3.2, .85, .9), (3.2, 5.7, .5, .6)):     # chimenea de piedra
    cas.caja(f, 9.15, 9.15 + dd, h0, h1, -2.75 - w, -2.75 + w, "c_piedra", "#9a8d7a", sin="", bisel=.05)

# ================================================================ Garden Center: pabellón clásico de una planta y su fuente
gar = pz.malla("garden_center")
x0, x1, y0, y1 = 277.6, 296.6, -.4, 17.8
z = cota(287, 9)
LAD, BL = "#7a5446", "#e8e4d8"          # ladrillo oscuro con pilastras blancas (aérea de Cite, 1983)
# planta en U abierta al este, hacia la fuente
U = [(x0, y0), (x1, y0), (x1, y0 + 5.2), (x0 + 8.5, y0 + 5.2), (x0 + 8.5, y1 - 5.2), (x1, y1 - 5.2), (x1, y1), (x0, y1)]
losa(gar, U, z - .1, z + .45, "c_hormigon", "#bcb6a8")
for g, L in marcos_de(np.array(U), z + .45):
    n = max(1, int(L / 2.6))
    huecos = [Hueco(L * (i + .5) / n, .55, 1.3, 2.5, prof=.14) for i in range(n)]
    gar.muro(g, 0, L, 0, 3.7, huecos, "c_estuco", LAD)
    for h in huecos:
        gar.ventana(g, h, "guillotina", color="#efece2", paneles=(3, 3))
        gar.alfeizar(g, h, "c_piedra", "#cfc8b8")
    gar.caja(g, -.1, L + .1, 3.7, 4.05, -.1, .25, "c_pintura", BL, sin="")
    for a in np.linspace(0, L - .35, n + 1):
        gar.caja(g, a, a + .35, 0, 3.7, -.02, .1, "c_pintura", BL, sin="")
p = np.asarray(U, float)
cen_y = (y0 + y1) / 2
for a0, a1, b0, b1, eje in ((x0 - .4, x0 + 8.9, y0 - .4, y1 + .4, "y"), (x0 + 8.0, x1 + .4, y0 - .4, y0 + 5.6, "x"), (x0 + 8.0, x1 + .4, y1 - 5.6, y1 + .4, "x")):
    h0, h1 = z + 4.45, z + 6.1
    ins = 2.2
    A, B, C, D = arr(a0, b0, h0), arr(a1, b0, h0), arr(a1, b1, h0), arr(a0, b1, h0)
    if eje == "y":
        R0, R1 = arr((a0 + a1) / 2, b0 + ins * 2, h1), arr((a0 + a1) / 2, b1 - ins * 2, h1)
        faldones = ((A, B, R0), (B, C, R1, R0), (C, D, R1), (D, A, R0, R1))
    else:
        R0, R1 = arr(a0 + ins, (b0 + b1) / 2, h1), arr(a1 - ins, (b0 + b1) / 2, h1)
        faldones = ((A, B, R1, R0), (B, C, R1), (C, D, R0, R1), (D, A, R0))
    for q in faldones:
        placa(gar, q, "c_pizarra", "#4a4c4c")
for g, L in marcos_de(np.array([(x0 - .4, y0 - .4), (x1 + .4, y0 - .4), (x1 + .4, y1 + .4), (x0 - .4, y1 + .4)]), z + 4.45):
    pass
for y in np.linspace(y0 + 5.6, y1 - 5.6, 4):                       # pórtico de columnas en el patio
    gar.columna(Marco((x1 - .4, y, z + .45), (0, 1)), 0, 0, 3.55, .24, "toscano", "c_piedra", BL)
gar.caja(Marco((x1 - .4, y0 + 5.2, z + 4.0), (0, 1)), 0, y1 - y0 - 10.4, 0, .45, -.3, .3, "c_pintura", BL, sin="")
placa(gar, [(x0 + 8.5, y0 + 5.2, z + 4.45), (x1, y0 + 5.2, z + 4.45), (x1, y1 - 5.2, z + 4.45), (x0 + 8.5, y1 - 5.2, z + 4.45)], "c_cubierta", "#55585a")
fz = cota(316.3, 3.1)
# centro del paseo anular: arriate redondo con bordillo (la aérea de 1983 no enseña vaso de agua)
anillo(gar, 316.3, 3.1, fz, [(3.1, -.1), (3.1, .32), (2.8, .32), (2.8, .1)], "c_piedra", "#d0c9b8", 40)
anillo(gar, 316.3, 3.1, fz, [(2.8, .18), (.01, .3)], "c_piedra", "#3f4a2a", 40)

# ================================================================ Garden Center (1941): edificio junto a la herradura
# Huella de las ortofotos de 1983 y 1995; fachada de cuatro pilastras y cubiertas a cuatro aguas de la foto de Hester (Cite, 1983).
gce = pz.malla("garden_center_edificio")
GC = arr(400.9, -36.7)
GU = arr(.788, -.616)                                             # eje largo, hacia el este-sureste
GV = arr(.616, .788)                                              # hacia la fachada de las pilastras (nornordeste)
gz = cota(*GC)


def gp(u, v, h=0.0):
    q = GC + GU * u + GV * v
    return arr(q[0], q[1], gz + h)


def cuatro_aguas(m, u0, u1, v0, v1, h0, h1, vuelo=.55, color="#5b5f60"):
    u0, u1, v0, v1 = u0 - vuelo, u1 + vuelo, v0 - vuelo, v1 + vuelo
    A, B, C, D = gp(u0, v0, h0), gp(u1, v0, h0), gp(u1, v1, h0), gp(u0, v1, h0)
    ins = min(u1 - u0, v1 - v0) / 2
    if u1 - u0 >= v1 - v0:
        R0, R1 = gp(u0 + ins, (v0 + v1) / 2, h1), gp(u1 - ins, (v0 + v1) / 2, h1)
        faldones = ((A, B, R1, R0), (B, C, R1), (C, D, R0, R1), (D, A, R0))
    else:
        R0, R1 = gp((u0 + u1) / 2, v0 + ins, h1), gp((u0 + u1) / 2, v1 - ins, h1)
        faldones = ((A, B, R0), (B, C, R1, R0), (C, D, R1), (D, A, R0, R1))
    for q in faldones:
        placa(m, q, "c_pizarra", color)
    placa(m, [A, B, C, D], "c_pintura", "#d9d6cc", arriba=(0, 0, -1))


def cuerpo_gc(u0, u1, v0, v1, alto, paso=3.2, sin_frente=False):
    pol = np.array([gp(u, v)[:2] for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
    if geo.area(pol) < 0:
        pol = pol[::-1]
    for g, L in marcos_de(pol, gz):
        frente = float(g.n[:2] @ GV) > .9
        n = 0 if (frente and sin_frente) else int(L // paso)
        huecos = [Hueco(L * (i + .5) / n, .9, 1.15, 2.2, prof=.14) for i in range(n)]
        gce.muro(g, 0, L, -.25, alto, huecos, "c_estuco", "#e6e2d6")
        for h in huecos:
            gce.ventana(g, h, "guillotina", color="#efece2", paneles=(3, 3))
        gce.caja(g, -.1, L + .1, alto - .1, alto + .3, -.1, .22, "c_pintura", "#efece2", sin="")


cuerpo_gc(-12, 12, -8, 8, 6.4, sin_frente=True)
cuatro_aguas(gce, -12, 12, -8, 8, 6.7, 10.6)
cuerpo_gc(-29, -12, -9, 5, 3.9)
cuatro_aguas(gce, -29, -12.6, -9, 5, 4.2, 6.6)
cuerpo_gc(12, 23, -6, 6, 3.9)
cuatro_aguas(gce, 12.6, 23, -6, 6, 4.2, 6.4)
# fachada: cuatro pilastras, puertas entre ellas y banda del rótulo (sin texto: no se lee en la foto)
ff = Marco(tuple(gp(12, 8)), tuple(-GU))                          # a: de este a oeste; c: hacia fuera
for a in (5.0, 9.6, 14.4, 19.0):
    gce.caja(ff, a - .4, a + .4, 0, .35, 0, .5, "c_piedra", "#cfc8b8", sin="")
    gce.caja(ff, a - .3, a + .3, .35, 5.55, 0, .38, "c_pintura", "#f0ede4", sin="", bisel=.03)
    gce.caja(ff, a - .42, a + .42, 5.55, 5.8, 0, .5, "c_pintura", "#f0ede4", sin="")
gce.caja(ff, 4.4, 19.6, 5.8, 6.4, 0, .45, "c_pintura", "#f0ede4", sin="")
for a in (7.3, 12.0, 16.7):
    w = 1.9 if a == 12.0 else 1.3
    gce.caja(ff, a - w / 2, a + w / 2, 0, 2.6, .0, .05, "c_negro", "#2a2620", sin="")
    gce.cajas(ff, [(a - w / 2 - .09, a - w / 2, 0, 2.6, 0, .1), (a + w / 2, a + w / 2 + .09, 0, 2.6, 0, .1), (a - w / 2 - .09, a + w / 2 + .09, 2.6, 2.72, 0, .12),
                   (a - .03, a + .03, 0, 2.6, .05, .08)], "c_pintura", "#efece2", sin="")
    gce.caja(ff, a - .45, a + .45, 3.6, 4.5, 0, .05, "c_ventana", "#2e3840", sin="")

# ================================================================ verja de postes en el borde de la herradura (foto de Hester, 1983)
ver = pz.malla("garden_center_verja")
linea = np.array([(268, -80), (280, -66.5), (298, -53.5), (318, -46.5), (337, -44.5), (356, -46.5), (372, -52), (386.5, -61), (399.5, -72), (408, -86), (413, -99)], float)
s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(linea, axis=0), axis=1))]
PUERTA = float(s_[6])
previo = None
for d in np.arange(0, s_[-1], 2.4):
    x, y = np.interp(d, s_, linea[:, 0]), np.interp(d, s_, linea[:, 1])
    if abs(d - PUERTA) < 3.0:
        previo = None
        continue
    b = arr(x, y, cota(x, y))
    ver.barras(b - (0, 0, .1), b + (0, 0, 1.25), .1, "c_hierro", "#3a3c3a")
    if previo is not None:
        for h in (.55, 1.1):
            ver.barras(previo + (0, 0, h), b + (0, 0, h), .03, "c_hierro", "#4a4c4a")
    previo = b
for d in (PUERTA - 3.0, PUERTA + 3.0):                            # los dos machones del paso
    x, y = np.interp(d, s_, linea[:, 0]), np.interp(d, s_, linea[:, 1])
    f = Marco((x, y, cota(x, y)), (1, 0))
    ver.caja(f, -.4, .4, -.1, 1.9, -.4, .4, "c_piedra", "#a58a76", sin="", bisel=.04)
    ver.caja(f, -.5, .5, 1.9, 2.1, -.5, .5, "c_piedra", "#cfc8b8", sin="", bisel=.03)

# ================================================================ jardín de plantas perennes: murete con rótulo, estatua blanca y palmera de abanico
per = pz.malla("garden_center_perennes")
W0 = arr(455.0, -118.0)
HACIA = arr(.803, -.596)                                          # rumbo de la cámara de la foto, hacia el pabellón (supuesto)
LADO = arr(-HACIA[1], HACIA[0])                                   # izquierda de quien mira
EJE = -LADO                                                       # a lo largo del murete, de izquierda a derecha
wz = cota(*W0)
o = W0 - HACIA * .18 - EJE * 2.6
fm = Marco((o[0], o[1], wz), tuple(EJE))
if float(fm.n[:2] @ HACIA) > 0:                                   # la cara del rótulo mira a la cámara
    raise ValueError("murete al revés")
per.caja(fm, 0, 5.2, -.1, .95, -.36, 0, "c_piedra", "#8e5f4c", sin="", bisel=.02)
per.caja(fm, -.06, 5.26, .95, 1.04, -.42, .06, "c_piedra", "#9d7260", sin="")
ran, prop = rotulo(pz, "perennes", ["PERENNIAL  GARDEN"], "#e9e4d6", 96, negrita=True)
alto_r = min(.34, 4.6 / prop)
cartel(per, fm, 2.6 - alto_r * prop / 2, .38, alto_r * prop, alto_r, .015, ran)
for i in range(26):                                               # enredadera seca de enero sobre la coronación y la derecha
    a = rng.uniform(2.8, 5.2) if i > 8 else rng.uniform(0, 5.2)
    p0 = fm.p(a, 1.07, rng.uniform(-.3, .02))
    per.barras(p0, fm.p(a + rng.uniform(-.3, .3), rng.uniform(.6, 1.0) if i > 8 else 1.12, .09), .05, "c_madera", "#4d4a30")
E = W0 + HACIA * 11 + LADO * .6
ez = cota(*E)
anillo(per, E[0], E[1], ez, [(.45, -.1), (.45, .55), (.36, .62), (.01, .63)], "c_piedra", "#bdb6a6", 16)
esculpe(per, figura(1.55, (E[0], E[1], ez + .62), giro=math.degrees(math.atan2(-HACIA[0], HACIA[1])), falda=True), "c_marmol", "#dcd9d0", (.025, .06, .12))
P = W0 + HACIA * 17 + LADO * 5.0
pz_ = cota(*P)
per.torno((P[0], P[1], pz_), [(.42, -.1), (.34, .5), (.27, 1.2), (.25, 4.4), (.5, 4.9), (.55, 5.5), (.2, 6.0), (.01, 6.05)], "c_madera", "#8a7458", n=10, suave=20)
corona = arr(P[0], P[1], pz_ + 5.8)
for i in range(30):                                               # hojas en abanico
    t = i * 2.399963
    inc = -.6 + 1.9 * ((i * 7) % 30) / 29
    d = arr(math.cos(t) * math.cos(inc), math.sin(t) * math.cos(inc), math.sin(inc))
    centro = corona + d * 1.25
    per.barras(corona, centro, .06, "c_madera", "#6d7040")
    u_ = np.cross(d, (0, 0, 1))
    u_ /= np.linalg.norm(u_)
    v_ = np.cross(u_, d)
    for k in range(9):
        a = -1.15 + 2.3 * k / 8
        punta = centro + (d * math.cos(a) + u_ * math.sin(a)) * 1.05 - (0, 0, .28 + .25 * abs(a))
        base1, base2 = centro + u_ * (a - .12) * .12, centro + u_ * (a + .12) * .12
        col_h = "#56663a" if i % 4 else "#77704a"
        placa(per, [base1, punta, base2], "c_piedra", col_h, arriba=v_)
        placa(per, [base1, punta, base2], "c_piedra", col_h, arriba=-v_)

# ================================================================ pabellón chino de Taipéi (regalo de 1976, puesto en 1978)
# Sitio: el único objeto de la aérea (1983 y 1995) al este de LaBranch que casa con las fotos. Colores supuestos (fotos en blanco y negro).
tai = pz.malla("pabellon_taipei")
PX, PY = 486.3, -141.0
bz = cota(PX, PY)
MARMOL, LACA, TEJA_T, VIGA = "#e4e0d4", "#8e2f24", "#deded4", "#2f5a4c"     # cubierta casi blanca en la aérea de 17/02/1983
GIRO = math.radians(150)                                          # la escalinata mira al noroeste, hacia el Garden Center


def hexa(r, h, k=0.0):
    return [arr(PX + r * math.cos(GIRO + math.pi / 6 + math.pi / 3 * (i + k)), PY + r * math.sin(GIRO + math.pi / 6 + math.pi / 3 * (i + k)), bz + h) for i in range(6)]


for r, h0, h1 in ((4.55, -.15, .2), (4.3, .2, .92), (4.45, .92, 1.1)):
    losa(tai, [p[:2] for p in hexa(r, 0)], bz + h0, bz + h1, "c_marmol", MARMOL)
esq = hexa(4.2, 1.1)
for i in range(6):
    a, b = esq[i], esq[(i + 1) % 6]
    tramos = [(0, 1)] if i != 5 else [(0, .24), (.76, 1)]          # hueco de la escalinata
    for t0, t1 in tramos:
        p0, p1 = a + (b - a) * t0, a + (b - a) * t1
        n = max(1, int(np.linalg.norm(p1 - p0) / .95))
        for k in range(n + 1):
            q = p0 + (p1 - p0) * k / n
            tai.torno(tuple(q), [(.11, 0), (.1, .8), (.14, .86), (.07, .93), (.1, 1.0), (.01, 1.06)], "c_marmol", MARMOL, n=8)
        for h, g in ((.18, .1), (.68, .14)):
            tai.barras(p0 + (0, 0, h), p1 + (0, 0, h), g, "c_marmol", MARMOL)
        for k in range(n):
            q = p0 + (p1 - p0) * (k + .5) / n
            tai.barras(q + (0, 0, .2), q + (0, 0, .64), .13, "c_marmol", "#d6d2c6")
dirn = arr(math.cos(GIRO), math.sin(GIRO), 0)
lat = arr(-dirn[1], dirn[0], 0)
fe = Marco(tuple(arr(PX, PY, bz) + dirn * (4.35 * math.cos(math.pi / 6)) - lat * 1.05), tuple(lat[:2]))
s_f = 1.0 if float(fe.n[:2] @ dirn[:2]) > 0 else -1.0
for i in range(5):
    c0, c1 = sorted((s_f * i * .34, s_f * (i + 1) * .34))
    tai.caja(fe, 0, 2.1, -.15, 1.1 - .22 * i, c0, c1, "c_marmol", MARMOL, sin="")
for a in (0.0, 2.1):
    tai.barras(fe.p(a, 1.75, s_f * .05), fe.p(a, .75, s_f * 1.65), .14, "c_marmol", MARMOL)
    for t in (0, .5, 1):
        tai.barras(fe.p(a, 1.1 - 1.05 * t, s_f * (.05 + 1.6 * t)), fe.p(a, 1.75 - 1.0 * t, s_f * (.05 + 1.6 * t)), .13, "c_marmol", MARMOL)
cols = hexa(2.55, 1.1)
for i in range(6):
    a, b = cols[i], cols[(i + 1) % 6]
    tai.torno(tuple(a), [(.3, 0), (.3, .12), (.2, .2), (.18, 3.05), (.24, 3.15)], "c_pintura", LACA, n=12)
    for k in range(10):                                           # arco y enjutas entre columnas
        t0, t1 = k / 10, (k + 1) / 10
        h0, h1 = (2.35 + .5 * math.sqrt(max(0, 1 - (2 * t - 1) ** 2)) for t in (t0, t1))
        p0, p1 = a + (b - a) * t0, a + (b - a) * t1
        q = [p0 + (0, 0, h0), p1 + (0, 0, h1), p1 + (0, 0, 3.0), p0 + (0, 0, 3.0)]
        fuera = (a + b) / 2 - arr(PX, PY, bz + 1.1)
        fuera[2] = 0
        for sg in (1, -1):
            placa(tai, [p + fuera * .02 * sg for p in q], "c_pintura", LACA, arriba=fuera * sg)
    for h, g, c_ in ((3.02, .2, LACA), (3.28, .24, VIGA), (3.55, .16, "#b08a34")):
        tai.barras(a + (0, 0, h), b + (0, 0, h), g, "c_pintura", c_)
anillos_t = ((4.05, 4.62, .55), (3.0, 5.05, .24), (2.0, 5.6, .09), (1.05, 6.3, .0), (.22, 7.05, .0))    # radio, altura, cuánto suben las puntas


# la cubierta va en su propia malla y sin oclusión: con ella salía casi negra
tai_techo = pz.malla("pabellon_taipei_techo")


def punto_t(i, s, nivel):
    r, h, sube = anillos_t[nivel]
    e = hexa(r, h)
    q = e[i] + (e[(i + 1) % 6] - e[i]) * s
    k = abs(2 * s - 1) ** 3
    c = arr(PX, PY, q[2])
    q = c + (q - c) * (1 + .06 * k * (sube > .3))
    return q + (0, 0, sube * k)


for i in range(6):
    for n in range(len(anillos_t) - 1):
        for k in range(8):
            q = [punto_t(i, k / 8, n), punto_t(i, (k + 1) / 8, n), punto_t(i, (k + 1) / 8, n + 1), punto_t(i, k / 8, n + 1)]
            for t3 in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                placa(tai_techo, t3, "c_pintura", TEJA_T, arriba=(0, 0, 1))
                placa(tai, [p - (0, 0, .1) for p in t3], "c_pintura", "#5a2a20", arriba=(0, 0, -1))
        with tai.en(0):
            for k in range(1, 8):                                  # canales de teja
                tai.barras(punto_t(i, k / 8, n) + (0, 0, .04), punto_t(i, k / 8, n + 1) + (0, 0, .04), .07, "c_pintura", "#59603a")
        tai.barras(punto_t(i, 0, n) + (0, 0, .09), punto_t(i, 0, n + 1) + (0, 0, .09), .18, "c_pintura", "#4c5232")
    for k in range(8):                                             # canto del alero
        a, b = punto_t(i, k / 8, 0), punto_t(i, (k + 1) / 8, 0)
        tai.barras(a - (0, 0, .05), b - (0, 0, .05), .13, "c_pintura", "#4c5232")
tai.torno((PX, PY, bz + 6.95), [(.3, 0), (.18, .18), (.28, .4), (.1, .6), (.16, .75), (.04, .9), (.01, 1.35)], "c_pintura", "#b08a34", n=10)

# ================================================================ monumento a George H. Hermann (1981): Fannin con Outer Belt
# Plazoleta de granito y fuente de las ortofotos; estatua de pie de Lonnie J. Edwards (Cite, 1983). Medidas de vaso y pedestal supuestas.
mon = pz.malla("monumento_hermann")
HX, HY = -460.4, -707.8
hz = cota(HX, HY)
for r, h0, h1, col_ in ((7.6, -.25, .07, "#b79a92"), (5.4, .07, .09, "#8f7a76")):
    losa(mon, circulo(HX, HY, r, 8, 22.5, 382.5), hz + h0, hz + h1, "c_granito", col_)
anillo(mon, HX, HY, hz, [(4.5, .05), (4.5, .55), (4.6, .62), (3.95, .62), (3.95, .15)], "c_granito", "#ad8c84", 48)
anillo(mon, HX, HY, hz, [(3.95, .42), (.01, .42)], AGUA, None, 40)
fh = Marco((HX, HY, hz), (.707, -.707))
mon.caja(fh, -.85, .85, .1, .75, -.85, .85, "c_granito", "#a07f78", sin="", bisel=.05)
mon.caja(fh, -.6, .6, .75, 2.25, -.6, .6, "c_granito", "#b4958d", sin="", bisel=.04)
mon.caja(fh, -.72, .72, 2.25, 2.45, -.72, .72, "c_granito", "#a07f78", sin="", bisel=.04)
ran, prop = rotulo(pz, "hermann", ["GEORGE H. HERMANN"], "#2f2622", 96, negrita=True)
frente = 1.0 if float(fh.n[:2] @ arr(-1, -1)) > 0 else -1.0
if frente > 0:
    cartel(mon, fh, -.5, 1.55, 1.0, 1.0 / prop, .615, ran)
else:
    cartel(mon, Marco((HX, HY, hz), (-.707, .707)), -.5, 1.55, 1.0, 1.0 / prop, .615, ran)
esculpe(mon, figura(2.15, (HX, HY, hz + 2.45), giro=-45), "c_bronce", "#3f4436", (.022, .06, .13))

# Sin jardín japonés (inaugurado en 1992): en 1981-1983 solo había arboleda y una calzada en curva.

solo = sys.argv[1:] or None
pz.guardar(solo=solo)
if not solo or "pabellon_taipei_techo" in solo:
    pz.guardar(oclusion=False, solo=["pabellon_taipei_techo"])
