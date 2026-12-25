"""Cuerpo principal, alas, cubierta y chimeneas."""
import math

import numpy as np

from comun import *

VENT_S = [86.4, 90.1, 93.7, 107.7, 111.3, 115.0]
VENT_T = [34.0, 38.3, 44.6, 48.4, 52.2, 58.0, 61.6, 65.4, 69.0]


# ============================================================ ventanas y sus adornos

def hueco1(a):
    return Hueco(a, P1[0], P1[2], P1[1], flecha=P1[2] / 2, prof=.34)


def hueco2(a):
    return Hueco(a, P2[0], P2[2], P2[1], prof=.32)


def hueco3(a):
    return Hueco(a, P3[0], P3[2], P3[1], prof=.26)


def huecob(a):
    return Hueco(a, 90.15, 1.05, 1.2, prof=.28)


def cortina(m):
    r = m.azar.random()
    if r < .6:
        return ("visillo", float(m.azar.uniform(.8, 1)))
    if r < .85:
        return ("cortinas", float(m.azar.uniform(.3, .5)))
    return ("estor", float(m.azar.uniform(.25, .7)))


def persiana(m, f, h, c, marco):
    """Persiana enrollable blanca (sfm005-01291, octubre de 1974, y sfm005-00038): bajada más o menos en cada ventana."""
    baja = float(m.azar.uniform(.45, .9))
    a0, a1 = h.a - h.w / 2 + marco + .045, h.a + h.w / 2 - marco - .045
    techo = h.b + h.h - (h.flecha if h.flecha > 1e-4 else marco) - .04
    pie = techo - (techo - h.b) * baja
    with m.en(0, 1):                                          # delante de la luna de cada hoja
        medio = h.b + h.h * .52
        if pie < medio:
            m.plano(f, a0, a1, medio, techo, c - h.prof - .030, "c_pintura", "#f6f4ec")
            m.plano(f, a0, a1, pie, medio, c - h.prof - .068, "c_pintura", "#f6f4ec")
        else:
            m.plano(f, a0, a1, pie, techo, c - h.prof - .030, "c_pintura", "#f6f4ec")
    with m.en(2):
        m.plano(f, a0, a1, pie, techo, c - .055, "c_pintura", "#e8e6de")


def ventana1(m, f, h, c=0.0):
    """Planta principal: medio punto, pilastras, ménsulas, friso con dentellones, cornisa plana y clave."""
    a, b, w = h.a, h.b, h.w
    top = b + h.h
    m.ventana(f, h, "guillotina", CARP, c=c, marco=.08, hoja=.06, cortina=cortina(m), reparto=.52)
    persiana(m, f, h, c, .08)
    # estor color crema que llena el medio punto (Highsmith; se ve igual en 2021)
    cen = np.array([a, top - h.flecha])
    q = cen + (h.arco(12) - cen) * [(w - .22) / w, (h.flecha - .11) / h.flecha]
    V = np.column_stack([q[:, 0], np.maximum(q[:, 1], cen[1] + .05)])
    T = np.array([[0, i, i + 1] for i in range(1, len(V) - 1)])
    for niveles, prof in (((0, 1), h.prof + .026), ((2,), .055)):
        with m.en(*niveles):
            m.tri(f.p(V[:, 0], V[:, 1], c - prof)[T[:, ::-1]], "c_pintura", "#e6d49c", marco=f)
    with m.en(0):
        m.recercado(f, h, .17, .08, perfil=MARCO_P, slot=S, color=ARE2, c=c, separa=0)
        m.alfeizar(f, h, S, ARE2, vuelo=.13, alto=.14, orejas=.45, c=c)
        pil = w / 2 + .38
        for x in (a - pil, a + pil):
            m.caja(f, x - .12, x + .12, b + .28, 96.02, c, c + .10, S, ARE, bisel=.01)
            with m.en(0, 1):
                m.caja(f, x - .16, x + .16, b, b + .28, c, c + .14, S, ARE2, bisel=.012)
                m.caja(f, x - .15, x + .15, 96.02, 96.2, c, c + .15, S, ARE2, bisel=.012)
            with m.en(0):
                m.caja(f, x - .065, x + .065, b + .5, 95.8, c + .10, c + .115, S, ARE2)
                m.mensulas(f, x - .14, x + .14, 97.08, 10, .26, .62, S, ARE2, c=c, ancho=.17, extremos=False)
                for k in (-1, 0, 1):
                    m.caja(f, x + k * .06 - .014, x + k * .06 + .014, 96.55, 96.95, c + .2, c + .235, S, ARE3)
        m.caja(f, a - pil - .14, a + pil + .14, 96.2, 96.42, c, c + .09, S, ARE2, bisel=.01)
        with m.en(0, 1):
            m.caja(f, a - .13, a + .13, top - .12, 96.62, c, c + .2, S, ARE, bisel=.02)           # clave
        with m.en(0):
            m.caja(f, a - .09, a + .09, 96.62, 97.0, c, c + .14, S, ARE2, bisel=.012)
            m.dentellones(f, a - pil - .1, a + pil + .1, 97.0, .11, .1, .24, S, ARE2, c=c)
        m.cornisa(f, a - pil - .2, a + pil + .2, 97.08, IMPOSTA, .38, .36, S, ARE2, vueltas=(.3, .3), c=c)
        m.caja(f, a - pil - .1, a + pil + .1, 97.44, 97.6, c, c + .12, S, ARE)
    with m.en(1, 2):
        m.caja(f, a - w / 2 - .7, a + w / 2 + .7, 97.08, 97.55, c, c + .3, S, ARE2)
        for x in (a - w / 2 - .38, a + w / 2 + .38):
            m.caja(f, x - .13, x + .13, b, 97.08, c, c + .12, S, ARE)

def ventana2(m, f, h, c=0.0):
    """Segunda planta: recta, pilastrillas, entablamento y frontón curvo con venera."""
    a, b, w = h.a, h.b, h.w
    m.ventana(f, h, "guillotina", CARP, c=c, marco=.075, hoja=.058, cortina=cortina(m), reparto=.5)
    persiana(m, f, h, c, .075)
    with m.en(0):
        m.recercado(f, h, .13, .06, perfil=MARCO_P, slot=S, color=ARE2, c=c)
        pil = w / 2 + .3
        for x in (a - pil, a + pil):
            m.caja(f, x - .09, x + .09, b + .2, b + h.h - .1, c, c + .08, S, ARE, bisel=.01)
            with m.en(0):
                m.caja(f, x - .12, x + .12, b, b + .2, c, c + .11, S, ARE2, bisel=.01)
                m.caja(f, x - .115, x + .115, b + h.h - .1, b + h.h, c, c + .12, S, ARE2, bisel=.01)
                m.mensulas(f, x - .1, x + .1, 102.75, 10, .2, .46, S, ARE2, c=c, ancho=.14, extremos=False)
        m.caja(f, a - pil - .1, a + pil + .1, 102.2, 102.4, c, c + .1, S, ARE2, bisel=.01)
        with m.en(0):
            m.dentellones(f, a - pil, a + pil, 102.66, .11, .09, .19, S, ARE2, c=c)
        m.cornisa(f, a - pil - .14, a + pil + .14, 102.75, IMPOSTA, .3, .24, S, ARE2, vueltas=(.24, .24), c=c)
        # frontón en segmento, con su moldura y la venera
        R, z0 = .84, 103.06
        ang = np.linspace(0, math.pi, 15)
        q = np.column_stack([a - R * np.cos(ang), z0 + R * .95 * np.sin(ang)])
        qt = np.column_stack([a - (R - .19) * np.cos(ang), z0 + .03 + (R - .19) * .93 * np.sin(ang)])
        with m.en(0, 1):
            m.barrido(f.p(q[:, 0], q[:, 1], c), f.n, escala(MARCO_P, .2, .2), S, ARE2, marco=f)
        T = np.array([[0, i, i + 1] for i in range(1, len(q) - 1)])
        V = f.p(qt[:, 0], qt[:, 1], c + .05)
        m.tri(V[T[:, ::-1]], S, ARE, marco=f)
        with m.en(2):
            m.tri(f.p(q[:, 0], q[:, 1], c + .16)[T[:, ::-1]], S, ARE2, marco=f)
        with m.en(0):
            for g in np.linspace(.25, math.pi - .25, 7):
                p0 = f.p(a, z0 + .09, c + .07)
                p1 = f.p(a - R * .66 * math.cos(g), z0 + .09 + R * .62 * math.sin(g), c + .08)
                m.barras(p0, p1, .045, S, ARE2, lados=3)
            for x in (a - R - .08, a + R + .08):
                m.caja(f, x - .09, x + .09, 103.0, 103.24, c, c + .24, S, ARE2, bisel=.015)
    with m.en(1, 2):
        m.caja(f, a - w / 2 - .5, a + w / 2 + .5, 102.4, 103.0, c, c + .22, S, ARE2)
        m.tri(f.p([a - .9, a + .9, a], [103.05, 103.05, 103.95], c + .1), S, ARE2)

def ventana3(m, f, h, c=0.0):
    m.ventana(f, h, "guillotina", CARP, c=c, marco=.065, hoja=.05, cortina=cortina(m))
    persiana(m, f, h, c, .065)
    m.recercado(f, h, .12, .05, perfil=MARCO_P, slot=S, color=ARE2, c=c, hasta_abajo=True)
    m.alfeizar(f, h, S, ARE2, vuelo=.09, alto=.11, orejas=.2, c=c)
    m.dintel(f, h, alto=.16, slot=S, color=ARE2, vuelo=.09, orejas=.2, c=c)


def ventanab(m, f, h, c=0.0):
    m.ventana(f, h, "guillotina", CARP, c=c, marco=.07, hoja=.05, paneles=(3, 2), cortina=("visillo", .9))
    m.recercado(f, h, .14, .05, perfil=MARCO_P, slot=S, color=ARE3, c=c)
    m.alfeizar(f, h, S, ARE3, vuelo=.09, alto=.1, orejas=.2, c=c)


def bloque(m, f, a, c=0.0, b=98.0, alto=.42):
    """Bloquecito acanalado (triglifo) bajo pilastras y alféizares."""
    with m.en(0):
        m.caja(f, a - .17, a + .17, b, b + alto, c, c + .08, S, ARE2, bisel=.012)
    with m.en(0):
        for k in (-1, 0, 1):
            m.caja(f, a + k * .09 - .025, a + k * .09 + .025, b + .06, b + alto - .06, c + .08, c + .105, S, ARE)


# ============================================================ paños

def pano(m, f, a0, a1, c, ventanas, bajo=True, principal=True, puerta=None, bajos=None, margen=(.8, .8)):
    """Un paño del cuerpo principal entre a0 y a1: muro, sillería y sus ventanas en las posiciones `ventanas`."""
    H1 = [hueco1(a) for a in ventanas] if principal else []
    H2 = [hueco2(a) for a in ventanas]
    H3 = [hueco3(a) for a in ventanas]
    HB = [huecob(a) for a in (bajos if bajos is not None else ventanas)] if bajo else []
    HP = [puerta] if puerta else []
    E = [franja(a0 - .1, a0 + margen[0]), franja(a1 - margen[1], a1 + .1)]
    todos = H1 + H2 + H3 + HB + HP
    muro_cortado(m, f, a0, a1, ZB, ZCOR + .05, todos, S, ARE, c=c, extra_b=(92.35, 98.75, 103.5, 105.4))
    almohadillado(m, f, a0, a1, 89.0, 91.9, HB + HP + E, hilada=.49, largo=1.4, saliente=.03, color=ARE3, c=c)
    almohadillado(m, f, a0, a1, 92.3, ZIMP, H1 + HP + E, color=ARE, c=c)
    almohadillado(m, f, a0, a1, 97.96, 103.93, H2 + E, color=ARE, c=c)
    almohadillado(m, f, a0, a1, 104.2, ZCOR, H3 + E, color=ARE, c=c)
    for h in H1:
        ventana1(m, f, h, c)
    for h in H2:
        ventana2(m, f, h, c)
    for h in H3:
        ventana3(m, f, h, c)
    for h in HB:
        ventanab(m, f, h, c)
    for a in ventanas:
        for x in (a - P2[2] / 2 - .3, a + P2[2] / 2 + .3):
            bloque(m, f, x, c, 98.05, .45)


def cuerpo(m):
    fs = marco(S0, T0, "sur")
    puerta = Hueco(CENTRO - S0, ZP, 3.4, 4.3, flecha=1.7, prof=.9)
    pano(m, fs, 0, S1 - S0, 0.0, [s - S0 for s in VENT_S], puerta=puerta, bajos=[s - S0 for s in (86.4, 90.1, 111.3, 115.0)])
    puerta_principal(m, fs, puerta)

    lat = REC
    for mira, origen, conv in (("este", (S1, T0), lambda t: t - T0), ("oeste", (S0, T1), lambda t: T1 - t)):
        f = marco(*origen, mira)
        r0, r1 = sorted((conv(RT0), conv(RT1)))
        va = [conv(t) for t in VENT_T]
        pano(m, f, 0, r0, 0.0, [a for a in va if a < r0], margen=(.8, .64))
        pano(m, f, r1, T1 - T0, 0.0, [a for a in va if a > r1], margen=(.64, .8))
        pano(m, f, r0, r1, -lat, [a for a in va if r0 < a < r1], bajo=False, principal=False, margen=(.2, .2))
        for a, lado in ((r0, -1), (r1, 1)):
            zs = np.linspace(ZB, ZCOR + .05, 24)
            m.cajas(f, [(*sorted((a, a + lado * .2)), z0, z1, -lat, 0) for z0, z1 in zip(zs[:-1], zs[1:])], S, ARE, sin=("atras", "arriba", "abajo"))
            esquina(m, f, a, 92.4, ZIMP - .1, (.62, .42), lado)
            esquina(m, f, a, 98.62, ZCOR - .1, (.62, .42), lado)

    fn = marco(S1, T1, "norte")
    paladio = Hueco(S1 - CENTRO, 98.6, 3.2, 5.0, flecha=1.6, prof=.4)
    # fachada norte: da al patio y casi no se ve; mismo orden, sin adornos menudos
    Hn = [h(a) for a in (3.2, 7.2, 11.2, 23.2, 27.2, 31.2) for h in (hueco1, hueco2, hueco3)]
    muro_cortado(m, fn, 0, S1 - S0, ZB, ZCOR + .05, Hn + [paladio], S, ARE, o=.4, extra_b=(92.35, 98.75, 103.5, 105.4))
    for h in Hn:
        m.ventana(fn, h, "guillotina", CARP, cortina=cortina(m))
        m.recercado(fn, h, .15, .06, perfil=MARCO_P, slot=S, color=ARE2)
        m.dintel(fn, h, slot=S, color=ARE2, vuelo=.14, orejas=.4)
    m.ventana(fn, paladio, "fija", CARP, cuerpos=(1, 2, 1), cortina=("nada", 0))
    m.recercado(fn, paladio, .24, .1, perfil=MARCO_P, slot=S, color=ARE2)
    m.fronton(fn, S1 - CENTRO - 2.0, S1 - CENTRO + 2.0, 103.8, .9, S, ARE2)

    # esquinas almohadilladas de las cuatro aristas
    caras = [(marco(S0, T0, "sur"), S1 - S0), (marco(S1, T0, "este"), T1 - T0), (marco(S1, T1, "norte"), S1 - S0), (marco(S0, T1, "oeste"), T1 - T0)]
    for k, (f, L) in enumerate(caras):
        g, Lg = caras[(k + 1) % 4]
        for z0, z1 in ((92.4, ZIMP - .1), (98.7, ZCOR - .1)):
            esquina(m, f, L, z0, z1, (.8, .52), -1)
            esquina(m, g, 0, z0, z1, (.52, .8), 1)

    # molduras corridas alrededor de la casa, con el retranqueo de los costados
    plano = [(S0, T0), (S1, T0), (S1, RT0), (S1 - REC, RT0), (S1 - REC, RT1), (S1, RT1), (S1, T1), (S0, T1), (S0, RT1), (S0 + REC, RT1), (S0 + REC, RT0), (S0, RT0)]
    camino(m, plano, 89.45, ZOCALO, .16, .45, color=ARE3, cerrado=True)
    camino(m, plano, 91.9, CORDON, .2, .36, color=ARE2, cerrado=True)
    camino(m, plano, ZIMP, IMPOSTA, .24, .36, color=ARE2, cerrado=True)
    camino(m, plano, 98.6, IMPOSTA, .14, .24, color=ARE2, cerrado=True)
    camino(m, plano, 103.95, IMPOSTA, .13, .26, color=ARE2, cerrado=True)
    cornisa_principal(m, plano)
    balaustrada_cubierta(m)
    central(m)


def cornisa_principal(m, plano):
    camino(m, plano, ZCOR - .28, IMPOSTA, .1, .14, color=ARE2, cerrado=True)
    camino(m, plano, ZCOR + .28, CORNISA, .82, .8, color=ARE2, cerrado=True)
    n = len(plano)
    for i in range(n):
        p, q = plano[i], plano[(i + 1) % n]
        f, L = entre(p, q)
        if L < 1.0:
            continue
        with m.en(0):
            m.mensulas(f, 0.05, L - .05, ZCOR + .55, .74, .55, .36, S, ARE2, ancho=.19)
        with m.en(0):
            m.dentellones(f, 0, L, ZCOR + .02, .15, .13, .2, S, ARE2)


def balaustrada_cubierta(m):
    """Balaustrada de la cubierta: machones sobre cada calle de ventanas, balaustres entre ellos."""
    lados = [((S0, T0), (SC0, T0)), ((SC1, T0), (S1, T0)), ((S1, T0), (S1, RT0)), ((S1 - REC, RT0), (S1 - REC, RT1)), ((S1, RT1), (S1, T1)),
             ((S1, T1), (S0, T1)), ((S0, T1), (S0, RT1)), ((S0 + REC, RT1), (S0 + REC, RT0)), ((S0, RT0), (S0, T0))]
    for p, q in lados:
        f, L = entre(p, q)
        n = max(1, round(L / 4.4))
        tramo_balaustrada(m, f, -.1, L + .1, ZBAL, 1.45, c=.05, macizos=[L * i / n for i in range(n + 1)], ancho_macizo=.62)


def central(m):
    """Cuerpo central sobre el pórtico: tres ventanas entre pilastrillas, tres arcos ciegos y cornisa propia."""
    f = marco(SC0, TC, "sur")
    L = SC1 - SC0
    xs = [L / 2 - 1.95, L / 2, L / 2 + 1.95]
    # Alturas medidas en la diapositiva de 1974 (sfm005-01291) contra las ventanas laterales, y comprobadas en la HABS de 1940:
    # las ventanas pequeñas van a la altura de los frontones de la segunda planta y los arcos, a la de la tercera, bajo la cornisa.
    hv = [Hueco(x, 102.2, 1.2, .95, prof=.25) for x in xs]
    # puertas de la terraza, tapadas desde la calle por la balaustrada
    hp = [Hueco(x, 98.95, 1.15, 2.3, prof=.25) for x in xs]
    m.muro(f, 0, L, 97.6, 107.05, hv + hp, S, ARE, orla=.2)
    for g in (marco(SC0, T0, "oeste"), marco(SC1, TC, "este")):
        m.muro(g, 0, T0 - TC, 97.6, 107.05, (), S, ARE)
    almohadillado(m, f, .6, L - .6, 105.35, 106.85, hilada=.45)
    for h in hv + hp:
        m.ventana(f, h, "guillotina", CARP, marco=.07, hoja=.05, cortina=("estor", .9))
        m.recercado(f, h, .11, .05, perfil=MARCO_P, slot=S, color=ARE2)
    for x in [L / 2 - 2.92, L / 2 - .975, L / 2 + .975, L / 2 + 2.92]:
        m.pilastra(f, x - .15, x + .15, 102.0, 103.4, .11, S, ARE, basa=.16, capitel=.22)
    camino(m, [(SC0, TC), (SC1, TC)], 101.9, IMPOSTA, .12, .2, color=ARE2)
    for x in xs:
        # arco ciego de medio punto con archivolta, tímpano y clave con ménsula
        h = Hueco(x, 103.85, 1.6, 1.15, flecha=.8, prof=.0)
        m.recercado(f, h, .24, .14, perfil=MARCO_P, slot=S, color=ARE2, c=.0, hasta_abajo=True)
        r = Hueco(x, 103.85, 1.05, .9, flecha=.52, prof=.0)
        m.recercado(f, r, .1, .06, perfil=MARCO_P, slot=S, color=ARE, c=.0)
        with m.en(0, 1):
            m.caja(f, x - .15, x + .15, 104.75, 105.45, 0, .22, S, ARE, bisel=.025)
        with m.en(0):
            m.caja(f, x - .2, x + .2, 105.45, 105.58, 0, .26, S, ARE2, bisel=.012)
            m.mensulas(f, x - .1, x + .1, 105.3, 10, .3, .3, S, ARE2, ancho=.16, extremos=False)
    for a, lado, g, a2, l2 in ((0, 1, marco(SC0, T0, "oeste"), T0 - TC, -1), (L, -1, marco(SC1, TC, "este"), 0, 1)):
        esquina(m, f, a, 98.7, 106.6, (.6, .4), lado)
        esquina(m, g, a2, 98.7, 106.6, (.4, .6), l2)
    plano = [(SC0, T0), (SC0, TC), (SC1, TC), (SC1, T0)]
    camino(m, plano, 103.5, IMPOSTA, .18, .28, color=ARE2)
    camino(m, plano, 105.9, IMPOSTA, .12, .2, color=ARE2)
    camino(m, plano, 107.0, CORNISA, .8, 1.1, color=ARE2)
    for p, q in zip(plano[:-1], plano[1:]):
        g, l = entre(p, q)
        with m.en(0):
            m.mensulas(g, .05, l - .05, 107.55, .55, .55, .42, S, ARE2, ancho=.16)
        tramo_balaustrada(m, g, -.05, l + .05, 108.1, 1.15, c=.05, macizos=[0, l], ancho_macizo=.62)


def puerta_principal(m, f, h):
    """Arco profundo, archivolta, cancela de caoba acristalada, soporte liso para el «1000» y montante de medio punto."""
    m.recercado(f, h, .3, .14, perfil=MARCO_P, slot=S, color=ARE2)
    a, p = h.a, -.75
    mad = "#3f221c"
    # fondo: hojas de madera tras la cancela y montante
    m.caja(f, a - 1.7, a + 1.7, ZP, 94.75, p - .14, p - .02, "c_madera", mad)
    q = Hueco(a, 94.75, 3.4, 1.65, flecha=1.65).arco(18)
    m.cristal(f, 0, 0, 0, 0, p - .1, (a - 1.7, a + 1.7, 94.75, 96.4), cortina=("nada", 0), contorno=np.vstack([[a - 1.7, 94.75], [a + 1.7, 94.75], q[::-1][1:-1]]))
    for x in (-1.15, 0, 1.15):
        m.caja(f, a + x - .045, a + x + .045, 94.75, 96.3 - abs(x) * .5, p - .09, p - .03, "c_madera", mad)
    # cancela (vestíbulo saliente de caoba)
    m.caja(f, a - 1.35, a - .62, ZP, 95.0, p, -.25, "c_madera", mad, bisel=.02)
    m.caja(f, a + .62, a + 1.35, ZP, 95.0, p, -.25, "c_madera", mad, bisel=.02)
    m.caja(f, a - 1.45, a + 1.45, 94.95, 95.22, p, -.18, "c_madera", mad, bisel=.025)
    m.caja(f, a - 1.3, a + 1.3, 95.22, 95.34, p, -.24, "c_madera", mad, bisel=.02)
    m.caja(f, a - .62, a + .62, 94.55, 94.95, p, -.3, "c_madera", mad)
    hh = Hueco(a, ZP + .05, 1.16, 2.45, prof=.06)
    m.puerta(f, hh, 1, mad, paneles=((.05, .24, 0), (.30, .95, 1)), c=-.3, tirador="c_dorado", hoja_g=.11)
    with m.en(0):
        m.caja(f, a - .14, a + .14, 94.68, 94.82, -.3, -.285, "c_dorado", "#a8894a")      # placa (las cifras las pone «carteles»)
        for x in (-1.0, 1.0):
            m.caja(f, a + x - .24, a + x + .24, ZP + .25, 94.6, -.25, -.235, "c_madera", "#4b2a21", bisel=.012)


# ============================================================ alas de Polk

def puntos_ala(sc, hacia):
    """Contorno (s, t) del ábside, de izquierda a derecha visto desde fuera; facetas anchas donde van las ventanas."""
    R, tc = 8.0, 48.15
    g = [-54, -45, -27, -18, -9, 9, 18, 27, 45, 54]
    g = sorted(g)
    pts = [(sc + hacia * R * math.cos(math.radians(x)), tc + R * math.sin(math.radians(x))) for x in g]
    # oeste: de norte a sur; este: de sur a norte
    return pts[::-1] if hacia < 0 else pts, g[::-1] if hacia < 0 else g


def ala(m, lado):
    if lado == "o":
        sc, hacia, sr, sj = 78.4, -1, 73.65, S0 + REC
        arco, ang = puntos_ala(sc, hacia)
        plano = [(sj, 55.55), (sr, 55.55)] + arco + [(sr, 40.75), (sj, 40.75)]
    else:
        sc, hacia, sr, sj = 123.0, 1, 127.8, S1 - REC
        arco, ang = puntos_ala(sc, hacia)
        plano = [(sj, 40.75), (sr, 40.75)] + arco + [(sr, 55.55), (sj, 55.55)]
    for i in range(len(plano) - 1):
        p, q = plano[i], plano[i + 1]
        f, L = entre(p, q)
        if L < .05:
            continue
        recto = L > 5
        if recto:                                                     # costado recto: dos ventanas
            lejos = [abs((p[0] + (q[0] - p[0]) * k / L) - sr) for k in (0, L)]
            x0 = [2.8, 6.8]
            va = [x if lejos[0] > lejos[1] else L - x for x in x0]     # medidas desde la casa
        else:
            va = [L / 2] if L > 2.2 else []
        H = [hueco1(a) for a in va]
        HB = [huecob(a) for a in va]
        muro_cortado(m, f, 0, L, ZB, 97.4, H + HB, S, ARE, orla=.2 if recto else 0)
        almohadillado(m, f, 0, L, 89.0, 91.9, HB, hilada=.49, largo=1.4, saliente=.03, color=ARE3)
        E = [franja((L - 8.75 if abs(plano[i + 1][0] - sj) < .1 else 8.75), (L - 8.75 if abs(plano[i + 1][0] - sj) < .1 else 8.75) + .8)] if recto else []
        almohadillado(m, f, 0, L, 92.3, 97.0, H + E, color=ARE)
        for h in H:
            ventana1_ala(m, f, h)
        for h in HB:
            ventanab(m, f, h)
        for a in va:
            bloque(m, f, a - .9, 0, 92.0, .36)
            bloque(m, f, a + .9, 0, 92.0, .36)
        # parapeto macizo con un paño de balaustres sobre cada ventana
        huecos = [(a - .72, a + .72) for a in va]
        m.caja(f, -.04, L + .04, 98.05, 98.3, -.2, .16, S, ARE2, sin=("abajo",))
        m.caja(f, -.05, L + .05, 99.0, 99.15, -.22, .2, S, ARE2, sin=(), bisel=.02)
        x = 0.0
        for h0, h1 in huecos + [(L, L)]:
            if h0 - x > .02:
                m.caja(f, x, h0, 98.3, 99.0, -.16, .1, S, ARE)
                if h0 - x > .7:
                    with m.en(0):
                        m.caja(f, x + .14, h0 - .14, 98.42, 98.9, .1, .125, S, ARE2, bisel=.008)
            x = h1
        for h0, h1 in huecos:
            balaustres(m, f, h0, h1, 98.3, .7, c=0)
    # pilastra almohadillada donde empieza la curva
    for i in range(len(plano) - 1):
        f, L = entre(plano[i], plano[i + 1])
        if L > 5:
            extremo = (L - 8.6) if abs(plano[i][0] - sr) < abs(plano[i + 1][0] - sr) else 8.6
            a = L - 8.9 if abs(plano[i + 1][0] - sr) > abs(plano[i][0] - sr) else 8.9
            a = L - 8.75 if abs(plano[i + 1][0] - sj) < .1 else 8.75
            esquina(m, f, a, 92.4, 97.2, (.8, .55), 1, saliente=.05)
    camino(m, plano, 89.45, ZOCALO, .16, .45, color=ARE3)
    camino(m, plano, 91.9, CORDON, .2, .36, color=ARE2)
    camino(m, plano, 97.3, CORNISA, .55, .75, color=ARE2)
    for i in range(len(plano) - 1):
        f, L = entre(plano[i], plano[i + 1])
        with m.en(0):
            m.dentellones(f, 0, L, 97.3, .15, .13, .17, S, ARE2)
    # azotea
    poli = [xy(*p) for p in plano]
    m.prisma(poli, 98.0, 98.2, "c_cubierta", CUB)


def ventana1_ala(m, f, h):
    ventana1(m, f, h)


# ============================================================ cubierta, chimeneas y mástil

def chimenea(m, s, t, z1, lado=1.3):
    z0 = 107.1
    f = marco(s - lado / 2, t - lado / 2, "sur")
    cara = [f, marco(s + lado / 2, t - lado / 2, "este"), marco(s + lado / 2, t + lado / 2, "norte"), marco(s - lado / 2, t + lado / 2, "oeste")]
    for g in cara:
        m.plano(g, 0, lado, z0, z1 - .5, 0, S, ARE)
        with m.en(0, 1):
            m.caja(g, .1, .24, z0 + .5, z1 - .65, 0, .05, S, ARE2, bisel=.01)
            m.caja(g, lado - .24, lado - .1, z0 + .5, z1 - .65, 0, .05, S, ARE2, bisel=.01)
    q = [(s - lado / 2, t - lado / 2), (s + lado / 2, t - lado / 2), (s + lado / 2, t + lado / 2), (s - lado / 2, t + lado / 2)]
    camino(m, q, z0 + .3, IMPOSTA, .09, .16, color=ARE2, cerrado=True)
    camino(m, q, z1 - .55, CORNISA, .22, .42, color=ARE2, cerrado=True)
    m.prisma([xy(*p) for p in q], z1 - .2, z1 - .08, S, ARE2)
    with m.en(0, 1):
        for dx in (-.25, .25):
            m.torno(pt(s + dx, t, z1 - .08), [(.14, 0), (.12, .25), (.15, .3), (.0, .3)], "c_hierro", "#2a2724", 8)


def cubierta(m):
    poli = [xy(s, t) for s, t in ((S0 + .1, T0 + .1), (S1 - .1, T0 + .1), (S1 - .1, T1 - .1), (S0 + .1, T1 - .1))]
    chimenea(m, 92.0, 35.5, 111.7, 1.8)
    for s, t, z in ((112.0, 34.0, 111.0), (92.0, 62.0, 110.3), (114.0, 64.0, 110.3), (101.0, 50.0, 110.0)):
        chimenea(m, s, t, z)
    # casetón y lucernario central
    m.prisma([xy(*p) for p in ((97.0, 55.0), (105.0, 55.0), (105.0, 62.0), (97.0, 62.0))], 107.1, 108.2, "c_pintura", "#a08f86")
    for k in range(6):
        g = marco(97.6 + k * 1.15, 45.0, "sur")
        m.cuad([g.p([0, 1.05, 1.05, 0], [107.2, 107.2, 108.0, 108.0], [0, 0, -1.6, -1.6])], "c_ventana")
        m.cuad([g.p([1.05, 0, 0, 1.05], [107.2, 107.2, 108.0, 108.0], [-3.2, -3.2, -1.6, -1.6])], "c_ventana")


def mastil(m):
    """Mástil blanco delgado con bola, y la bandera de Estados Unidos (en todas las fotos; izada o no según el día)."""
    base = pt(100.6, 36.0, 107.15)
    m.torno(base, [(.13, 0), (.12, .5), (.09, 4), (.06, 9), (.045, 12), (0, 12)], "c_pintura", "#e8e6e0", 8)
    m.torno(base + [0, 0, 12.0], [(0, 0), (.09, .05), (.11, .12), (.09, .19), (0, .22)], "c_dorado", "#b59a55", 8)
    f = marco(100.6, 36.0, "sur")
    ancho, alto, top = 2.9, 1.55, 107.15 + 11.85
    nx = 12
    def onda(x):
        return .22 * np.sin(x * 3.1) * (x / ancho)
    def cae(x):
        return -.35 * (x / ancho) ** 1.6
    xs = np.linspace(0, ancho, nx + 1)
    for k in range(13):
        y1, y0 = top - alto * k / 13, top - alto * (k + 1) / 13
        for x0, x1 in zip(xs[:-1], xs[1:]):
            azul = k < 7 and x1 <= ancho * .42
            col = "#27305a" if azul else ("#a3262e" if k % 2 == 0 else "#e9e6de")
            Q = f.p([x0 + .05, x1 + .05, x1 + .05, x0 + .05], [y0 + cae(x0), y0 + cae(x1), y1 + cae(x1), y1 + cae(x0)], [onda(x0), onda(x1), onda(x1), onda(x0)])
            m.cuad([Q], "c_lona", col)
            m.cuad([Q[::-1]], "c_lona", col)


# ============================================================ detalles del muro

def detalles(m):
    """Bajantes en los rincones de atrás, respiraderos del basamento y manchas."""
    fe = marco(S1, T0, "este")
    fo = marco(S0, T1, "oeste")
    for f, a in ((fe, RT1 - T0 + .7), (fo, T1 - RT1 - .7), (fe, T1 - T0 - 1.0), (fo, 1.0)):
        m.bajante(f, a, 89.2, 105.9, "c_cobre", "#4f6358", c=.02, d=.11)
    fn = marco(S1, T1, "norte")
    for a in (1.0, 33.4):
        m.bajante(fn, a, 89.0, 105.9, "c_cobre", "#4f6358", c=.02, d=.11)
    with m.en(0):
        for s in (84.5, 88.2, 113.0, 116.8):
            f = marco(s, T0, "sur")
            m.caja(f, -.25, .25, 89.55, 89.85, .02, .05, "c_hierro", "#2b2825")
            for k in range(6):
                m.caja(f, -.21 + k * .08, -.18 + k * .08, 89.58, 89.82, .05, .065, "c_hierro", "#16140f")
    x0, y0 = xy(S0 - 16, T0 - 7)
    x1, y1 = xy(S1 + 16, T1 + 3)
    lo, hi = (min(x0, x1) - 6, min(y0, y1) - 6), (max(x0, x1) + 6, max(y0, y1) + 6)
    m.manchas(((lo[0], lo[1], 87.0), (hi[0], hi[1], 90.4)), .30, "#2d251d", True)
    m.manchas(((lo[0], lo[1], 105.0), (hi[0], hi[1], 106.3)), .18, "#2d251d", False)


def construye(pz):
    m = pz.malla("casa")
    cuerpo(m)
    m.prisma([xy(s, t) for s, t in ((S0 + .4, T0 + .1), (S1 - .4, T0 + .1), (S1 - .4, T1 - .1), (S0 + .4, T1 - .1))], 106.6, 107.15, "c_cubierta", CUB)
    detalles(m)
    a = pz.malla("alas")
    ala(a, "o")
    ala(a, "e")
    c = pz.malla("cubierta")
    cubierta(c)
    mastil(c)
