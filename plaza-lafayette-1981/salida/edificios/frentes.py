"""Tribunal de Apelaciones, Hale Boggs, casa roja, Lafayette Hotel y Pan-American con relieve modelado, sin fotos pegadas.

Las medidas del Tribunal y de Hale Boggs salen en píxeles de las fotos enderezadas de la versión de Unreal (Commons, CC BY 4.0); las
de la casa roja y el hotel, del reparto de huecos de Unreal. Sin fotos de 1976-1991: ver datos/dudas.
"""
import math

import numpy as np
from kit import Hueco, Marco
from relieve import Foto, figura, palmeta, placa

PIEDRA, SOMBRA, GRIS = "#c6c8c4", "#a9aca8", "#8d8f8d"

# caras que se rehacen: id -> [(p0, p1)], de izquierda a derecha vistas desde fuera
TRIBUNAL = (((70.9, -24.2), (56.2, -82.8)), ((153.2, -42.3), (70.9, -24.2)))
HALE = (((86.0, 36.6), (80.3, 12.2)), ((92.5, 71.0), (84.6, 37.0)), ((80.3, 12.2), (92.2, 9.5)))
ROJO = (((-78.1, -21.1), (-76.4, -13.9)),)
HOTEL = (((-65.7, -51.8), (-76.5, -98.2)), ((-49.9, -55.7), (-65.7, -51.8)), ((-54.9, -75.9), (-49.9, -55.7)))


def cara(p0, p1, z):
    return Marco.entre(p0, p1, z), math.dist(p0, p1)


# ------------------------------------------------------------ Tribunal de Apelaciones (1915)

def almohadillado(m, f, a0, a1, b0, b1, huecos, c=0.0):
    """Planta baja de sillería con las llagas horizontales hondas."""
    m.muro(f, a0, a1, -1.2, b1, huecos, "c_travertino", SOMBRA, c=c)
    m.sillares(f, a0, a1, b0, b1, .46, 2.2, "c_travertino", PIEDRA, saliente=.07, junta=.07, huecos=huecos, c=c)


def ventana_tribunal(m, f, h, c=0.0, fronton=False):
    g = f.mueve(c=c)
    m.ventana(g, h, "guillotina", color="#34302a", paneles=(2, 2))
    m.recercado(g, h, .2, .1, slot="c_travertino", color=PIEDRA, hasta_abajo=False)
    m.caja(g, h.a - h.w / 2 - .3, h.a + h.w / 2 + .3, h.b - .2, h.b, 0, .22, "c_travertino", PIEDRA)
    if fronton:
        m.fronton(g, h.a - h.w / 2 - .45, h.a + h.w / 2 + .45, h.b + h.h + .38, .55, slot="c_travertino", color=PIEDRA, vuelo=.3)


def remate(m, f, a0, a1, F, c=0.0, atico=True):
    """Arquitrabe, friso, dentellones, cornisa y ático de balaustres."""
    m.caja(f, a0, a1, F.b(150), F.b(122), c - .5, c + .14, "c_travertino", PIEDRA, sin="")
    m.caja(f, a0, a1, F.b(122), F.b(96), c - .5, c + .06, "c_travertino", PIEDRA, sin="")
    m.cornisa(f, a0, a1, F.b(96), vuelo=.85, alto=F.b(68) - F.b(96), slot="c_travertino", color=PIEDRA, dentellon=.2, c=c)
    if atico:
        m.balaustrada(f, a0, a1, F.b(68), F.b(32) - F.b(68), .34, slot="c_travertino", color=PIEDRA, c=c + .1, pedestales=4.2)


def portico_bajo(m, f, F, a, z, cota):
    """Los dos portales laterales: arco, columnas anilladas, balcón con balaustres y ventana con frontón y escudo."""
    for d in (-2.3, -1.55, 1.55, 2.3):
        for k in range(10):                                            # fustes de anillos
            b = .1 + k * .46
            m.torno(tuple(f.p(a + d, b, .75)), [(.001, 0), (.33, 0), (.33, .38), (.27, .4), (.27, .46), (.001, .46)], "c_travertino", PIEDRA, n=12, suave=20)
    m.caja(f, a - 2.8, a + 2.8, F.b(505), F.b(468), 0, 1.25, "c_travertino", PIEDRA, sin="")
    m.cornisa(f, a - 2.9, a + 2.9, F.b(468), vuelo=.3, alto=.35, slot="c_travertino", color=PIEDRA, c=1.2)
    m.balaustrada(f, a - 2.7, a + 2.7, F.b(455), F.b(415) - F.b(455), .3, slot="c_travertino", color=PIEDRA, c=1.1)
    y = F.b(228)                                                       # escudo sobre el frontón de la ventana central
    placa(m, f, [(a - .6, y - .5), (a + .6, y - .5), (a + .45, y + .5), (a, y + .9), (a - .45, y + .5)], 0, .3, "c_travertino", PIEDRA)
    for lado in (-1, 1):
        figura(m, f, a + lado * .95, y - .5, 1.0, .2, sentada=-lado)


def pabellon(m, f, F, a0, a1, z, cota, centro_px, ventanas_px, pilastras_px, dentro):
    """Pabellón de esquina. centro_px etc. en píxeles de la foto; dentro(px) los pasa a la distancia en la fachada."""
    c = dentro(centro_px)
    portal = Hueco(c, 0.0, 1.8, F.b(555), flecha=.9, prof=1.3)
    estrechas = [Hueco(c + d, 1.2, .6, 1.9, prof=.4) for d in (-3.6, 3.6)]
    almohadillado(m, f, a0, a1, 0, F.b(495), [portal] + estrechas, c=.25)
    for h in estrechas:
        m.ventana(f.mueve(c=.25), h, "fija", color="#34302a")
    m.puerta(f.mueve(c=.25), portal, hojas=2, color="#26231f")
    altos = []
    for x0, x1 in ventanas_px:
        cen = dentro((x0 + x1) / 2)
        w = (x1 - x0) * F.kx
        altos.append((Hueco(cen, F.b(224), w, F.b(163) - F.b(224), prof=.35), Hueco(cen, F.b(425), w, F.b(325) - F.b(425), prof=.35)))
    m.muro(f, a0, a1, F.b(495), F.b(96), [h for par in altos for h in par], "c_travertino", PIEDRA)
    for i, (h1, h2) in enumerate(altos):
        ventana_tribunal(m, f, h1)
        ventana_tribunal(m, f, h2, fronton=True)
    for x in pilastras_px:
        m.pilastra(f, dentro(x), F.b(430), F.b(150) - F.b(430), .62, "jonico", "c_travertino", PIEDRA) if hasattr(m, "pilastra_") else None
        a = dentro(x)
        m.caja(f, a - .31, a + .31, F.b(430), F.b(128), 0, .2, "c_travertino", PIEDRA)
        m.caja(f, a - .42, a + .42, F.b(430), F.b(412), 0, .3, "c_travertino", PIEDRA)
        m.caja(f, a - .46, a + .46, F.b(128), F.b(115), 0, .34, "c_travertino", PIEDRA)
        for lado in (-1, 1):
            placa(m, f, [(a + lado * .42 + .16 * math.cos(t), F.b(122) + .16 * math.sin(t)) for t in np.linspace(0, 6.28, 10, endpoint=False)], .2, .36, "c_travertino", PIEDRA)
    remate(m, f, a0, a1, F)
    m.cornisa(f, a0, a1, F.b(495), vuelo=.35, alto=.4, slot="c_travertino", color=PIEDRA, c=.25)
    portico_bajo(m, f, F, c, z, cota)


def tribunal(m, z, cota):
    H = 22.0
    # ---------- oeste: pabellones y columnata de siete columnas jónicas (foto de 2048 x 712)
    f, L = cara(*TRIBUNAL[0], z)
    F = Foto(2048, 712, L, H)
    ai, ad = F.a(492), F.a(1470)
    pabellon(m, f, F, 0, ai, z, cota, 248, [(82, 125), (228, 272), (374, 416), (82, 125), (374, 416)][:3], (45, 168, 345, 462), F.a)
    pabellon(m, f, F, ad, L, z, cota, 1808, [(1635, 1676), (1768, 1810), (1903, 1945)], (1605, 1718, 1868, 1988), F.a)
    arcos = [Hueco(F.a(x), 0.0, F.a(68), F.b(555), flecha=F.a(34), prof=1.5) for x in (569, 707, 846, 983, 1119, 1254, 1387)]
    almohadillado(m, f, ai, ad, 0, F.b(495), arcos)
    for h in arcos:
        g = f.mueve(c=-h.prof)
        m.plano(g, h.a - h.w / 2, h.a + h.w / 2, 0, h.b + h.h, 0, "c_negro")
        m.verja(g, h.a - h.w / 2, h.a + h.w / 2, 0, F.b(555) - .7, .16, .03, color="#1b1d1a", c=.05)
        m.recercado(f, h, .5, .14, slot="c_travertino", color=PIEDRA)                           # dovelas
        m.caja(f, h.a - .2, h.a + .2, h.b + h.h - .05, h.b + h.h + .7, 0, .3, "c_travertino", PIEDRA)
    m.cornisa(f, ai, ad, F.b(495), vuelo=.45, alto=.45, slot="c_travertino", color=PIEDRA)
    m.balaustrada(f, ai, ad, F.b(478), F.b(442) - F.b(478), .32, slot="c_travertino", color=PIEDRA, c=.15, pedestales=F.a(136))
    # fondo de la logia, 1,7 m metido: ventanas en arco entre columnas
    fondo = f.mueve(c=-1.7)
    huecos = []
    for x in (682, 812, 945, 1076, 1206):
        huecos.append(Hueco(F.a(x), F.b(405), F.a(58), F.b(255) - F.b(405), flecha=F.a(29), prof=.35))
    for x in (545, 1335):
        huecos += [Hueco(F.a(x), F.b(290), F.a(30), F.b(232) - F.b(290), prof=.3), Hueco(F.a(x), F.b(440), F.a(34), F.b(370) - F.b(440), prof=.3)]
    m.muro(fondo, ai, ad, F.b(495), F.b(150), huecos, "c_travertino", SOMBRA)
    for h in huecos:
        ventana_tribunal(m, fondo, h, fronton=h.b < F.b(400) and h.w < 1.3)
    m.caja(f, ai, ad, F.b(495), F.b(462), -1.7, 0, "c_travertino", SOMBRA, sin="")              # suelo y techo de la logia
    m.caja(f, ai, ad, F.b(160), F.b(150), -1.7, 0, "c_travertino", SOMBRA, sin="")
    for x in (617, 748, 878, 1012, 1142, 1270, 1400):
        m.columna(f, F.a(x), F.b(445), F.b(150) - F.b(445), F.a(25), "jonico", "c_travertino", PIEDRA, c=-.45, estrias=20)
    remate(m, f, ai, ad, F)
    pie = f.p(F.a(980), 0, 2.5)
    baja = float(cota(pie[0], pie[1])) - z
    for k in range(5):                                                                          # escalinata ancha del centro
        v = .34 * (4 - k)
        m.caja(f, F.a(540) - v, F.a(1420) + v, min(baja, -.1) - .3 if k == 0 else -(5 - k) * max(-baja, .2) / 5, -(4 - k) * max(-baja, .2) / 5,
               0, .5 + v, "c_granito_claro", GRIS, sin="")
    # ---------- norte, a Lafayette Street: arcos abajo y dos filas de ventanas (foto de 2048 x 512)
    f, L = cara(*TRIBUNAL[1], z)
    F = Foto(2048, 512, L, H)
    arcos = [Hueco(F.a(x), .2, F.a(56), F.b(385) - .2, flecha=F.a(28), prof=.8) for x in np.linspace(285, 1665, 14)]
    esquinas = [Hueco(F.a(x), 1.2, F.a(40), 3.0, prof=.4) for x in (55, 150, 1900, 1995)]
    almohadillado(m, f, 0, L, 0, F.b(345), arcos + esquinas)
    for h in arcos + esquinas:
        g = f.mueve(c=-h.prof + .4) if h.flecha else f
        m.ventana(g if h.flecha else f, h, "fija", color="#34302a", paneles=(2, 3))
        m.recercado(f, h, .3, .1, slot="c_travertino", color=PIEDRA)
    xs = list(np.linspace(285, 1665, 14))
    altos = [Hueco(F.a(x), F.b(300), F.a(48), F.b(226) - F.b(300), prof=.35) for x in xs]
    atico = [Hueco(F.a(x), F.b(165), F.a(40), F.b(120) - F.b(165), prof=.3) for x in xs]
    pab = [Hueco(F.a(x), F.b(y1), F.a(44), F.b(y0) - F.b(y1), prof=.35) for x in (60, 130, 195, 1855, 1925, 1990) for y0, y1 in ((120, 165), (226, 300))]
    m.muro(f, 0, L, F.b(345), F.b(96), altos + atico + pab, "c_travertino", PIEDRA)
    for h in altos:
        ventana_tribunal(m, f, h, fronton=True)
    for h in atico + pab:
        ventana_tribunal(m, f, h)
    m.cornisa(f, 0, L, F.b(345), vuelo=.5, alto=.45, slot="c_travertino", color=PIEDRA)
    m.verja(f, F.a(230), F.a(1720), F.b(335), .9, .18, .03, color="#2b2e2a", c=.5)
    remate(m, f, 0, L, F)


# ------------------------------------------------------------ Hale Boggs: juzgado de hormigón (1974-1976)

HORMIGON, HORM_CLARO = "#b4afa4", "#c9c5ba"


def hale(m, z):
    alto, z0 = 28.1, 5.0
    for k, (p0, p1) in enumerate(HALE):
        f, L = cara(p0, p1, z)
        # planta baja: cristal retranqueado y pilares
        m.plano(f, 0, L, -1.2, z0 - .5, -1.6, "c_ventana")
        for i in range(int(L / 1.6) + 1):
            m.caja(f, i * 1.6 - .04, i * 1.6 + .04, -.2, z0 - .5, -1.6, -1.5, "c_hierro", "#3a352c")
        for i in range(int(L / 6) + 1):
            x = min(L - .45, .45 + 6 * i)
            m.caja(f, x - .4, x + .4, -1.2, z0 - .5, -.55, .05, "c_prefabricado", HORMIGON, bisel=.05)
        m.caja(f, 0, L, z0 - .5, z0 + .2, -1.7, .35, "c_prefabricado", HORMIGON, sin="")
        if k < 2:                                                      # paño ciego con su gran rehundido, juntas y focos
            paneles = Hueco(L / 2, z0 + 1.0, L - 1.6, alto - z0 - 4.2, prof=.35)
            m.muro(f, 0, L, z0 + .2, alto, [paneles], "c_prefabricado", HORMIGON)
            g = f.mueve(c=-.35)
            m.plano(g, .8, L - .8, paneles.b, paneles.b + paneles.h, 0, "c_prefabricado", HORM_CLARO)
            with m.en(0, 1):
                y = paneles.b + 3.6
                while y < paneles.b + paneles.h - 1:
                    m.caja(g, .8, L - .8, y, y + .025, 0, .006, "c_negro", "#6c675d")
                    y += 3.6
                for i in range(1, int((L - 1.6) / 4.2) + 1):
                    x = .8 + i * (L - 1.6) / (int((L - 1.6) / 4.2) + 1)
                    m.caja(g, x - .012, x + .012, paneles.b, paneles.b + paneles.h, 0, .006, "c_negro", "#6c675d")
                for t in (.2, .5, .8):
                    m.caja(f, L * t - .16, L * t + .16, alto - 1.6, alto - 1.3, 0, .3, "c_acero", "#8a867c")
            continue
        # al sur: rejilla honda de hormigón, con los antepechos en talud y los vidrios bronce de anchos alternos
        filas = (((.04, .1), (.16, .33), (.4, .47), (.55, .74), (.86, .92)), ((.04, .42), (.52, .92)),
                 ((.04, .1), (.17, .75), (.85, .92)), ((.04, .42), (.52, .92)), ((.04, .1), (.16, .33), (.55, .74), (.86, .92)))
        paso = (alto - 2.6 - z0) / len(filas)
        huecos = []
        for i, fila in enumerate(filas[::-1]):
            b = z0 + .9 + paso * i
            huecos += [Hueco(L * (a + c) / 2, b, L * (c - a), paso - 1.45, prof=.75) for a, c in fila]
        m.muro(f, 0, L, z0 + .2, alto, huecos, "c_prefabricado", HORM_CLARO)
        for h in huecos:
            m.ventana(f, h, "fija", color="#4a3a28", paneles=(max(1, round(h.w / .65)), 1))
            a0, a1, b = h.a - h.w / 2 - .16, h.a + h.w / 2 + .16, h.b
            for x0, x1 in ((a0, a0 + .16), (a1 - .16, a1)):            # aletas en talud a los lados
                m.caja(f, x0, x1, b - .1, b + h.h + .1, 0, .3, "c_prefabricado", HORM_CLARO, bisel=.06)
            m.moldura(f, a0, a1, b - .45, [(0, 0), (1, .8), (1, 1), (0, 1)], .42, .45, "c_prefabricado", HORM_CLARO)
        for t in (.12, .4, .68, .92):
            m.caja(f, L * t - .14, L * t + .14, alto - 1.2, alto - .95, 0, .12, "c_negro", "#55524a")


# ------------------------------------------------------------ casa roja con galerías de hierro

def rojo(m, z, alto=15.9):
    f, L = cara(*ROJO[0], z)
    ROJA, NEGRO, VERDE = "#8c1f28", "#181a19", "#1f3a2c"
    puerta = Hueco(.9, .3, 1.15, 3.4, prof=.3)
    bajas = [Hueco(x, 1.0, 1.05, 2.8, prof=.22) for x in (3.4, 5.7)]
    altas = [Hueco(x, b, 1.05, 2.8, prof=.22) for b in (5.1, 9.0) for x in (1.25, 3.65, 6.05)]
    atico = [Hueco(x, 13.0, .9, 1.7, prof=.2) for x in (1.25, 3.65, 6.05)]
    m.muro(f, 0, L, -1.2, .6, [puerta], "c_granito_claro", GRIS, c=.08)
    m.muro(f, 0, L, .6, alto, [puerta] + bajas + altas + atico, "c_estuco", ROJA)
    m.puerta(f, puerta, hojas=1, color="#1d211e")
    for s in (-.78, .78):
        m.caja(f, .9 + s - .14, .9 + s + .14, .3, 4.0, 0, .35, "c_pintura", "#e6e2d6", bisel=.03)
    m.cornisa(f, .9 - 1.05, .9 + 1.05, 4.0, vuelo=.3, alto=.42, slot="c_pintura", color="#e6e2d6")
    for h in bajas + altas + atico:
        m.ventana(f, h, "guillotina", color="#e6e2d6", paneles=(2, 3))
        m.caja(f, h.a - h.w / 2 - .12, h.a + h.w / 2 + .12, h.b + h.h, h.b + h.h + .2, 0, .1, "c_pintura", "#e6e2d6")
        m.caja(f, h.a - h.w / 2 - .1, h.a + h.w / 2 + .1, h.b - .1, h.b, 0, .14, "c_pintura", "#e6e2d6")
        if h.h > 2:
            for lado in (-1, 1):                                       # contraventanas de lamas
                x = h.a + lado * (h.w / 2 + .3)
                m.caja(f, x - .27, x + .27, h.b, h.b + h.h, 0, .05, "c_pintura", "#14281e")
                with m.en(0):
                    for y in np.arange(h.b + .1, h.b + h.h - .08, .11):
                        m.caja(f, x - .21, x + .21, y, y + .055, .05, .075, "c_pintura", VERDE)
    for y in (4.85, 8.75):                                             # dos galerías de hierro con sus pies y encajes
        m.caja(f, 0, L, y - .14, y, 0, 1.35, "c_hierro", NEGRO, sin="")
        m.verja(f, 0, L, y, 1.05, .12, .02, color=NEGRO, c=1.3, puntas=False, travesanos=(.08, .85, 1.0))
        for x in (.06, L * .34, L * .66, L - .06):
            m.barras(f.p(x, y, 1.3), f.p(x, y + 3.75, 1.3), .09, "c_hierro", NEGRO)
            with m.en(0):
                for lado in (-1, 1):
                    if 0 < x + lado * .55 < L:
                        t = np.linspace(0, math.pi / 2, 8)
                        P = f.p(x + lado * .55 * (1 - np.cos(t)), y + 3.1 + .55 * np.sin(t), 1.3)
                        m.barras(P[:-1], P[1:], .035, "c_hierro", NEGRO)
        with m.en(0):
            for x in np.arange(.1, L - .2, .22):
                for y0, y1 in ((y + 3.45, y + 3.72), (y + .12, y + .3)):
                    m.barras(f.p(x, y0, 1.3), f.p(x + .18, y1, 1.3), .022, "c_hierro", NEGRO)
                    m.barras(f.p(x + .18, y0, 1.3), f.p(x, y1, 1.3), .022, "c_hierro", NEGRO)
    m.caja(f, 0, L, 12.55, 12.66, 0, 1.45, "c_hierro", NEGRO, sin="")
    m.mensulas(f, 0, L, alto - .75, .45, .32, .3, "c_pintura", "#d8c9a0")
    m.cornisa(f, 0, L, alto - .75, vuelo=.42, alto=.75, slot="c_estuco", color=ROJA)


# ------------------------------------------------------------ pared del hotel al callejón (callejon.png y hebert.png)

def pared_callejon(m, f, L, alto):
    CREMA = "#e8e0c8"
    az = np.random.default_rng(11)
    puertas = [Hueco(L * .34, .15, 1.0, 2.35, prof=.25), Hueco(L * .62, .15, 1.25, 2.55, prof=.3)]
    bajas = [Hueco(L * .46, 1.5, .8, .9, prof=.18), Hueco(L * .5, 6.0, .7, .7, prof=.18)]
    altas = [Hueco(L * t, b, 1.0, 1.9, prof=.2) for t in (.16, .42, .7, .9) for b in (11.0, 14.6, 18.2, 21.6)]
    m.muro(f, 0, L, -1.2, alto, puertas + bajas + altas, "c_ladrillo_pintado", CREMA)
    for h in puertas:
        m.puerta(f, h, hojas=1, color="#c9bfa8")
        m.caja(f, h.a - h.w / 2 - .12, h.a + h.w / 2 + .12, h.b + h.h, h.b + h.h + .16, 0, .1, "c_estuco", CREMA)
    for h in bajas + altas:
        m.ventana(f, h, "guillotina", color="#e8e4d8", paneles=(2, 2))
        m.alfeizar(f, h, "c_estuco", CREMA)
    with m.en(0, 1):
        for _ in range(130):                                           # desconchones donde asoma el ladrillo y churretes
            a, b = az.uniform(.1, L - .9), az.uniform(.1, 9.0) ** 1.0
            w, h_ = az.uniform(.08, .7), az.uniform(.04, .16)
            if any(a + w > h.a - h.w / 2 - .1 and a < h.a + h.w / 2 + .1 and b + h_ > h.b - .1 and b < h.b + h.h + .1 for h in puertas + bajas):
                continue
            m.plano(f, a, a + w, b, b + h_, .002 + az.random() * .002, "c_estuco", ["#c9bda3", "#d6cbb0", "#b7967c", "#bfb8a6"][az.integers(4)])
    for t in (.09, .55, .8):                                           # bajantes y cables
        m.barras(f.p(L * t, -.2, .12), f.p(L * t, alto - .5, .12), .13, "c_pintura", "#cfc6ae")
    m.barras(f.p(L * .2, 3.4, .05), f.p(L * .8, 2.9, .05), .03, "c_negro", "#222222")
    m.cornisa(f, 0, L, 9.4, vuelo=.14, alto=.22, slot="c_estuco", color=CREMA)
    m.cornisa(f, 0, L, alto - .6, vuelo=.3, alto=.6, slot="c_estuco", color=CREMA)


# ------------------------------------------------------------ Lafayette Hotel (1916)

def hotel(m, z, cota):
    CREMA, LADR, AZUL = "#e3dac4", "#a9664e", "#1d2b52"
    alto = 25.5
    for k, (p0, p1) in enumerate(HOTEL):
        f, L = cara(p0, p1, z)
        liso = k == 2                                                  # la pared del callejón, sin adornos
        n = max(2, round(L / 3.4))
        paso = L / n
        ejes = [paso * (i + .5) for i in range(n)]
        bajos = [] if liso else [Hueco(x, .7, paso * .68, 3.1, flecha=paso * .2, prof=.35) for x in ejes]
        altos = [Hueco(x, 5.4 + 3.7 * p, 1.25, 2.4, prof=.25) for p in range(5) for x in ejes]
        if liso:
            pared_callejon(m, f, L, alto)
            continue
        m.muro(f, 0, L, -1.2, 4.6, bajos, "c_estuco", CREMA, c=.06)
        m.muro(f, 0, L, 4.6, alto, altos, "c_estuco" if liso else "c_ladrillo_rojo", CREMA if liso else LADR)
        for h in altos:
            m.ventana(f, h, "guillotina", color="#ece6d6", paneles=(1, 1))
            m.alfeizar(f, h, "c_piedra", CREMA)
            if not liso:
                m.recercado(f, h, .14, .06, slot="c_piedra", color=CREMA, hasta_abajo=False)
                m.caja(f, h.a - h.w / 2 - .25, h.a + h.w / 2 + .25, h.b + h.h + .14, h.b + h.h + .32, 0, .2, "c_piedra", CREMA)
        if not liso:
            m.sillares(f, 0, L, .1, 4.3, .48, 1.6, "c_estuco", CREMA, saliente=.045, junta=.045, huecos=bajos, c=.06)
            for h in bajos:
                m.ventana(f, h, "fija", color="#2a2c2a", paneles=(3, 1))
            m.cornisa(f, 0, L, 4.45, vuelo=.35, alto=.45, slot="c_piedra", color=CREMA)
            m.caja(f, 0, L, 8.8, 8.98, 0, 1.15, "c_piedra", CREMA, sin="")                      # balcón corrido del tercer piso
            m.verja(f, 0, L, 8.98, 1.05, .13, .02, color="#17191a", c=1.1, puntas=False)
            for i in range(n + 1):
                x = min(max(paso * i, .12), L - .12)
                m.moldura(f, x - .09, x + .09, 8.1, [(0, 0), (.15, .1), (.5, .5), (1, .85), (1, 1), (0, 1)], 1.0, .7, "c_piedra", CREMA)
            m.cornisa(f, 0, L, 19.9, vuelo=.3, alto=.35, slot="c_piedra", color=CREMA)
        else:
            for x in (L * .09, L * .72):
                m.barras(f.p(x, -.2, .14), f.p(x, alto - .5, .14), .18, "c_pintura", "#c9c2ae")
        m.cornisa(f, 0, L, alto - .85, vuelo=.7, alto=.85, slot="c_piedra", color=CREMA, dentellon=0 if liso else .17)
        m.caja(f, 0, L, alto, alto + .7, -.35, .05, "c_estuco", CREMA, sin="")


# ------------------------------------------------------------ Pan-American Life Center (1980), al fondo de Poydras

def panam(m, poligono, z, alto=104.6):
    p = np.asarray(poligono, float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    g = sum(p[i, 0] * p[(i + 1) % len(p), 1] - p[(i + 1) % len(p), 0] * p[i, 1] for i in range(len(p)))
    if g < 0:
        p = p[::-1]
    for a, b in zip(p, np.roll(p, -1, 0)):
        L = math.dist(a, b)
        if L < .5:
            continue
        f = Marco.entre(a, b, z)
        m.plano(f, 0, L, -1.2, 9.0, -1.8, "c_ventana")                   # bajos retranqueados con columnas
        for i in range(int(L / 7) + 1):
            x = min(L - .6, .6 + 7 * i)
            m.torno(tuple(f.p(x, -1.2, -.6)), [(.55, 0), (.55, 10.2)], "c_prefabricado", "#c3bcae", n=10)
        m.plano(f, 0, L, 9.0, alto, -.15, "c_ventana")
        y = 9.0
        while y < alto - 2:
            m.caja(f, 0, L, y, y + 1.25, -.15, .12, "c_prefabricado", "#b9ad9a", sin="")
            y += 3.9
        with m.en(0, 1):
            for i in range(int(L / 3.0) + 1):
                x = min(L - .05, 3.0 * i + .05)
                m.caja(f, x - .05, x + .05, 9.0, alto - 2, -.15, -.02, "c_hierro", "#3c3830")
        m.caja(f, 0, L, alto - 3.0, alto, -.3, .2, "c_prefabricado", "#b9ad9a", sin="")


def quita_tiras(c, segmentos):
    """Triángulos de Unreal (por su centro c) que caen en la franja de las caras rehechas."""
    res = np.zeros(len(c), bool)
    for p0, p1 in segmentos:
        u = np.subtract(p1, p0) / math.dist(p0, p1)
        t, d = (c - p0) @ u, (c - p0) @ np.array((u[1], -u[0]))
        res |= (t > -.8) & (t < math.dist(p0, p1) + .8) & (d > -.9) & (d < 4.6)
    return res
