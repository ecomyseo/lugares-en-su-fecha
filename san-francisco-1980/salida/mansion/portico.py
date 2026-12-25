"""Pórtico de pilares pareados, escalinata, farolas de globo, farol colgante, pasamanos y ala trasera."""
import math

from comun import *

PILARES = [-7.85, -6.9, -3.9, -3.05, 3.05, 3.9, 6.9, 7.85]        # respecto al eje
CENTRO_T = 24.55                                                # el vano central sale un poco más
LADO_T = 25.4
ZCAP = 97.7                                                     # diapositiva de 1974 y HABS: el entablamento va a la altura de la imposta


def solido(m, abajo, arriba, slot=S, color=ARE, sin_abajo=True):
    """Cuerpo de seis caras: cuatro puntos abajo y cuatro arriba, en sentido antihorario vistos desde arriba."""
    b, t = np.array(abajo), np.array(arriba)
    caras = [t[[0, 1, 2, 3]]] + [np.array([b[i], b[(i + 1) % 4], t[(i + 1) % 4], t[i]]) for i in range(4)]
    if not sin_abajo:
        caras.append(b[[3, 2, 1, 0]])
    m.cuad(np.array(caras), slot, color)


def caja_st(m, s0, s1, t0, t1, z0, z1, slot=S, color=ARE, sin_abajo=True):
    q = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
    solido(m, [pt(s, t, z0) for s, t in q], [pt(s, t, z1) for s, t in q], slot, color, sin_abajo)


def pilar(m, s, t, z0, z1, ancho=.62):
    """Pilar cuadrado liso, algo afinado, con basa y capitel dórico."""
    def cuad_(z, a):
        return [pt(s + dx * a / 2, t + dt * a / 2, z) for dx, dt in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    solido(m, cuad_(z0 + .28, ancho), cuad_(z1 - .3, ancho * .88), color=varia(ARE, .05, m.azar))
    caja_st(m, s - ancho * .64, s + ancho * .64, t - ancho * .64, t + ancho * .64, z0, z0 + .14, color=ARE2)
    with m.en(0, 1):
        solido(m, cuad_(z0 + .14, ancho * 1.2), cuad_(z0 + .28, ancho), color=ARE2)
        solido(m, cuad_(z1 - .3, ancho * .88), cuad_(z1 - .24, ancho * .98), color=ARE2)
    with m.en(0):
        caja_st(m, s - ancho * .5, s + ancho * .5, t - ancho * .5, t + ancho * .5, z1 - .24, z1 - .18, color=ARE2, sin_abajo=False)
        caja_st(m, s - ancho * .46, s + ancho * .46, t - ancho * .46, t + ancho * .46, z1 - .18, z1 - .13, color=ARE)
    solido(m, cuad_(z1 - .13, ancho * .9), cuad_(z1 - .08, ancho * 1.18), color=ARE2)
    caja_st(m, s - ancho * .6, s + ancho * .6, t - ancho * .6, t + ancho * .6, z1 - .08, z1, color=ARE2, sin_abajo=False)


def pedestal_porche(m, s0, s1, t0, t1):
    """Pedestal bajo cada pareja, con su recuadro, desde el suelo del porche."""
    caja_st(m, s0, s1, t0, t1, ZP, ZP + .98)
    with m.en(0, 1):
        caja_st(m, s0 - .07, s1 + .07, t0 - .07, t1 + .07, ZP, ZP + .2, color=ARE2)
        caja_st(m, s0 - .08, s1 + .08, t0 - .08, t1 + .08, ZP + .92, ZP + 1.08, color=ARE2, sin_abajo=False)
    with m.en(0):
        f, L = entre((s0, t0), (s1, t0))
        m.cajas(f, [(.18, L - .18, ZP + .32, ZP + .37, 0, .03), (.18, L - .18, ZP + .75, ZP + .8, 0, .03), (.18, .23, ZP + .37, ZP + .75, 0, .03), (L - .23, L - .18, ZP + .37, ZP + .75, 0, .03)], S, ARE2)


def triglifos(m, p, q, paso=.86):
    f, L = entre(p, q)
    n = max(1, round(L / paso))
    for i in range(n + 1):
        a = min(max(L * i / n, .16), L - .16)
        with m.en(0, 1):
            m.caja(f, a - .15, a + .15, 98.02, 98.53, 0, .035, S, ARE)
        with m.en(0):
            for k in (-1, 0, 1):
                m.caja(f, a + k * .095 - .028, a + k * .095 + .028, 98.04, 98.51, .035, .065, S, ARE2)
            m.caja(f, a - .17, a + .17, 97.9, 97.96, 0, .07, S, ARE2)


def portico(m):
    cx = CENTRO
    # cuerpo bajo: macizo del porche, con su zócalo, en los dos vanos laterales y el central (rematado por la escalinata)
    for s0, s1, t0 in ((PS0, SC0 - .6, LADO_T), (SC1 + .6, PS1, LADO_T)):
        caja_st(m, s0 + .15, s1 - .15, t0 + .1, T0, ZB, ZP)
        f, L = entre((s0 + .15, t0 + .1), (s1 - .15, t0 + .1))
        almohadillado(m, f, 0, L, 89.0, 91.9, hilada=.49, largo=1.3, saliente=.03, color=ARE3)
        for dx in (1.0,):
            h = Hueco(L / 2, 90.15, 1.05, 1.2, prof=.03)
            m.ventana(f, h, "guillotina", CARP, c=.1, paneles=(3, 2), cortina=("nada", 0))
            m.recercado(f, h, .14, .06, perfil=MARCO_P, slot=S, color=ARE3, c=.1)
        camino(m, [(s0 + .15, T0), (s0 + .15, t0 + .1), (s1 - .15, t0 + .1), (s1 - .15, T0)], 91.9, CORDON, .18, .3, color=ARE2)
        camino(m, [(s0 + .15, T0), (s0 + .15, t0 + .1), (s1 - .15, t0 + .1), (s1 - .15, T0)], 89.45, ZOCALO, .14, .45, color=ARE3)
    caja_st(m, SC0 - .6, SC1 + .6, 25.0, T0, ZB, ZP, color=ARE2)
    for k in range(5):                                            # losas del porche
        caja_st(m, cx - 8.0 + k * 3.2 + .01, cx - 8.0 + (k + 1) * 3.2 - .01, 25.45, T0, ZP - .02, ZP + .004, color=varia("#8b6a5d", .06, m.azar))

    # pedestales, pilares al frente, exentos en los costados y pilastras contra el muro
    for d0, d1, t in ((-7.85, -6.9, LADO_T), (-3.9, -3.05, CENTRO_T), (3.05, 3.9, CENTRO_T), (6.9, 7.85, LADO_T)):
        pedestal_porche(m, cx + d0 - .46, cx + d1 + .46, t, t + .95)
        for d in (d0, d1):
            pilar(m, cx + d, t + .48, ZP + 1.08, ZCAP)
    for s in (cx - 7.75, cx + 7.75):
        pedestal_porche(m, s - .45, s + .45, 28.0, 28.9)
        pilar(m, s, 28.45, ZP + 1.08, ZCAP)
        caja_st(m, s - .34, s + .34, T0 - .18, T0, ZP, ZCAP - .3, color=ARE)
        caja_st(m, s - .42, s + .42, T0 - .26, T0, ZCAP - .3, ZCAP, color=ARE2, sin_abajo=False)

    # antepechos de balaustres: vanos laterales y costados
    tramos = [((cx - 6.45, LADO_T + .3), (cx - 4.35, LADO_T + .3)), ((cx + 4.35, LADO_T + .3), (cx + 6.45, LADO_T + .3))]
    for s in (cx - 7.75, cx + 7.75):
        for t0, t1 in ((LADO_T + .95, 28.0), (28.9, T0 - .2)):
            tramos.append(((s, t1), (s, t0)) if s < cx else ((s, t0), (s, t1)))
    for p, q in tramos:
        f, L = entre(p, q)
        if L > .4:
            tramo_balaustrada(m, f, 0, L, ZP, .98)

    # entablamento: arquitrabe, friso con triglifos y cornisa, quebrado sobre las parejas
    frente = [(cx - 8.3, T0), (cx - 8.3, LADO_T), (SC0 - .65, LADO_T), (SC0 - .65, CENTRO_T), (SC1 + .65, CENTRO_T), (SC1 + .65, LADO_T), (cx + 8.3, LADO_T), (cx + 8.3, T0)]
    interior = [(cx - 7.4, T0), (cx - 7.4, LADO_T + .9), (SC0 - .65 + .9, LADO_T + .9), (SC0 - .65 + .9, CENTRO_T + .9),
                (SC1 + .65 - .9, CENTRO_T + .9), (SC1 + .65 - .9, LADO_T + .9), (cx + 7.4, LADO_T + .9), (cx + 7.4, T0)]
    for i in range(len(frente) - 1):
        p, q = frente[i], frente[i + 1]
        r, s = interior[i + 1], interior[i]
        abajo = [pt(*v, ZCAP) for v in (p, q, r, s)]
        arriba = [pt(*v, 98.6) for v in (p, q, r, s)]
        solido(m, abajo, arriba, sin_abajo=False)
        if math.dist(p, q) > 1.2:
            triglifos(m, p, q)
    camino(m, frente, ZCAP + .06, IMPOSTA, .08, .14, color=ARE2)
    camino(m, frente, 98.5, CORNISA, .42, .42, color=ARE2)
    # techo crema y losa de la terraza
    caja_st(m, cx - 7.45, cx + 7.45, LADO_T + .85, T0, 98.15, 98.2, "c_pintura", "#d9d4be", sin_abajo=False)
    caja_st(m, cx - 8.45, cx + 8.45, LADO_T - .1, T0, 98.75, 98.92, color=ARE2, sin_abajo=False)
    caja_st(m, SC0 - .8, SC1 + .8, CENTRO_T - .2, LADO_T, 98.75, 98.93, color=ARE2, sin_abajo=False)

    # balaustrada de la terraza, con machones sobre las parejas
    bal = [(cx - 8.1, T0 - .1), (cx - 8.1, LADO_T + .1), (SC0 - .5, LADO_T + .1), (SC0 - .5, CENTRO_T + .1), (SC1 + .5, CENTRO_T + .1),
           (SC1 + .5, LADO_T + .1), (cx + 8.1, LADO_T + .1), (cx + 8.1, T0 - .1)]
    for i in range(len(bal) - 1):
        f, L = entre(bal[i], bal[i + 1])
        if L < 1.2:
            continue
        mz = [.4, L - .4] + ([L / 2] if L > 5.5 and i in (0, 6) else [])
        tramo_balaustrada(m, f, -.05, L + .05, 98.92, 1.02, macizos=mz, ancho_macizo=.75 if i not in (0, 6) else .55)


def peldanos(m, s0, s1, t0, z0, n, huella, contra):
    """n peldaños que suben hacia el norte, cada uno con su bocel."""
    for i in range(n):
        t = t0 + i * huella
        col = varia("#90695c", .06, m.azar)
        caja_st(m, s0, s1, t, t0 + n * huella, z0 + i * contra - .04, z0 + (i + 1) * contra - .045, color=ARE3)
        caja_st(m, s0, s1, t - .03, t + huella, z0 + (i + 1) * contra - .045, z0 + (i + 1) * contra, color=col, sin_abajo=False)


def murete(m, s0, s1, t0, z0, t1, z1, base):
    """Murete inclinado junto a la escalera, con su albardilla."""
    q = lambda a, b, za, zb: [pt(a, t0, za), pt(b, t0, za), pt(b, t1, zb), pt(a, t1, zb)]
    solido(m, q(s0, s1, base, base), q(s0, s1, z0, z1))
    solido(m, q(s0 - .08, s1 + .08, z0, z1), q(s0 - .08, s1 + .08, z0 + .16, z1 + .16), color=ARE2, sin_abajo=False)


def pasamanos(m, s, t0, z0, t1, z1, alto=.82):
    """Barandilla de bronce con sus balaustres planos."""
    m.barras(pt(s, t0, z0 + alto), pt(s, t1, z1 + alto), .085, "c_cobre", BRONCE, lados=8)
    with m.en(0, 1):
        m.barras(pt(s, t0, z0 + .14), pt(s, t1, z1 + .14), .045, "c_cobre", BRONCE)
    n = max(2, round(abs(t1 - t0) / .42))
    for i in range(n + 1):
        k = i / n
        t, z = t0 + (t1 - t0) * k, z0 + (z1 - z0) * k
        with m.en(0):
            m.barras(pt(s, t, z), pt(s, t, z + alto), .04 if i % n else .08, "c_cobre", BRONCE)


def escalinata(m):
    cx = CENTRO
    z0 = 87.85
    h = (ZP - z0) / 28
    z9 = z0 + 9 * h
    peldanos(m, 97.35, 104.05, 14.35, z0, 9, .335, h)
    t9 = 14.35 + 9 * .335
    caja_st(m, 97.35, 104.05, t9, 19.35, ZB, z9, color=ARE2)                        # descansillo
    peldanos(m, cx - 2.45, cx + 2.45, 19.35, z9, 19, .298, h)
    caja_st(m, cx - 2.45, cx + 2.45, 19.35 + 19 * .298, 25.05, ZB, ZP, color=ARE2)
    for s, t0, za, t1, zb in ((cx - .2, 14.4, z0 + h, t9, z9), (cx - .2, t9, z9, 19.35, z9), (cx - .2, 19.35, z9 + h, 25.0, ZP), (103.55, 14.6, z0 + h, t9, z9)):
        pasamanos_hierro(m, s, t0, za, t1, zb)
    for lado in (-1, 1):
        a, b = sorted((cx + lado * 2.45, cx + lado * 3.05))
        murete(m, a, b, 19.1, z9 + .45, 24.0, ZP + .5, ZB)
        caja_st(m, a - .06, b + .06, 24.0, 25.3, ZB, ZP + .72)                        # asiento de la farola
        caja_st(m, a - .14, b + .14, 23.92, 25.3, ZP + .72, ZP + .86, color=ARE2, sin_abajo=False)
        pasamanos(m, cx + lado * 2.3, 19.35, z9, 25.0, ZP)
        a, b = sorted((cx + lado * 3.35, cx + lado * 3.95))
        murete(m, a, b, 14.75, z0 + .75, 19.35, z9 + .55, ZB)
        caja_st(m, a, b, 19.35, 25.3, ZB, z9 + .6)
        with m.en(0, 1):
            farola(m, 98.01 if lado < 0 else 103.99, 23.8, ZP + .1)


def pasamanos_hierro(m, s, t0, z0, t1, z1, alto=.9):
    osc = "#2b2a27"
    m.barras(pt(s, t0, z0 + alto), pt(s, t1, z1 + alto), .06, "c_hierro", osc, lados=6)
    n = max(1, round(abs(t1 - t0) / 1.5))
    for i in range(n + 1):
        k = i / n
        t, z = t0 + (t1 - t0) * k, z0 + (z1 - z0) * k
        with m.en(0, 1):
            m.barras(pt(s, t, z - .05), pt(s, t, z + alto), .045, "c_hierro", osc)


def farola(m, s, t, z):
    """Farola de la escalinata: fuste estriado de bronce verde con hojas en la base y globo blanco opal."""
    # peana de piedra hasta la altura del murete
    caja_st(m, s - .3, s + .3, t - .3, t + .3, 89.5, z + .42)
    z += .42
    b = pt(s, t, z)
    m.torno(b, [(.24, 0), (.24, .06), (.17, .1), (.2, .2), (.13, .3), (.09, .34), (.13, .42), (.15, .5), (.08, .58)], "c_cobre", BRONCE, 12)
    with m.en(0):
        for k in range(8):
            g = k * math.pi / 4
            m.hoja(b + [0, 0, .1], np.array([math.cos(g), math.sin(g), 0]), .12, .3, .09, "c_cobre", BRONCE, fina=False)
    m.torno(b, [(.08, .58), (.062, 1.72), (.1, 1.76), (.1, 1.82), (.055, 1.86), (.07, 1.96), (.15, 2.02), (.12, 2.08), (.0, 2.08)], "c_cobre", BRONCE, 10)
    with m.en(0):
        for k in range(10):
            g = k * math.pi / 5
            o = np.array([math.cos(g) * .075, math.sin(g) * .075, 0])
            m.barras(b + o + [0, 0, .62], b + o * .84 + [0, 0, 1.7], .018, "c_cobre", "#46604f")
    R = .24
    esfera = [(R * math.sin(a), 2.06 + R * (1 - math.cos(a))) for a in np.linspace(.35, math.pi - .001, 9)]
    for niv, n in ((0, 16), (1, 8)):
        with m.en(niv):
            m.torno(b, esfera, "c_pintura", GLOBO, n, suave=60)
    m.torno(b, [(.03, 2.52), (.05, 2.56), (.0, 2.62)], "c_cobre", BRONCE, 8)


def farol(m):
    """Farol hexagonal de bronce oscuro colgado con cadena ante la puerta."""
    s, t = CENTRO, 27.4
    osc = "#26241e"
    b = pt(s, t, 94.55)
    m.barras(b + [0, 0, 1.15], b + [0, 0, 3.6], .03, "c_hierro", osc)
    m.torno(b, [(0, 0), (.05, .02), (.09, .1), (.04, .14), (.2, .24), (.27, .3)], "c_hierro", osc, 6)
    m.torno(b, [(.24, .3), (.29, .9)], "c_escaparate", "#2a2a26", 6)
    with m.en(0, 1):
        for k in range(6):
            g = k * math.pi / 3
            o = np.array([math.sin(g), math.cos(g), 0])
            m.barras(b + o * .245 + [0, 0, .3], b + o * .295 + [0, 0, .9], .035, "c_hierro", osc)
    m.torno(b, [(.29, .9), (.35, .95), (.33, 1.0), (.14, 1.12), (.06, 1.18), (0, 1.24)], "c_hierro", osc, 6)


def trasera(m):
    """Ala de una planta adosada atrás en los años treinta (sencilla: no hay fotos de cerca)."""
    esq = [(96.45, T1), (96.45, 82.15), (113.4, 82.15), (113.4, T1)]
    caras = [((113.4, T1), (113.4, 82.15)), ((113.4, 82.15), (96.45, 82.15)), ((96.45, 82.15), (96.45, T1))]
    for p, q in caras:
        f, L = entre(p, q)
        n = max(1, round(L / 3.6))
        H = [Hueco(L * (i + .5) / n, 92.6, 1.2, 2.4, prof=.22) for i in range(n)]
        muro_cortado(m, f, 0, L, ZB, 97.4, H, S, ARE, o=.4, extra_b=(96.7,))
        almohadillado(m, f, 0, L, 92.3, 97.0, H, hilada=.6, largo=1.6)
        for h in H:
            m.ventana(f, h, "guillotina", CARP, cortina=("estor", .4))
            m.recercado(f, h, .14, .06, perfil=MARCO_P, slot=S, color=ARE2)
            m.alfeizar(f, h, S, ARE2, vuelo=.1)
            m.dintel(f, h, slot=S, color=ARE2, vuelo=.08)
    camino(m, esq, 97.3, CORNISA, .45, .6, color=ARE2)
    camino(m, esq, 91.9, CORDON, .18, .3, color=ARE2)
    for p, q in zip(esq[:-1], esq[1:]):
        f, L = entre(p, q)
        m.caja(f, 0, L, 97.9, 98.7, -.22, .05, S, ARE)
    m.prisma([xy(*p) for p in esq], 97.7, 97.95, "c_cubierta", CUB)


def construye(pz):
    m = pz.malla("portico")
    portico(m)
    farol(m)
    e = pz.malla("escalinata")
    escalinata(e)
    t = pz.malla("trasera")
    trasera(t)
