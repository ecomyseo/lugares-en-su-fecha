"""Grace Cathedral tal como estaba en 1980 (consagrada en 1964): fachada este con sus dos torres, naves, crucero, coro, ábside y aguja.
Cotas del láser (lidar 2023) y proporciones de las fotos HABS de 1993 y de la vista de 2009; ver NOTAS.md."""
import math

import numpy as np

from lib_cat import *  # noqa: F403

# ---------------------------------------------------------- cotas principales (altitud)
G = 93.6                 # arranque de la fachada este (terraza 93,2, portal 94,0)
ZB = 87.6                # pie de los muros (1,5 m bajo el suelo más bajo)
EJE = 38.25              # t del eje de la nave
SF, SC = -40.8, -42.6    # paño de las torres y paño central
TS, TN = 26.6, 49.8      # ejes de las torres
MT = 4.35                # medio lado del fuste
ST = SF - MT             # centro de las torres en s
ALERO, CUMBRE = 122.2, 132.3
NS, NN = 28.95, 47.55    # muros de la nave central
AS, AN = 23.75, 53.3     # muros de las naves laterales
ZLAT = 112.8
XO, XE = -108.6, -93.6   # crucero (oeste, este)
XS, XN = 15.6, 60.8      # hastiales del crucero
PUERTA_S = -39.7


def cornisilla(m, f, a0, a1, b, color=HORM2, vuelo=.16, alto=.34):
    with m.en(0, 1):
        perfil_a(m, f, a0, a1, [(0, b), (vuelo * .35, b), (vuelo, b + alto * .55), (vuelo, b + alto * .75), (0, b + alto)], CONC, color)


def canecillos(m, f, a0, a1, b, paso=.75):
    """Friso de arquillos ciegos bajo los aleros."""
    with m.en(0, 1):
        perfil_a(m, f, a0, a1, [(0, b), (.22, b), (.26, b + .3), (0, b + .34)], CONC, HORM2)
    with m.en(0):
        n = max(1, round((a1 - a0) / paso))
        w = (a1 - a0) / n
        for i in range(n):
            x = a0 + w * (i + .5)
            cinta(m, f, [(x - w / 2, b - .5), (x - w * .22, b - .16), (x, b - .06), (x + w * .22, b - .16), (x + w / 2, b - .5)], .1, 0, .16, CONC, HORM2)


# ================================================================ torres
def torre(pz, tc, norte):
    m = pz.este
    sc = ST
    caras4 = [("E", E(sc + MT, tc - MT)), ("O", O(sc - MT, tc + MT)), ("S", Su(sc - MT, tc - MT)), ("N", No(sc + MT, tc + MT))]
    W = 2 * MT
    c_ = W / 2
    for nom, f in caras4:
        fuera = nom == "E" or nom == ("N" if norte else "S")
        vis = nom != "O"
        bajo = []
        if nom == "E":
            bajo = [dict(a=c_, b=93.9, w=2.3, h=4.25, k=.8, prof=.7, fondo="c_madera", moldura=.22, alfeizar=False)]
        # cuerpo macizo hasta el balcón
        pared(m, f, 0, W, ZB, 113.2, bajo)
        # arcos ciegos
        ciegos = [dict(a=c_ + d, b=116.2, w=2.25, h=6.7, k=1.0, prof=.32, fondo=CONC, maineles=0, moldura=.14, alfeizar=False) for d in (-1.35, 1.35)]
        pared(m, f, 0, W, 113.2, 123.25, ciegos)
        chicos = [dict(a=c_ + d, b=123.65, w=1.05, h=2.35, k=1.1, prof=.4, moldura=.12) for d in (-1.35, 1.35)]
        pared(m, f, 0, W, 123.25, 126.2, chicos)
        # campanario: vanos abiertos de parte a parte
        vn = [dict(a=c_ + d, b=126.5, w=2.05, h=8.9, k=1.15, prof=.75, fondo=None, moldura=.2, guardapolvo=True) for d in (-1.33, 1.33)]
        pared(m, f, 0, W, 126.2, 137.6, vn)
        g = f.mueve(0, 0, -.75)                                              # cara interior de los muros del campanario
        H = [Hueco(v["a"], v["b"], v["w"], v["h"] - 1.0) for v in vn]
        dentro = g.p(0, 0, 0), g.p(W, 0, 0)
        with m.en(0, 1):
            for x0, x1 in ((.75, c_ - 1.33 - 1.02), (c_ - .3, c_ + .3), (c_ + 1.33 + 1.02, W - .75)):
                caras(m, [g.p(x0, 126.5, 0), g.p(x1, 126.5, 0), g.p(x1, 135.4, 0), g.p(x0, 135.4, 0)], -f.n, CONC, HORM3)
            caras(m, [g.p(.75, 135.4, 0), g.p(W - .75, 135.4, 0), g.p(W - .75, 137.6, 0), g.p(.75, 137.6, 0)], -f.n, CONC, HORM3)
        with m.en(0):
            for d in (-1.33, 1.33):                                          # parteluz y antepecho de cada vano; rejas del carillón
                cinta(m, f, [(c_ + d, 126.5), (c_ + d, 129.1)], .14, -.55, -.35, CONC, HORM2)
                cinta(m, f, [(c_ + d - 1.02, 129.1), (c_ + d, 129.55), (c_ + d + 1.02, 129.1)], .16, -.55, -.35, CONC, HORM2)
                if norte:
                    for y in np.arange(129.6, 133.2, .9):
                        cinta(m, f, [(c_ + d - 1.02, y), (c_ + d + 1.02, y)], .09, -.7, -.62, "c_hierro", "#33302b")
        # molduras
        cornisilla(m, f, 0, W, 112.95, vuelo=.22, alto=.45)
        cornisilla(m, f, 0, W, 123.1)
        cornisilla(m, f, 0, W, 137.0, vuelo=.3, alto=.6)
        cornisilla(m, f, 0, W, 99.2 if nom != "E" else 104.4, vuelo=.14)
        # antepecho superior
        calado(m, f, .5, W - .5, 137.6, 140.2, .06, paso=.72, grueso=.3)
        with m.en(0, 1):
            for x in (c_ - 2.0, c_, c_ + 2.0):
                pinaculo(m, *_st(f, x, .08), 139.9, .28, 1.25)
            # balcón calado a media altura, entre contrafuertes
            if fuera:
                perfil_a(m, f, .9, W - .9, [(0, 113.2), (.34, 113.6), (.34, 113.9), (0, 113.9)], CONC, HORM2)
                calado(m, f, .9, W - .9, 113.9, 115.9, .34, paso=1.0, grueso=.2)
        # arco de medio relieve sobre los vanos altos
        with m.en(0):
            for d in (-1.33, 1.33):
                q = ojiva(c_ + d, 134.0, 2.55, 1.0, 8)[0]
                cinta(m, f, q, .1, 0, .14, CONC, HORM2)
                for x in (c_ + d - .7, c_ + d + .7):
                    cinta(m, f, circulo(x, 136.45, .28, 8), .07, 0, .08, CONC, HORM2)
        if nom == "E":
            doselete(m, f, c_, 98.4, 104.4)
            _puerta_madera(m, f, c_, 93.9, 2.3, 4.25, .7)
    # suelo oscuro y techo del campanario, campanas
    caja_st(m, sc - MT + .7, sc + MT - .7, tc - MT + .7, tc + MT - .7, 126.1, 126.4, "c_hormigon", "#4a4843", sin="b")
    with m.en(0, 1):
        poligono_h(m, [(sc - MT + .7, tc - MT + .7), (sc + MT - .7, tc - MT + .7), (sc + MT - .7, tc + MT - .7), (sc - MT + .7, tc + MT - .7)], 137.4, "c_hormigon", "#3c3a35", arriba=False)
    if norte:
        with m.en(0, 1):
            for i, (ds, dt, r) in enumerate(((0, 0, .9), (1.6, -1.5, .55), (1.6, 1.5, .5), (-1.6, -1.5, .6), (-1.6, 1.5, .45), (2.2, 0, .4))):
                z = 129.6 + (i % 3) * .9
                m.torno(P(sc + ds, tc + dt, z), [(r, 0), (r * .92, r * .18), (r * .7, r * .5), (r * .55, r * 1.05), (r * .2, r * 1.25), (.05, r * 1.3)], "c_bronce", n=10)
                caja_st(m, sc + ds - .06, sc + ds + .06, tc - 3.4, tc + 3.4, z + r * 1.3, z + r * 1.3 + .14, "c_hierro", "#2b2925")
    # cubierta baja de chapa (se ve en la foto de 2009)
    caja_st(m, sc - MT + .3, sc + MT - .3, tc - MT + .3, tc + MT - .3, 137.6, 138.3, CONC, HORM3, sin="b")
    caja_st(m, sc - 2.9, sc + 2.9, tc - 2.9, tc + 2.9, 138.3, 140.6, CONC, HORM, sin="b")
    piramide(m, sc, tc, 140.6, 141.4, 4.3, "c_pizarra", "#6d766f")
    # contrafuertes de las esquinas y torrecilla de escalera en la esquina interior delantera
    for nom, f in caras4:
        for lado, a in ((0, .55), (1, W - .55)):
            s_, t_ = _st(f, a, 0)
            esquina_torrecilla = s_ > sc and ((t_ < tc) if norte else (t_ > tc))
            if esquina_torrecilla:
                continue
            if nom == "O" or (nom == ("S" if norte else "N") and s_ < sc):
                contrafuerte(m, f, a, 1.0, [(112.0, 124.5, .45), (124.5, 137.6, .3)])
                continue
            contrafuerte(m, f, a, 1.15, [(ZB, 106.0, 1.0), (106.0, 118.5, .72), (118.5, 129.0, .48), (129.0, 137.4, .28)])
            with m.en(0, 1):
                for y, v in ((109.0, .8), (121.0, .55)):                       # gablete decorativo en cada escalón
                    bloque(m, f, [(a - .5, y), (a + .5, y), (a, y + 1.6)], v - .1, v + .08, CONC, HORM2)
    with m.en(0, 1):
        for ds in (-1, 1):
            for dt in (-1, 1):
                if not (ds > 0 and dt == (-1 if norte else 1)):
                    pinaculo(m, sc + ds * MT, tc + dt * MT, 138.6, .75, 3.0)
    # torrecilla octogonal
    ts, tt = sc + MT - .25, tc + (-1 if norte else 1) * (MT - .25)
    for z0, z1, r in ((ZB, 106.0, 1.35), (106.0, 123.25, 1.25), (123.25, 137.6, 1.15), (137.6, 140.7, 1.08)):
        fuste(m, ts, tt, z0, z1, r, CONC, HORM, 8)
        with m.en(0, 1):
            fuste(m, ts, tt, z1 - .18, z1 + .08, r + .14, CONC, HORM2, 8, tapa=True)
    with m.en(0):
        for z in (108.0, 118.0, 128.0, 133.0):                                 # saeteras de la escalera
            caja_st(m, ts + 1.14, ts + 1.19, tt - .09, tt + .09, z, z + .7, "c_negro", None)
        for i in range(8):
            a = math.radians(22.5 + i * 45)
            pinaculo(m, ts + 1.05 * math.cos(a), tt + 1.05 * math.sin(a), 139.6, .22, 1.6)
    piramide(m, ts, tt, 140.7, 141.6, 1.0, CONC, HORM2, 8, 22.5)
    ensuciar(m, cornisas=(140.2, 137.0, 126.3, 123.1, 113.0, 104.4), base=93.9, semilla=11 if norte else 5)


def _st(f, a, c):
    p = f.p(a, 0, c)
    s, t = geo.a_calle(p[0], p[1])
    return float(s), float(t)


def doselete(m, f, c_, y0, y1):
    """Fajas de gabletes calados y pinaculillos sobre las puertas laterales."""
    with m.en(0, 1):
        cornisilla(m, f, c_ - 3.1, c_ + 3.1, y0 + .1, vuelo=.28, alto=.3)
        cornisilla(m, f, c_ - 3.1, c_ + 3.1, y1 - 1.5, vuelo=.14, alto=.2)
    n = 6
    w = 6.0 / n
    for i in range(n + 1):
        x = c_ - 3.0 + w * i
        with m.en(0, 1):
            m.caja(f, x - .08, x + .08, y0 + .4, y1 - .6, 0, .2, CONC, HORM2)
            piramide(m, *_st(f, x, .12), y1 - .6, y1 + .3, .14, CONC, HORM2)
    with m.en(0):
        for i in range(n):
            x = c_ - 3.0 + w * (i + .5)
            cinta(m, f, ojiva(x, y0 + 2.2, w - .2, 1.0, 6)[0], .09, 0, .14, CONC, HORM2)
            cinta(m, f, [(x - w / 2 + .05, y0 + 2.6), (x, y0 + 3.9), (x + w / 2 - .05, y0 + 2.6)], .1, 0, .2, CONC, HORM2)
            cinta(m, f, [(x, y0 + .4), (x, y0 + 2.2)], .06, 0, .09, CONC, HORM2)
            cinta(m, f, circulo(x, y0 + 3.05, .17, 8), .05, 0, .12, CONC, HORM2)
    # pinácul central
    with m.en(0, 1):
        bloque(m, f, [(c_ - .35, y0 + .4), (c_ + .35, y0 + .4), (c_ + .35, y1 - .2), (c_ - .35, y1 - .2)], 0, .34, CONC, HORM2)
        piramide(m, *_st(f, c_, .2), y1 - .2, y1 + 1.7, .42, CONC, HORM2)


def _puerta_madera(m, f, c_, b, w, h, prof):
    """Hojas de madera oscura con cuarterones, herrajes y tímpano."""
    z = -prof + .06
    y = b + h - 1.25
    with m.en(0, 1):
        cinta(m, f, [(c_ - w / 2, y), (c_ + w / 2, y)], .18, z - .05, z + .1, "c_madera", "#3b2a1e")
        cinta(m, f, [(c_, b), (c_, y)], .08, z - .05, z + .06, "c_madera", "#2a1d14")
    with m.en(0):
        for lado in (-1, 1):
            x = c_ + lado * w / 4
            for y0, y1 in ((b + .2, b + 1.0), (b + 1.15, b + 2.75)):
                cinta(m, f, [(x - w * .17, y0), (x + w * .17, y0), (x + w * .17, y1), (x - w * .17, y1)], .08, z - .02, z + .05, "c_madera", "#4a3424", cerrado=True)
            cinta(m, f, circulo(c_ + lado * .16, b + 1.1, .06, 8), .03, z, z + .07, "c_bronce", None)
            for yy in (b + .45, b + 2.3):
                cinta(m, f, [(c_ + lado * w / 2 - lado * .02, yy), (c_ + lado * w * .15, yy)], .07, z, z + .025, "c_hierro", "#23211e")


# ================================================================ cuerpo central de la fachada este
def fachada_central(pz):
    m = pz.este
    t0 = TS + MT
    W = TN - MT - t0
    f = E(SC, t0)
    c_ = EJE - t0
    R = 3.95
    rz = 117.35
    pared(m, f, 0, W, ZB, 112.4, lisos=[Hueco(c_, 93.9, 6.4, 11.0)])
    pared(m, f, 0, W, 112.4, 122.35, lisos=[Hueco(c_, rz - R, 2 * R, 2 * R)])
    # enjutas del rosetón
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = np.radians(np.linspace(0, 90, 10))
            arco = np.column_stack([c_ + sx * R * np.cos(a), rz + sy * R * np.sin(a)])
            medio = np.column_stack([c_ + sx * (R + .22) * np.cos(a), rz + sy * (R + .22) * np.sin(a)])
            medio = np.column_stack([np.clip(medio[:, 0], c_ - R, c_ + R), np.clip(medio[:, 1], rz - R, rz + R)])
            caras(m, [[f.p(*arco[i], 0), f.p(*medio[i], 0), f.p(*medio[i + 1], 0), f.p(*arco[i + 1], 0)] for i in range(9)], f.n, CONC, HORM)
            caras(m, [[f.p(c_ + sx * R, rz + sy * R, 0), f.p(*medio[i], 0), f.p(*medio[i + 1], 0)] for i in range(9)], f.n, CONC, HORM)
    roseton(pz, f, c_, rz, R)
    with m.en(0, 1):
        cinta(m, f, [(c_ - 4.75, rz - 4.6), (c_ + 4.75, rz - 4.6), (c_ + 4.75, rz + 4.6), (c_ - 4.75, rz + 4.6)], .34, 0, .2, CONC, HORM2, cerrado=True)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = c_ + sx * 3.65, rz + sy * 3.55
                with m.en(0):                                  # medallón: aro, cuadrifolio cerrado y escudo (HABS 1993)
                    liston(m, f, circulo(x, y, .72, 40), .16, 0, .14, HORM2)
                    liston(m, f, cuadrifolio(np.array([x, y]), 0.0, .34, .28, 20), .06, 0, .1, HORM2)
                    liston(m, f, [(x - .24, y + .27), (x + .24, y + .27), (x + .22, y - .06), (x, y - .31), (x - .22, y - .06)], .07, 0, .11, HORM2)
                with m.en(1):
                    cinta(m, f, circulo(x, y, .72, 20), .16, 0, .14, CONC, HORM2, cerrado=True)
    cornisilla(m, f, 0, W, 111.9, vuelo=.3, alto=.5)
    cornisilla(m, f, 0, W, 122.0, vuelo=.34, alto=.55)
    canecillos(m, f, 0, W, 111.75, .65)
    # galería de seis arquillos y pináculo central
    gal = [dict(a=c_ + d, b=122.75, w=1.3, h=3.55, k=1.0, prof=.55, fondo="c_negro", moldura=.13, alfeizar=False) for d in (-4.6, -2.9, -1.35, 1.35, 2.9, 4.6)]
    pared(m, f, 0, W, 122.35, 126.7, gal)
    with m.en(0, 1):
        for d in (-5.45, -3.75, -2.1, 0, 2.1, 3.75, 5.45):
            m.caja(f, c_ + d - .13, c_ + d + .13, 122.55, 126.5, 0, .3, CONC, HORM2)
            pinaculo(m, *_st(f, c_ + d, .15), 126.4, .24 if d else .62, 1.3 if d else 3.4)
        perfil_a(m, f, 0, W, [(-.45, 126.35), (.2, 126.4), (.36, 126.75), (.1, 127.0), (-.45, 127.0)], CONC, HORM2)
    with m.en(0):
        for x in np.arange(.35, W - .2, .42):
            piramide(m, *_st(f, x, .1), 127.0, 127.55, .13, CONC, HORM2)
    # hastial detrás de la galería
    g = E(SC - .75, t0)
    A, B, Cim = (.35, 126.6), (W - .35, 126.6), (c_, 134.0)
    bloque(m, g, [A, B, Cim], -.6, 0, CONC, HORM)
    with m.en(0, 1):
        cinta(m, g, [A, Cim, B], .28, -.62, .14, CONC, HORM2)
        vano_y = 129.0
        cinta(m, g, [(c_ - .35, vano_y), (c_ - .35, vano_y + 1.3), (c_, vano_y + 1.9), (c_ + .35, vano_y + 1.3), (c_ + .35, vano_y)], .12, 0, .1, CONC, HORM2, cerrado=True)
    placa(m, g, [(c_ - .3, 129.05), (c_ + .3, 129.05), (c_ + .3, 130.25), (c_, 130.75), (c_ - .3, 130.25)], .02, "c_negro", None)
    with m.en(0, 1):                                                          # cruz del hastial
        m.caja(g, c_ - .09, c_ + .09, 134.0, 135.3, -.14, .04, CONC, HORM2, sin=())
        m.caja(g, c_ - .42, c_ + .42, 134.7, 134.86, -.14, .04, CONC, HORM2, sin=())
    # machones junto a las torres
    for a in (.32, W - .32):
        contrafuerte(m, f, a, .64, [(ZB, 110.0, .75), (110.0, 121.0, .5), (121.0, 127.0, .34)])
        pinaculo(m, *_st(f, a, .25), 126.6, .55, 3.2)
    ensuciar(m, cornisas=(126.4, 122.0, 111.9, 112.9), base=93.9, semilla=3)


def liston(m, f, pts, ancho, c0, c1, color, cerrado=True):
    """Nervio de tracería con las dos aristas delanteras en bisel, con ingletes (sin cortes en las uniones)."""
    p = np.asarray(pts, float)
    if cerrado and np.allclose(p[0], p[-1]):
        p = p[:-1]
    d = np.diff(np.vstack([p, p[:1]]) if cerrado else p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    n = np.column_stack([-d[:, 1], d[:, 0]])
    a, b = (np.roll(n, 1, 0), n) if cerrado else (np.vstack([n[:1], n]), np.vstack([n, n[-1:]]))
    q = a + b
    q /= np.maximum((q * b).sum(1), .35)[:, None]
    h, bis = ancho / 2, ancho * .28
    perfil = [(-h, c0), (-h, c1 - bis), (-h + bis, c1), (h - bis, c1), (h, c1 - bis), (h, c0)]
    k = len(p)
    seg = [(i, (i + 1) % k) for i in range(k if cerrado else k - 1)]
    for (l0, z0), (l1, z1) in zip(perfil[:-1], perfil[1:]):
        P0, P1 = p + q * l0, p + q * l1
        de, dz = l1 - l0, z1 - z0
        nor = [f.u * (-n[i, 0] * dz) + f.k * (-n[i, 1] * dz) + f.n * de for i in range(len(seg))]
        caras(m, [[f.p(*P0[i], z0), f.p(*P0[j], z0), f.p(*P1[j], z1), f.p(*P1[i], z1)] for i, j in seg], nor, CONC, color)


def cuadrifolio(c, giro, d, r, n):
    """Contorno cerrado de cuatro lóbulos (centros a d del medio, radio r), con las cúspides unidas."""
    u = (d + math.sqrt(2 * r * r - d * d)) / 2
    alfa = math.atan2(u, u - d)
    pts = []
    for k in range(4):
        g = giro + k * math.pi / 2
        o = c + d * np.array([math.cos(g), math.sin(g)])
        for x in np.linspace(g - alfa, g + alfa, n + 1)[:-1]:
            pts.append(o + r * np.array([math.cos(x), math.sin(x)]))
    return np.array(pts)


DALLE = "catedral_dalle"
# vidrio facetado de Loire: azules y turquesas con rojo, oro y blanco, visto de día desde la calle
GEMAS = ("#284a84", "#1f386c", "#246b7c", "#284a84", "#762824", "#1f386c", "#8a6927", "#327c87", "#737c80", "#18284e", "#284a84", "#2d5a3e")


def gema(m, f, pts, c, azar):
    """Una pieza de vidrio: se encoge hacia su centro para que quede la junta oscura."""
    p = np.asarray(pts, float)
    cen = p.mean(0)
    v = p - cen
    p = cen + v * np.clip(1 - .016 / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6), .5, 1)
    placa(m, f, p, c, DALLE, GEMAS[int(azar.integers(len(GEMAS)))])


def roseton(pz, f, a, b, R):
    m = pz.este
    azar = np.random.default_rng(1964)
    aro_ = circulo(a, b, R, 96)[:-1]
    with m.en(0, 1):
        placa(m, f, aro_, -.625, "c_negro", None)                  # las juntas de resina entre piezas
    with m.en(2):
        placa(m, f, circulo(a, b, R, 16)[:-1], -.62, DALLE, "#2a3a66")
    jam = circulo(a, b, R, 48)
    caras(m, [[f.p(*p, 0), f.p(*q, 0), f.p(*q, -.625), f.p(*p, -.625)] for p, q in zip(jam[:-1], jam[1:])],
          [-(f.u * (p[0] - a) + f.k * (p[1] - b)) for p in (jam[:-1] + jam[1:]) / 2], CONC, HORM2)
    piedra, z0, z1 = "#b7b3a2", -.6, -.3
    o = np.array([a, b])
    r = .76                                   # radio de los doce círculos exteriores
    rc = R - .2 - r                           # y el de sus centros
    largo = 1.85                              # donde acaban los lados rectos de cada pétalo
    ma = largo * math.sin(math.radians(15))

    def polar(rho, ang):
        return o + rho * np.array([math.cos(ang), math.sin(ang)])

    with m.en(0):
        liston(m, f, circulo(a, b, R - .08, 96), .24, -.45, .16, piedra)
        liston(m, f, circulo(a, b, R - .38, 96), .12, z0, -.12, piedra)
        liston(m, f, circulo(a, b, .55, 48), .15, z0, z1 + .08, piedra)
        liston(m, f, cuadrifolio(o, math.pi / 8, .17, .13, 20), .05, z0, z1, piedra)
        liston(m, f, cuadrifolio(o, 3 * math.pi / 8, .17, .13, 20), .05, z0, z1 - .02, piedra)
    with m.en(1):
        cinta(m, f, circulo(a, b, R - .08, 48), .24, -.45, .16, CONC, piedra, cerrado=True)
        cinta(m, f, circulo(a, b, R - .38, 48), .12, z0, -.12, CONC, piedra, cerrado=True)
        cinta(m, f, circulo(a, b, .55, 24), .15, z0, z1 + .08, CONC, piedra, cerrado=True)
    with m.en(0, 1):
        for s in range(8):                                           # ocho piezas alrededor del centro
            g0, g1 = s * math.pi / 4, (s + 1) * math.pi / 4
            gema(m, f, [polar(.1, g0), polar(.47, g0), polar(.47, (g0 + g1) / 2), polar(.47, g1), polar(.1, g1)], -.6, azar)

    for k in range(12):
        t = math.radians(30 * k + 15)
        u = np.array([math.cos(t), math.sin(t)])
        n = np.array([-u[1], u[0]])
        v = math.radians(30 * k)
        w = np.array([math.cos(v), math.sin(v)])
        q = o + u * rc

        def punta(pasos):
            return [o + u * (largo * math.cos(math.radians(15)) + ma * math.sin(g)) - n * ma * math.cos(g) for g in np.linspace(0, math.pi, pasos)]

        with m.en(0):
            liston(m, f, [o + w * .55, o + w * largo], .1, z0, z1, piedra, cerrado=False)
            liston(m, f, punta(21), .11, z0, z1, piedra, cerrado=False)
            liston(m, f, circulo(*q, r, 40), .13, z0, z1 + .04, piedra)
            liston(m, f, cuadrifolio(q, t, .34, .28, 20), .06, z0, z1 - .05, piedra)
            liston(m, f, circulo(*(o + w * (R - .5)), .2, 20), .06, z0, z1 - .03, piedra)
        with m.en(1):
            cinta(m, f, [o + w * .55, o + w * largo], .1, z0, z1, CONC, piedra)
            cinta(m, f, punta(11), .11, z0, z1, CONC, piedra)
            cinta(m, f, circulo(*q, r, 20), .13, z0, z1 + .04, CONC, piedra, cerrado=True)
            cinta(m, f, cuadrifolio(q, t, .34, .28, 6), .085, z0, z1 - .05, CONC, piedra, cerrado=True)
        with m.en(0, 1):
            # pétalo: tres hiladas de piezas que siguen su contorno
            fin = largo * math.cos(math.radians(15)) + ma
            rhos = np.linspace(.64, fin - .08, 8)
            cortes = []
            for i, rho in enumerate(rhos):
                hw = min(rho * math.sin(math.radians(15)), ma)
                if rho > largo * .966:
                    hw = math.sqrt(max(ma * ma - (rho - largo * .966) ** 2, .004))
                hw = max(hw - .07, .03)
                fila = []
                for j, x in enumerate((-1, -.36, .36, 1)):
                    jr = azar.uniform(-.07, .07) if 0 < i < 7 else 0
                    jx = azar.uniform(-.2, .2) if j in (1, 2) else 0
                    fila.append(o + u * (rho + jr) + n * hw * (x + jx))
                cortes.append(fila)
            for i in range(7):
                for j in range(3):
                    gema(m, f, [cortes[i][j], cortes[i + 1][j], cortes[i + 1][j + 1], cortes[i][j + 1]], -.6, azar)
            # círculo: centro, cuatro lóbulos y la corona entre lóbulos y aro
            for i in range(4):
                g = t + i * math.pi / 2
                c_ = q + .34 * np.array([math.cos(g), math.sin(g)])
                gema(m, f, [c_ + .265 * np.array([math.cos(g + x), math.sin(g + x)]) for x in np.linspace(0, 2 * math.pi, 15)[:-1]], -.59, azar)
            gema(m, f, [q + .17 * np.array([math.cos(x), math.sin(x)]) for x in np.linspace(0, 2 * math.pi, 9)[:-1]], -.585, azar)
            for i in range(14):
                g0, g1 = t + i * math.pi / 7, t + (i + 1) * math.pi / 7
                gema(m, f, [q + d * np.array([math.cos(g), math.sin(g)]) for d, g in ((.38, g0), (r - .09, g0), (r - .09, g1), (.38, g1))], -.605, azar)
    with m.en(2):
        # las enjutas se pierden al aligerar el nivel 2 y quedaba un cuadrado hueco: una sola placa de piedra detrás del vidrio
        placa(m, f, [(a - R, b - R), (a + R, b - R), (a + R, b + R), (a - R, b + R)], -.64, CONC, HORM)
        # de lejos, los mismos doce pétalos y doce círculos con sus colores: con un disco liso el rosetón cambiaba al alejarse
        for k in range(12):
            t = math.radians(30 * k + 15)
            v = math.radians(30 * k)
            placa(m, f, [polar(.55, t - .16), polar(1.9, t - .2), polar(2.08, t), polar(1.9, t + .2), polar(.55, t + .16)], -.6, DALLE, GEMAS[k % len(GEMAS)])
            placa(m, f, circulo(*polar(rc, t), r - .1, 8)[:-1], -.59, DALLE, GEMAS[(k + 4) % len(GEMAS)])
            cinta(m, f, [polar(.55, v), polar(largo, v)], .14, z0, z1, CONC, piedra)
        placa(m, f, circulo(a, b, .5, 8)[:-1], -.58, DALLE, GEMAS[6])
        cinta(m, f, circulo(a, b, R * .62, 12), .2, z0, z1, CONC, piedra, cerrado=True)
        cinta(m, f, circulo(a, b, R - .08, 16), .24, -.45, .16, CONC, piedra, cerrado=True)


# ================================================================ portada con las Puertas del Paraíso
def portada(pz, paneles, puerta_px, tam):
    m = pz.este
    SP = -36.9                                   # paño delantero del porche
    t0, t1 = EJE - 5.3, EJE + 5.3
    f = E(SP, t0)
    W = t1 - t0
    c_ = W / 2
    hondo = SP - PUERTA_S                       # 2,8 m
    hueco = Hueco(c_, 93.9, 6.0, 11.6)
    pared(m, f, 0, W, ZB, 105.6, lisos=[hueco])
    # órdenes abocinadas
    ordenes = 5
    for i in range(ordenes):
        w = 5.9 - i * .42
        z = -i * (hondo - .25) / ordenes
        sig = -(i + 1) * (hondo - .25) / ordenes
        yar = 100.9 - i * .12
        q, sube = ojiva(c_, yar, w, .92, 14)
        cont = np.vstack([[c_ - w / 2, 93.9], q, [c_ + w / 2, 93.9]])
        q2 = ojiva(c_, yar - .12, w - .42, .92, 14)[0]
        cont2 = np.vstack([[c_ - (w - .42) / 2, 93.9], q2, [c_ + (w - .42) / 2, 93.9]])
        if i == 0:                                # enjutas entre el hueco recto y el arco
            mitad = len(q) // 2
            for trozo, esq in ((q[:mitad + 1], (c_ - 3.0, 105.5)), (q[mitad:], (c_ + 3.0, 105.5))):
                caras(m, [[f.p(*esq, 0), f.p(*trozo[j], 0), f.p(*trozo[j + 1], 0)] for j in range(len(trozo) - 1)], f.n, CONC, HORM)
            caras(m, [[f.p(c_ - 3.0, 93.9, 0), f.p(c_ - w / 2, 93.9, 0), f.p(c_ - w / 2, yar, 0), f.p(c_ - 3.0, 105.5, 0)],
                      [f.p(c_ + w / 2, 93.9, 0), f.p(c_ + 3.0, 93.9, 0), f.p(c_ + 3.0, 105.5, 0), f.p(c_ + w / 2, yar, 0)]], f.n, CONC, HORM)
        col = HORM2 if i % 2 else HORM
        Q, N, Q2 = [], [], []
        cen = np.array([c_, 98.0])
        for j in range(len(cont) - 1):
            p0, p1 = cont[j], cont[j + 1]
            d = p1 - p0
            nn = np.array([-d[1], d[0]])
            if nn @ (cen - (p0 + p1) / 2) < 0:
                nn = -nn
            Q.append([f.p(*p0, z), f.p(*p1, z), f.p(*p1, sig), f.p(*p0, sig)])
            N.append(f.u * nn[0] + f.k * nn[1])
            Q2.append([f.p(*p0, sig), f.p(*p1, sig), f.p(*cont2[j + 1], sig), f.p(*cont2[j], sig)])
        caras(m, Q, N, CONC, col)
        caras(m, Q2, f.n, CONC, col)
        with m.en(0, 1):
            cinta(m, f, cont, .15, z - .05, z + .1, CONC, HORM2)
    zp = -hondo
    # jambas con columnillas, ménsulas y doseletes
    with m.en(0, 1):
        for lado in (-1, 1):
            for i in range(ordenes):
                x = c_ + lado * (2.95 - i * .21 - .06)
                z = -i * (hondo - .25) / ordenes - .1
                fuste(m, *_st(f, x, z), 93.9, 100.6, .075, CONC, HORM2, 6)
                with m.en(0):
                    piramide(m, *_st(f, x, z), 100.9, 101.5, .13, CONC, HORM2)
                    m.caja(f, x - .13, x + .13, 97.3, 97.55, z - .1, z + .14, CONC, HORM2, sin=())
                    m.caja(f, x - .15, x + .15, 99.6, 100.05, z - .1, z + .16, CONC, HORM2, sin=())
                    piramide(m, *_st(f, x, z), 100.05, 100.5, .14, CONC, HORM2)
    # fondo: dintel, tímpano de arquillos ciegos y puertas
    dw, db, dh = 3.3, 94.15, 5.35
    pared(m, f, c_ - 2.05, c_ + 2.05, 93.9, 106.0, c=zp, lisos=[Hueco(c_, db, dw, dh)], paso=1.0)
    with m.en(0, 1):
        cinta(m, f, [(c_ - dw / 2 - .12, db), (c_ - dw / 2 - .12, db + dh + .12), (c_ + dw / 2 + .12, db + dh + .12), (c_ + dw / 2 + .12, db)], .22, zp - .3, zp + .14, CONC, HORM2)
        cinta(m, f, [(c_ - 1.95, 99.6), (c_ - 1.75, 100.3), (c_, 100.55), (c_ + 1.75, 100.3), (c_ + 1.95, 99.6)], .18, zp, zp + .2, CONC, HORM2)
    with m.en(0):
        for i, d in enumerate((-1.45, -.72, 0, .72, 1.45)):
            alto = (3.0, 3.8, 4.5, 3.8, 3.0)[i]
            y = 100.9
            q = ojiva(c_ + d, y + alto - .9, .6, 1.1, 6)[0]
            cinta(m, f, np.vstack([[c_ + d - .3, y], q, [c_ + d + .3, y]]), .09, zp, zp + .14, CONC, HORM2)
            piramide(m, *_st(f, c_ + d, zp + .12), y - .35, y + .05, .2, CONC, HORM2)
            cinta(m, f, [(c_ + d - .36, y + alto - .55), (c_ + d, y + alto + .35), (c_ + d + .36, y + alto - .55)], .07, zp, zp + .11, CONC, HORM2)
    puertas(m, f, c_, db, dw, dh, zp - .26, paneles, puerta_px, tam)
    # umbral, jambas de la puerta
    caras(m, [[f.p(c_ - dw / 2, db, zp), f.p(c_ - dw / 2, db + dh, zp), f.p(c_ - dw / 2, db + dh, zp - .28), f.p(c_ - dw / 2, db, zp - .28)]], f.u, CONC, HORM2)
    caras(m, [[f.p(c_ + dw / 2, db, zp), f.p(c_ + dw / 2, db + dh, zp), f.p(c_ + dw / 2, db + dh, zp - .28), f.p(c_ + dw / 2, db, zp - .28)]], -f.u, CONC, HORM2)
    caras(m, [[f.p(c_ - dw / 2, db + dh, zp), f.p(c_ + dw / 2, db + dh, zp), f.p(c_ + dw / 2, db + dh, zp - .28), f.p(c_ - dw / 2, db + dh, zp - .28)]], -Z3, CONC, HORM2)
    # costados del porche
    for lado, g in ((0, Su(SC, t0)), (1, No(SP, t1))):
        L = SP - SC
        pared(m, g, 0, L, ZB, 105.6, [dict(a=L / 2 + (-.0 if lado else 0), b=97.0, w=1.4, h=4.6, k=1.05, prof=.35, fondo=CONC, maineles=1, moldura=.12, alfeizar=True)])
        cornisilla(m, g, 0, L, 105.3, vuelo=.2)
    # gablete con su cubierta
    A, B, Cim = (c_ - 3.3, 104.9), (c_ + 3.3, 104.9), (c_, 110.6)
    q = ojiva(c_, 100.9, 5.9, .92, 14)[0]
    alto_arco = q[:, 1].max()
    arriba = q[q[:, 1] > 104.9]
    bloque(m, f, [(c_ - 3.3, 105.5), *[(x, max(y, 105.5)) for x, y in arriba], (c_ + 3.3, 105.5), Cim], -.5, .02, CONC, HORM)
    with m.en(0, 1):
        cinta(m, f, [A, Cim, B], .3, -.55, .3, CONC, HORM2)
    with m.en(0):
        for k in range(1, 9):                                                  # frondas del gablete
            u = k / 9
            for x0, y0, x1, y1 in ((*A, *Cim), (*B, *Cim)):
                x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                piramide(m, *_st(f, x, .2), y + .1, y + .55, .14, CONC, HORM2)
        cinta(m, f, circulo(c_, 107.7, .55, 14), .12, 0, .14, CONC, HORM2, cerrado=True)
        for j in range(4):
            a = math.radians(90 * j)
            cinta(m, f, circulo(c_ + .22 * math.cos(a), 107.7 + .22 * math.sin(a), .2, 8), .05, 0, .1, CONC, HORM2, cerrado=True)
    with m.en(0, 1):
        m.caja(f, c_ - .08, c_ + .08, 110.6, 111.8, -.1, .06, CONC, HORM2, sin=())
        m.caja(f, c_ - .34, c_ + .34, 111.2, 111.36, -.1, .06, CONC, HORM2, sin=())
    for x0, x1 in ((c_ - 3.3, c_), (c_ + 3.3, c_)):
        Q = [f.p(x0, 104.9, -.1), f.p(x1, 110.45, -.1), f.p(x1, 110.45, -(SP - SC)), f.p(x0, 104.9, -(SP - SC))]
        caras(m, Q, Z3, "c_pizarra", "#62676a")
    # pilares de los extremos con sus dos luces y pináculo
    for a in (.55, W - .55):
        contrafuerte(m, f, a, 1.1, [(ZB, 102.0, .55), (102.0, 106.2, .35)])
        with m.en(0):
            for d in (-.23, .23):
                q = ojiva(a + d, 101.2, .3, 1.1, 5)[0]
                placa(m, f, np.vstack([[a + d - .15, 98.6], q, [a + d + .15, 98.6]])[::-1], .565, "c_negro", None)
                cinta(m, f, np.vstack([[a + d - .15, 98.6], q, [a + d + .15, 98.6]]), .07, .55, .66, CONC, HORM2)
        pinaculo(m, *_st(f, a, -.1), 105.8, .8, 4.2)
    for x in (c_ - 3.55, c_ + 3.55):
        pinaculo(m, *_st(f, x, .1), 104.6, .45, 3.0)
    # escalones del portal (de la terraza, 93,2, al umbral, 94,0)
    for i in range(5):
        z1 = 94.02 - i * .164
        caja_st(m, SP - .1 + i * .34, SP + .24 + i * .34, EJE - 3.9 - i * .2, EJE + 3.9 + i * .2, 92.9, z1, "c_granito_claro", "#b4b1a6")
    caja_st(m, PUERTA_S - .4, SP - .1, EJE - 3.0, EJE + 3.0, 93.0, 94.02, "c_granito_claro", "#aaa79d", sin="b")
    for tt in (TS, TN):                                                         # escalones de las puertas laterales
        for i in range(4):
            caja_st(m, SF - .3 + i * .32, SF + .02 + i * .32, tt - 1.7 - i * .15, tt + 1.7 + i * .15, 92.9, 93.9 - i * .17, "c_granito_claro", "#b4b1a6")
    ensuciar(m, cornisas=(105.3, 101.0), base=93.9, semilla=9, fuerza=.8)


def puertas(m, f, c_, b, W, H, z, paneles, puerta_px, tam):
    """Dos hojas con diez relieves: textura de la foto y relieve sacado de su luz."""
    import cv2
    foto = paneles["foto"]
    x0p, y0p, x1p, y1p = puerta_px
    lum = cv2.cvtColor(foto, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    fino = cv2.GaussianBlur(lum, (0, 0), 1.1)
    rel = np.clip((fino - cv2.GaussianBlur(lum, (0, 0), 14)) * 1.6 + .35, 0, 1)
    s_, _ = m.ficha("catedral_puertas").get("lado_m", 1.0), None

    def mundo(px, py, c):
        return f.p(c_ - W / 2 + (px - x0p) / (x1p - x0p) * W, b + (y1p - py) / (y1p - y0p) * H, c)

    def uv(px, py):
        return np.stack([px / tam[0], py / tam[1]], -1)

    def rejilla(px0, py0, px1, py1, nx, ny, alto, zbase):
        X, Y = np.meshgrid(np.linspace(px0, px1, nx + 1), np.linspace(py0, py1, ny + 1))
        h = np.zeros_like(X)
        if alto:
            h = cv2.remap(rel, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR) * alto
            h[0] = h[-1] = 0
            h[:, 0] = h[:, -1] = 0
        V = mundo(X, Y, zbase + h)
        i = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1)
        F = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        V, U = V.reshape(-1, 3), uv(X, Y).reshape(-1, 2)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).sum(0)
        if n @ f.n < 0:
            F = F[:, ::-1]
        m.malla_suelta(V, F, "catedral_puertas", None, suave=50, UV=U)

    with m.en(1, 2):
        rejilla(x0p, y0p, x1p, y1p, 1, 1, 0, z)
    with m.en(0):
        rejilla(x0p, y0p, x1p, y1p, 8, 12, 0, z)
        for px0, py0, px1, py1 in paneles["lista"]:
            rejilla(px0 + 3, py0 + 3, px1 - 3, py1 - 3, 22, 24, .085, z + .012)
            pts = [mundo(px0, py0, z), mundo(px1, py0, z), mundo(px1, py1, z), mundo(px0, py1, z)]
            loc = f.local(np.array(pts))[:, :2]
            cinta(m, f, loc, .055, z, z + .05, "c_bronce", "#39424c", cerrado=True)
        for px in (48, 217, 362, 412, 565, 718):                                 # las cabezas y figuritas de las orlas
            for py in np.arange(75, 1200, 112):
                q = mundo(px, py, z)
                loc = f.local(q)
                cinta(m, f, circulo(loc[0], loc[1], .085, 10), .035, z, z + .05, "c_dorado", "#8a7038")
                placa(m, f, circulo(loc[0], loc[1], .05, 8)[:-1], z + .055, "c_dorado", "#a8894a")
        cinta(m, f, [(c_, b), (c_, b + H)], .07, z, z + .07, "c_bronce", "#343c45")


# ================================================================ naves, crucero, coro y ábside
def cubierta(m, ejes_s, s0, s1, t0, t1, z0, z1, a_lo_largo_de_s=True, color="#646a6e"):
    """Faldones a dos aguas de plomo con sus juntas alzadas."""
    if a_lo_largo_de_s:
        tm = (t0 + t1) / 2
        for tb in (t0, t1):
            caras(m, [P(s0, tb, z0), P(s1, tb, z0), P(s1, tm, z1), P(s0, tm, z1)], Z3, "c_pizarra", color)
        with m.en(0):
            for s in np.arange(s0 + .5, s1, .85):
                for tb in (t0, t1):
                    varillas(m, [P(s, tb, z0 + .03)], [P(s, tm, z1 + .03)], .07, "c_acero", "#595f64")
        with m.en(0, 1):
            m.barras([P(s0, tm, z1 + .06)], [P(s1, tm, z1 + .06)], .28, "c_acero", "#50555a")
    else:
        sm = (s0 + s1) / 2
        for sb in (s0, s1):
            caras(m, [P(sb, t0, z0), P(sb, t1, z0), P(sm, t1, z1), P(sm, t0, z1)], Z3, "c_pizarra", color)
        with m.en(0):
            for t in np.arange(t0 + .5, t1, .85):
                for sb in (s0, s1):
                    varillas(m, [P(sb, t, z0 + .03)], [P(sm, t, z1 + .03)], .07, "c_acero", "#595f64")
        with m.en(0, 1):
            m.barras([P(sm, t0, z1 + .06)], [P(sm, t1, z1 + .06)], .28, "c_acero", "#50555a")


def naves(pz):
    m = pz.cuerpo
    s0 = XE
    cuerpos = [-50.3, -57.6, -64.9, -72.2, -79.5, -86.8, XE]
    for lado, t_lat, t_alto in (("sur", AS, NS), ("norte", AN, NN)):
        sur = lado == "sur"
        f = Su(s0, t_lat) if sur else No(ST, t_lat)
        L = (ST - MT) - s0
        g = Su(s0, t_alto) if sur else No(ST - MT, t_alto)
        a_de = (lambda s: s - s0) if sur else (lambda s: (ST - MT) - s)
        if not sur:
            f = No(ST - MT, t_lat)
        bajos, altos = [], []
        for i in range(len(cuerpos) - 1):
            s = (cuerpos[i] + cuerpos[i + 1]) / 2
            capilla = sur and i < 4                               # tramo este del costado sur: capilla de Gracia
            bajos.append(dict(a=a_de(s), b=99.6 if capilla else 100.6, w=4.0 if capilla else 3.5, h=11.4 if capilla else 9.8, k=.9, prof=.55, maineles=2 if capilla else 1, rosa=True, travesanos=4,
                              guardapolvo=True, moldura=.2))
            altos.append(dict(a=a_de(s), b=114.9, w=3.0, h=6.0, k=.95, prof=.45, maineles=1, rosa=True, travesanos=2, moldura=.16))
        pared(m, f, 0, L, ZB, ZLAT, bajos)
        pared(m, g, 0, L, 112.6, 121.9, altos)
        cornisilla(m, f, 0, L, 99.0, vuelo=.2, alto=.45)
        cornisilla(m, f, 0, L, ZLAT - .45, vuelo=.3, alto=.55)
        calado(m, f, 0, L, ZLAT + .1, ZLAT + 1.45, .1, paso=.95, grueso=.26)
        canecillos(m, g, 0, L, 121.55, 1.0)
        perfil_a(m, g, 0, L, [(0, 121.75), (.45, 122.0), (.45, 122.4), (0, 122.5)], CONC, HORM2)
        # azotea de la nave lateral
        poligono_h(m, [(s0, t_lat), (ST - MT, t_lat), (ST - MT, t_alto), (s0, t_alto)], ZLAT + .25, "c_cubierta", "#63666a")
        for s in cuerpos[1:-1]:
            contrafuerte(m, f, a_de(s), 1.15, [(ZB, 100.5, 1.55), (100.5, 108.0, 1.15), (108.0, ZLAT, .75)])
            pinaculo(m, s, t_lat + (-.45 if sur else .45), ZLAT - .1, .8, 3.6)
            contrafuerte(m, g, a_de(s), .7, [(112.6, 118.0, .65), (118.0, 122.0, .4)])
            with m.en(0, 1):
                pinaculo(m, s, t_alto + (-.15 if sur else .15), 122.4, .42, 1.8)
            with m.en(0):                                          # bajante de plomo y su cazoleta
                x = a_de(s) + .8
                m.bajante(f, x, 93.0, ZLAT - .5, color="#4b4e50", d=.12)
    # costados entre las torres y la primera nave
    cubierta(m, None, XE, SC - .6, NS - .25, NN + .25, ALERO, CUMBRE)
    ensuciar(m, cornisas=(ZLAT - .4, ZLAT + 1.4, 121.8, 99.0, 99.6, 100.6), base=93.0, semilla=21)


def hastial_crucero(m, t, sur):
    f = Su(XO, t) if sur else No(XE, t)
    L = XE - XO
    c_ = L / 2
    pared(m, f, 0, L, ZB, 110.6, [dict(a=c_ + d, b=99.4, w=2.0, h=9.0, k=1.1, prof=.5, maineles=1, travesanos=4, guardapolvo=True) for d in (-3.2, 0, 3.2)])
    pared(m, f, 0, L, 110.6, ALERO + .6, [dict(a=c_, b=111.4, w=8.4, h=10.9, k=.85, prof=.6, maineles=3, rosa=True, travesanos=3, guardapolvo=True, moldura=.26)])
    cornisilla(m, f, 0, L, 98.6, vuelo=.22, alto=.45)
    cornisilla(m, f, 0, L, 110.3, vuelo=.22)
    cornisilla(m, f, 0, L, ALERO + .4, vuelo=.3, alto=.5)
    A, B, Cim = (.8, ALERO + .8), (L - .8, ALERO + .8), (c_, CUMBRE + .9)
    bloque(m, f, [A, B, Cim], -.55, 0, CONC, HORM)
    with m.en(0, 1):
        cinta(m, f, [A, Cim, B], .34, -.6, .2, CONC, HORM2)
        cinta(m, f, circulo(c_, ALERO + 4.0, 1.25, 18), .22, 0, .16, CONC, HORM2, cerrado=True)
    placa(m, f, circulo(c_, ALERO + 4.0, 1.2, 16)[:-1], .03, VIDRIO, None)
    with m.en(0):
        for j in range(4):
            a = math.radians(45 + 90 * j)
            cinta(m, f, circulo(c_ + .52 * math.cos(a), ALERO + 4.0 + .52 * math.sin(a), .48, 10), .09, .02, .12, CONC, HORM2, cerrado=True)
    pinaculo(m, *_st(f, c_, -.2), CUMBRE + .7, .4, 1.6)
    for a in (.8, L - .8):                                        # torrecillas de las esquinas
        s_, t_ = _st(f, a, -.3)
        for z0, z1, r in ((ZB, 111.0, 1.3), (111.0, 123.0, 1.18), (123.0, 126.2, 1.02)):
            fuste(m, s_, t_, z0, z1, r, CONC, HORM, 8)
            fuste(m, s_, t_, z1 - .2, z1 + .08, r + .14, CONC, HORM2, 8, tapa=True)
        piramide(m, s_, t_, 126.2, 129.6, 1.02, CONC, HORM2, 8, 22.5)
        with m.en(0):
            for i in range(8):
                g = math.radians(i * 45)
                placa_s, placa_t = s_ + .96 * math.cos(g), t_ + .96 * math.sin(g)
                caja_st(m, placa_s - .09, placa_s + .09, placa_t - .09, placa_t + .09, 123.8, 125.5, "c_negro", None)
                pinaculo(m, s_ + 1.1 * math.cos(g + .39), t_ + 1.1 * math.sin(g + .39), 125.6, .2, 1.5)
    for a in (L * .3, L * .7):
        contrafuerte(m, f, a, .9, [(ZB, 104.0, 1.0), (104.0, 110.4, .65)])


def crucero(pz):
    m = pz.cuerpo
    for sur in (True, False):
        t_h, t_nave, t_lat = (XS, NS, AS) if sur else (XN, NN, AN)
        hastial_crucero(m, t_h, sur)
        L = abs(t_lat - t_h)
        for s, este in ((XE, True), (XO, False)):
            f = E(s, min(t_h, t_lat)) if este else O(s, max(t_h, t_lat))
            pared(m, f, 0, L, ZB, 112.0, [dict(a=L / 2, b=100.2, w=2.1, h=8.6, k=1.1, prof=.5, maineles=0, travesanos=5, guardapolvo=True)])
            pared(m, f, 0, L, 112.0, 121.9, [dict(a=L / 2 + d, b=115.2, w=1.35, h=5.2, k=1.1, prof=.45, travesanos=3) for d in (-1.7, 1.7)])
            with m.en(0, 1):
                cinta(m, f, np.vstack([[L / 2 - 2.9, 99.4], ojiva(L / 2, 106.4, 5.8, .9, 10)[0], [L / 2 + 2.9, 99.4]]), .26, 0, .2, CONC, HORM2)
            cornisilla(m, f, 0, L, 112.0, vuelo=.22)
            canecillos(m, f, 0, L, 121.55)
            perfil_a(m, f, 0, L, [(0, 121.75), (.45, 122.0), (.45, 122.4), (0, 122.5)], CONC, HORM2)
            # tramo alto sobre las naves laterales
            g = E(s, min(t_lat, t_nave)) if este else O(s, max(t_lat, t_nave))
            Lg = abs(t_nave - t_lat)
            pared(m, g, 0, Lg, ZLAT + .2 if este else 112.0, ALERO + .2)
        # piñón lateral del crucero sobre la nave
    cubierta(m, None, XO - .3, XE + .3, XS + .3, XN - .3, ALERO + .3, CUMBRE, a_lo_largo_de_s=False)
    for t, n in ((XS + .3, -T3), (XN - .3, T3)):
        caras(m, [P(XO - .3, t, ALERO + .3), P(XE + .3, t, ALERO + .3), P((XO + XE) / 2, t, CUMBRE)], n, CONC, HORM3)
    ensuciar(m, cornisas=(122.4, 112.0, 110.3, 98.6, 99.4), base=93.0, semilla=31)


def coro(pz):
    m = pz.cuerpo
    s0, s1 = -123.0, XO
    for t_lat, t_alto, sur in ((AS, NS, True), (AN, NN, False)):
        L = s1 - s0
        f = Su(s0, t_lat) if sur else No(s1, t_lat)
        g = Su(s0, t_alto) if sur else No(s1, t_alto)
        xs = (L * .27, L * .73)
        pared(m, f, 0, L, ZB, ZLAT, [dict(a=x, b=100.6, w=3.5, h=9.8, k=.9, prof=.55, maineles=1, rosa=True, travesanos=4) for x in xs])
        pared(m, g, 0, L, 112.6, 121.9, [dict(a=x, b=114.9, w=3.0, h=6.0, k=.95, prof=.45, maineles=1, rosa=True) for x in xs])
        cornisilla(m, f, 0, L, ZLAT - .45, vuelo=.3, alto=.55)
        calado(m, f, 0, L, ZLAT + .1, ZLAT + 1.45, .1, paso=.7, grueso=.26)
        canecillos(m, g, 0, L, 121.55, 1.0)
        perfil_a(m, g, 0, L, [(0, 121.75), (.45, 122.0), (.45, 122.4), (0, 122.5)], CONC, HORM2)
        poligono_h(m, [(s0, t_lat), (s1, t_lat), (s1, t_alto), (s0, t_alto)], ZLAT + .25, "c_cubierta", "#63666a")
        for a in (0.4, L * .5, L - .4):
            contrafuerte(m, f, a, 1.1, [(ZB, 100.5, 1.5), (100.5, 108.0, 1.1), (108.0, ZLAT, .7)])
            s_ = s0 + a if sur else s1 - a
            pinaculo(m, s_, t_lat + (-.4 if sur else .4), ZLAT - .1, .75, 3.4)
    cubierta(m, None, s0, XO + .3, NS - .25, NN + .25, ALERO, CUMBRE)
    # ábside poligonal
    r = (NN - NS) / 2
    ang = np.radians([90, 126, 162, 198, 234, 270])
    for rad, z0, z1, alto in ((r, 112.6, 121.9, True), (AN - EJE, ZB, ZLAT, False)):
        pts = [(s0 + rad * math.cos(a) * (1 if alto else .82), EJE + rad * math.sin(a)) for a in ang]
        for p, q in zip(pts[:-1], pts[1:]):
            f = Marco.entre(XY(*p), XY(*q), 0)
            if f.n @ (P(*p, 0) - P(s0, EJE, 0)) < 0:
                f = Marco.entre(XY(*q), XY(*p), 0)
            L = math.dist(p, q)
            v = dict(a=L / 2, b=114.9 if alto else 100.6, w=min(L - 1.6, 2.8 if alto else 3.2), h=6.0 if alto else 9.8, k=.95, prof=.45, maineles=1, rosa=True)
            pared(m, f, 0, L, z0, z1, [v])
            cornisilla(m, f, 0, L, z1 - .3, vuelo=.3, alto=.55)
        for p in pts:
            pinaculo(m, *p, z1 - .2, .6, 2.8)
            d = np.array(p) - (s0, EJE)
            d /= np.linalg.norm(d)
            fuste(m, p[0] + d[0] * .2, p[1] + d[1] * .2, z0, z1, .55 if not alto else .4, CONC, HORM, 6)
        if alto:
            for p, q in zip(pts[:-1], pts[1:]):
                caras(m, [P(*p, ALERO), P(*q, ALERO), P(s0, EJE, CUMBRE)], Z3 + (P(*p, 0) - P(s0, EJE, 0)) * .1, "c_pizarra", "#646a6e")
        else:
            poligono_h(m, [(s0, EJE - (AN - EJE))] + pts[::-1] + [(s0, EJE + (AN - EJE))], ZLAT + .25, "c_cubierta", "#63666a")
    # sacristía y dependencias del ángulo noroeste (huella oficial), sin foto: volumen sobrio
    for a0_, a1_, b0_, b1_, z1 in ((-124.0, -95.0, AN, 60.0, 106.0), (-135.0, -126.0, 55.0, 68.4, 106.0)):
        caja_st(m, a0_, a1_, b0_, b1_, ZB, z1, CONC, HORM3, sin="b")
        caja_st(m, a0_ - .15, a1_ + .15, b0_ - .15, b1_ + .15, z1, z1 + .4, CONC, HORM2, sin="b")
    ensuciar(m, cornisas=(ZLAT, 121.8, 106.0), base=100.0, semilla=41)


def aguja(pz):
    m = pz.cuerpo
    s, t = (XO + XE) / 2 + .6, EJE
    osc, osc2 = "#41464a", "#515759"

    def anillo(z, r, alto=.35):
        fuste(m, s, t, z, z + alto, r, "c_acero", osc2, 8, tapa=True)

    fuste(m, s, t, 130.6, 133.2, 2.35, "c_acero", osc, 8)
    anillo(133.0, 2.6)
    for z0, z1, r in ((133.3, 142.0, 1.9), (142.3, 148.2, 1.35)):
        for i in range(8):
            a = math.radians(22.5 + 45 * i)
            ds, dt = math.cos(a) * r, math.sin(a) * r
            fuste(m, s + ds, t + dt, z0, z1, .17, "c_acero", osc, 4)
            with m.en(0, 1):
                piramide(m, s + ds * 1.12, t + dt * 1.12, z1 - .2, z1 + 2.2, .24, "c_acero", osc2)
            with m.en(0):
                b = math.radians(22.5 + 45 * (i + 1))
                p0, p1 = P(s + ds, t + dt, z1 - 1.3), P(s + math.cos(b) * r, t + math.sin(b) * r, z1 - 1.3)
                alto = (p0 + p1) / 2 + Z3 * 1.6
                m.barras([p0, p1, p0 - Z3 * (z1 - z0 - 2.6)], [alto, alto, p1 - Z3 * (z1 - z0 - 2.6)], .1, "c_acero", osc)
        fuste(m, s, t, z0, z1 - .5, r * .42, "c_acero", "#33383b", 8)
        anillo(z1, r * 1.12, .3)
    piramide(m, s, t, 148.4, 165.2, 1.25, "c_acero", osc, 8, 22.5, r1=.09)
    with m.en(0):
        for z in np.arange(150.5, 163.5, 1.6):
            r = 1.25 * (165.2 - z) / 16.8 + .08
            for i in range(8):
                a = math.radians(22.5 + 45 * i)
                piramide(m, s + math.cos(a) * r, t + math.sin(a) * r, z, z + .45, .11, "c_acero", osc2)
    with m.en(0, 1):
        m.torno(P(s, t, 165.1), [(.09, 0), (.28, .2), (.28, .35), (.08, .55)], "c_dorado", n=10)
    m.barras([P(s, t, 165.5)], [P(s, t, 168.4)], .13, "c_dorado")
    m.barras([P(s, t - .75, 167.5)], [P(s, t + .75, 167.5)], .12, "c_dorado")
    with m.en(0):
        for p in (P(s, t - .8, 167.5), P(s, t + .8, 167.5), P(s, t, 168.45)):
            m.torno(p - Z3 * .13, [(.02, 0), (.13, .13), (.02, .26)], "c_dorado", n=8)


def construir(pz, paneles, puerta_px, tam):
    pz.este = pz.malla("catedral_fachada_este")
    pz.cuerpo = pz.malla("catedral_cuerpo")
    torre(pz, TS, False)
    torre(pz, TN, True)
    fachada_central(pz)
    portada(pz, paneles, puerta_px, tam)
    naves(pz)
    crucero(pz)
    coro(pz)
    aguja(pz)
