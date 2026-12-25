"""University Club, 800 Powell (1908-1909, Bliss & Faville). Cotas absolutas."""
from comunes import *  # noqa: F403

LADR, LADR2, ORO, TERRA, MAD = "#7a3b34", "#6c332e", "#b98f55", "#b07a52", "#8a6a45"
Z_IMPOSTA, Z_B1, Z_B2, ALTO_V, Z_COR = 77.75, 78.55, 83.15, 3.05, 88.4


def arquivolta(m, c, h, ancho=.34):
    """Dos roscas de ladrillo resaltado alrededor del medio punto."""
    for nivel, n in ((0, 14), (1, 6)):
        with m.en(nivel):
            q = h.arco(n)[::-1]
            cam = c.f.p(q[:, 0], q[:, 1], 0)
            m.barrido(cam, c.f.n, [(ancho, 0), (ancho, .06), (ancho * .55, .035), (0, .03), (0, 0)], "c_ladrillo_klinker", "#8a453a", marco=c.f)
    with m.en(0):
        for s in (-1, 1):
            a = h.a + s * (h.w / 2 + ancho * .5)
            m.caja(c.f, a - ancho / 2, a + ancho / 2, h.b + h.h - h.flecha - .12, h.b + h.h - h.flecha + .06, 0, .08, "c_terracota", TERRA, bisel=.02)


def rombo(m, c, a, z, r=.24):
    with m.en(0, 1):
        q = c.f.p([a, a + r, a, a - r], [z - r, z, z + r, z], .02)
        pico = c.f.p(a, z, .07)
        m.tri([[q[k], q[(k + 1) % 4], pico] for k in range(4)], "c_terracota", "#7f8f88", marco=c.f)


def aguila(m, c, a, z):
    """Emblema de terracota con águila sobre la entrada (visto en foto moderna; el relieve, simplificado)."""
    f = c.f
    with m.en(0, 1):
        def placa(q, sale, color):
            q = np.asarray(q, float)
            T = triangular(q)
            V = f.p(a + q[:, 0], z + q[:, 1], sale)
            x = V[T]
            n = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
            x = np.where((n @ f.n < 0)[:, None, None], x[:, ::-1], x)
            m.tri(x, "c_terracota", color, marco=f)
            m.barras(V, np.roll(V, -1, 0), .06, "c_terracota", color)
        placa([(-.42, -.55), (0, -.8), (.42, -.55), (.46, .1), (-.46, .1)], .10, "#c49a62")
        for s in (-1, 1):
            placa([(s * .1, .15), (s * .55, .1), (s * 1.0, .62), (s * .8, .55), (s * .85, .85), (s * .58, .62), (s * .5, .95), (s * .1, .55)], .12, "#b98f55")
        placa([(-.14, .1), (.14, .1), (.18, .7), (0, .95), (-.18, .7)], .18, "#c49a62")
        m.caja(f, a - .6, a + .6, z - .98, z - .82, 0, .16, "c_terracota", TERRA, bisel=.02)


def loggia(m, c, huecos):
    """Cuerpo central de California: huecos rectos, imposta de piedra sobre los de arriba y balcón corrido a sus pies."""
    f, k = c.f, c.L / 19.6
    for h in huecos:
        vent(m, f, h, "guillotina", color="#4a3a2e", paneles=(3, 2) if h.w > 2 else (2, 2))
        with m.en(0, 1):
            m.dintel(f, h, .2, "c_terracota", TERRA, orejas=.08, clave=.0)
            m.alfeizar(f, h, "c_terracota", TERRA, vuelo=.08, alto=.12)
    a0, a1 = 5.1 * k, 14.5 * k
    m.moldura(f, a0, a1, 86.08, CORDON, .2, .26, "c_terracota", "#a89878")
    with m.en(0, 1):
        for x in (5.35, 7.55, 8.2, 11.4, 12.05, 14.25):
            m.caja(f, x * k - .12, x * k + .12, 85.82, 86.08, 0, .12, "c_terracota", "#a89878", sin=("atras",))
    # balcón: losa, ménsulas y barandilla de hierro
    m.caja(f, a0, a1, Z_B2 - .25, Z_B2 - .05, 0, .8, "c_terracota", "#a89878", sin=("atras",))
    with m.en(0, 1):
        for x in (5.5, 7.7, 9.8, 11.9, 14.1):
            m.caja(f, x * k - .11, x * k + .11, Z_B2 - .6, Z_B2 - .25, 0, .55, "c_terracota", TERRA, sin=("atras",), bisel=.04)
    with m.en(0):
        m.verja(f, a0 + .05, a1 - .05, Z_B2 - .05, .85, .2, .02, color="#24221f", c=.74, puntas=False)
    with m.en(1):
        m.caja(f, a0, a1, Z_B2 + .72, Z_B2 + .8, .7, .76, "c_hierro", "#24221f", sin=())


def balcon_powell(m, c, a):
    """Balcón de piedra labrada sobre ménsulas encima de la entrada (fotograma de The Streets of San Francisco, 1975)."""
    f, P = c.f, "#b9a184"
    m.caja(f, a - 2.7, a + 2.7, 77.75, 78.05, 0, 1.0, "c_terracota", P, sin=("atras",), bisel=.04)
    with m.en(0, 1):
        for d in (-2.1, -1.25, 1.25, 2.1):
            m.caja(f, a + d - .15, a + d + .15, 77.0, 77.75, 0, .5, "c_terracota", P, sin=("atras",), bisel=.08)
            m.caja(f, a + d - .15, a + d + .15, 77.45, 77.75, .5, .85, "c_terracota", P, sin=("atras",), bisel=.06)
        m.caja(f, a - 2.75, a + 2.75, 78.9, 79.08, .72, 1.02, "c_terracota", P, sin=(), bisel=.03)
        for d in (-2.62, -.9, .9, 2.62):
            m.caja(f, a + d - .13, a + d + .13, 78.05, 78.9, .74, 1.0, "c_terracota", P, sin=("arriba", "abajo"))
    with m.en(0):
        for d in np.arange(-2.35, 2.4, .26):
            if min(abs(d - x) for x in (-.9, .9)) > .2:
                m.torno(f.p(a + d, 78.05, .87), [(.05, 0), (.09, .25), (.04, .6), (.07, .85)], "c_terracota", P, 5, marco=f)
    with m.en(1, 2):
        m.plano(f, a - 2.6, a + 2.6, 78.05, 78.9, .86, "c_terracota", "#8f7c64")


def construir(pz):
    m = pz.malla("university_club")
    cs = caras("0004352")
    for c in cs:
        principal = c.lado in "SWE" and c.L > 10
        if c.L < 3:
            lienzo(m, c, Z_COR + .5, "c_ladrillo_klinker", LADR)
            continue
        n = {"W": 9, "S": 5, "E": 9, "N": 4}[c.lado]
        margen = 2.3 if c.lado in "SW" else 2.2
        ejes = reparto(c.L, n, margen if c.L > 12 else 2.0)
        alta = [Hueco(a, Z_B2, 1.42, ALTO_V, flecha=.71, prof=.28) for a in ejes]
        baja = [Hueco(a, Z_B1, 1.42, ALTO_V, flecha=.71, prof=.28) for a in ejes]
        # planta baja: ventanas rectas, semisótano donde la cuesta lo deja
        pb, sot = [], []
        entrada = None
        # California (sfmemory sfm005-01299, 1974): dos arcos a cada lado y, en el centro, tres huecos rectos con balcón
        galeria = []
        if c.lado == "S" and c.L > 10:
            k = c.L / 19.6
            arcos = [x * k for x in (1.45, 3.35, 16.25, 18.15)]
            rectos = [(x * k, w) for x, w in ((6.4, 1.15), (9.8, 2.3), (13.2, 1.15))]
            alta = [Hueco(a, Z_B2, 1.42, ALTO_V, flecha=.71, prof=.28) for a in arcos]
            baja = [Hueco(a, Z_B1, 1.42, ALTO_V, flecha=.71, prof=.28) for a in arcos]
            galeria = [Hueco(a, z, w, h_, prof=.32) for a, w in rectos for z, h_ in ((Z_B2 + .05, 2.55), (Z_B1 + .15, 2.6))]
            ejes = sorted(arcos + [a for a, _ in rectos])
        for i, a in enumerate(ejes):
            g = c.suelo_en(a)
            if c.lado == "W" and i == 4:
                entrada = Hueco(a, g - .05, 2.5, 4.0, flecha=1.25, prof=.9)
                continue
            z0 = max(74.3, g + 1.0)
            if 76.9 - z0 > .9:
                pb.append(Hueco(a, z0, 1.35, 76.9 - z0, prof=.3))
            if c.suelo_en(a - .7) < 71.3 and z0 - g > 2.6:
                sot.append(Hueco(a, c.suelo_en(a - .7) + .75, 1.15, 1.1, prof=.3))
        H = alta + baja + galeria + pb + sot + ([entrada] if entrada else [])
        # cortes a los lados de cada moldura: si no, la oclusión de sus vértices ennegrece los machones enteros
        lienzo(m, c, Z_COR + .6, "c_ladrillo_klinker", LADR, H, cortes=(77.25, 78.4, 82.35, 83.35, 86.45, 87.1))
        for h in alta + baja:
            if principal:
                vent(m, c.f, h, "guillotina", color="#4a3a2e", paneles=(2, 2))
                arquivolta(m, c, h)
            else:
                vent(m, c.f, h, "guillotina", color="#4a3a2e")
            with m.en(0):
                m.alfeizar(c.f, h, "c_terracota", TERRA, vuelo=.1, alto=.14)
            if m.azar.random() < .45:
                chorreton(m, c.f, h.a, h.w, h.b - .14, .8, "c_ladrillo_klinker", LADR, .2)
        if galeria:
            loggia(m, c, galeria)
        for h in pb + sot:
            vent(m, c.f, h, "guillotina" if h.h > 1.5 else "fija", color="#3e3026", paneles=(2, 1))
            with m.en(0, 1):
                m.dintel(c.f, h, .3, "c_terracota", TERRA, orejas=.14, clave=.22)
                m.alfeizar(c.f, h, "c_piedra", "#a09382", vuelo=.1)
            if principal:
                with m.en(0):
                    m.verja(c.f, h.a - h.w / 2 + .03, h.a + h.w / 2 - .03, h.b + .04, min(h.h - .1, 1.2), .2, .018, color="#24221f", c=-.08, puntas=False)
        # almohadillado de la planta baja: hiladas rehundidas de ladrillo
        if principal:
            z0 = min(c.suelos()) - .2
            n_h = int((Z_IMPOSTA - z0) / .42)
            with m.en(0, 1):
                for k in range(n_h):
                    y1 = Z_IMPOSTA - .06 - k * .42
                    y0 = y1 - .34
                    tramos = [(0.0, c.L)]
                    for h in H:
                        if h.b - .1 < y1 and h.b + h.h + .35 > y0:
                            cx = (h.a - h.w / 2 - .06, h.a + h.w / 2 + .06)
                            tramos = [t for p, q in tramos for t in ((p, min(q, cx[0])), (max(p, cx[1]), q)) if t[1] - t[0] > .08]
                    for p, q in tramos:
                        if y1 > min(c.suelo_en(p, .05), c.suelo_en(q, .05)) - .05:
                            m.caja(c.f, p, q, y0, y1, 0, .045, "c_ladrillo_klinker", varia(LADR2, .05, m.azar), bisel=.014)
        # impostas, hilada de repisas, friso y alero
        v = (.0, .0)
        m.moldura(c.f, -.3 if principal else 0, c.L + (.3 if principal else 0), Z_IMPOSTA, IMPOSTA, .34, .5, "c_terracota", TERRA)
        with m.en(0, 1):
            m.moldura(c.f, 0, c.L, Z_B2 - .42, CORDON, .14, .2, "c_terracota", "#9a6a48")
            m.moldura(c.f, -.08, c.L + .08, 86.75, CORDON, .1, .12, "c_ladrillo_crema", ORO)
            m.moldura(c.f, -.1, c.L + .1, 87.45, IMPOSTA, .18, .28, "c_terracota", TERRA)
        m.caja(c.f, -.02, c.L + .02, 87.73, Z_COR, 0, .06, "c_ladrillo_klinker", "#5f2d28", sin=("atras",))
        if principal:
            with m.en(0):
                m.dentellones(c.f, 0, c.L, 87.8, .13, .26, .2, "c_terracota", "#c29a72", c=.06, hueco=1.2)
            with m.en(0):
                m.mensulas(c.f, -.1, c.L + .1, Z_COR + .12, .72, 1.0, .55, "c_madera", MAD, ancho=.17)
        m.cornisa(c.f, -1.25 if c.lado in "SN" else 0, c.L + (1.25 if c.lado in "SN" else 0), Z_COR + .08, CORNISA, 1.3, .95, "c_pintura_vieja", "#977449")
        # sofito de tablas bajo el alero
        m.cuad([c.f.p([0, c.L, c.L, 0], [Z_COR + .1] * 4, [0, 0, 1.0, 1.0])], "c_madera", "#6e5238", marco=c.f)
        # rombos de cerámica entre los arcos
        if principal:
            for a0, a1 in [(a0, a1) for a0, a1 in zip(ejes[:-1], ejes[1:]) if not galeria or a1 - a0 < 2.2 * c.L / 19.6]:
                rombo(m, c, (a0 + a1) / 2, 86.2)
                rombo(m, c, (a0 + a1) / 2, 81.55, .17)
        # esquinas en el mismo ladrillo: en sfm005-01298 y 01299 (1974) no hay cadenas doradas
        if principal:
            for a, lado in ((0.0, 1), (c.L, -1)):
                with m.en(0, 1):
                    z = Z_IMPOSTA + .5
                    k = 0
                    while z < 87.35:
                        l = .78 if k % 2 else .52
                        m.caja(c.f, *sorted((a - lado * .04, a + lado * l)), z, z + .38, 0, .045, "c_ladrillo_klinker", varia("#84403a", .05, m.azar), bisel=.012)
                        z += .42
                        k += 1
            # zócalo rojo (sfmemory, octubre de 1974)
            zocalo(m, c, "c_pintura_vieja", "#93352d", 1.35, .11)
            suciedad(m, c, 1.8, .3)
        if entrada:
            h = entrada
            m.puerta(c.f, h, 2, "#33231a", "c_madera", montante=0.0, color_marco="#2c1f17")
            m.recercado(c.f, h, .42, .16, ARQUITRABE, "c_terracota", TERRA)
            for s in (-1, 1):
                a = h.a + s * 1.95
                g = c.suelo_en(a)
                m.pilastra(c.f, a - .28, a + .28, g - .05, 76.9, .2, "c_terracota", TERRA)
            m.cornisa(c.f, h.a - 2.4, h.a + 2.4, 76.85, CORNISA, .55, .55, "c_terracota", TERRA)
            m.escalones(c.f, h.a - 1.6, h.a + 1.6, c.suelo_en(h.a) - .45, h.b + .1, .32, "c_granito", "#8a857c")
            aguila(m, c, h.a, 82.45)                         # sobre el balcón, entre las dos plantas de arcos (1975)
            balcon_powell(m, c, h.a)
            for s in (-1, 1):
                with m.en(0):
                    p = c.f.p(h.a + s * 1.95, h.b + 2.6, .2)
                    m.barras([p], [p + c.f.n * .3], .04, "c_bronce", "#4a3a20")
                    m.torno(p + c.f.n * .3 - c.f.k * .45, [(.02, 0), (.1, .08), (.14, .38), (.17, .42), (.02, .55)], "c_bronce", "#5a4828", 8)
        # bajante y contadores en el callejón
        if c.lado == "E":
            for a in (1.1, c.L * .55):
                m.bajante(c.f, a, c.suelo_en(a), Z_COR - .6, color="#4a3a34")
            contador(m, c, 3.6)

    # cubierta y chimeneas (grupos de tres)
    azotea(m, huella("0004352"), Z_COR + .55, "#5d554c")
    for s0, t0, ds, dt in ((317.2, 17.5, .85, 0), (303.6, 45.0, 0, .85), (318.0, 40.0, 0, .85), (306.0, 15.6, .85, 0)):
        for k in range(3):
            chimenea(m, s0 + ds * k, t0 + dt * k, Z_COR + .55, 1.85 + (.12 if k == 1 else 0))
    bloque(m, 307.0, 312.5, 28.0, 34.0, Z_COR + .55, 90.7, "c_estuco_viejo", "#8f877a")
    for s, t in ((310, 22), (314, 45), (305, 25)):
        tubo(m, s, t, Z_COR + .55, .8)
