"""El edificio de 1907 (Reid Brothers; Julia Morgan): cuatro fachadas, pórtico de Mason, cubierta y ático."""
from comun import *  # noqa: F403

# Contorno en (s, t), antihorario visto desde arriba (huella oficial 201006.0000210, sin el pórtico)
CONTORNO = [(170, 13.5), (187.9, 13.6), (187.9, 15), (219.1, 15), (219.2, 13.3), (237.6, 13.3), (238.2, 64), (238.2, 100.3), (219.1, 100.3), (219, 98.4),
            (188.5, 97.7), (188.5, 99.6), (170.1, 99.3), (170.2, 80.8), (172.2, 80.6), (172.3, 67.6), (170, 67.5), (170, 45.7), (172.6, 45.7), (172.5, 31.7), (170, 31.5)]

B2, B3, B4, B5, B6 = 9.72, 13.75, 17.35, 20.7, 24.0     # bases de las ventanas sobre Z0


def paño(m, s0, t0, s1, t1, clase, vanos, arcos=True, z_min=None, estrechas=(), lejos=False):
    """clase: pabellon (pilastras y edículos) | centro (lisa) | columnas (centro de Mason) | resto (sin almohadillado)."""
    f, L = fac(s0, t0, s1, t1)
    rng = m.azar
    p = L / len(vanos) if not isinstance(vanos[0], tuple) else None
    ejes = [p * (i + .5) for i in range(len(vanos))] if p else [v[0] for v in vanos]
    anchos = [1.0 if i in estrechas else 1.55 for i in range(len(ejes))]
    # ventanas estrechas entre vanos
    g = [(a, w) for a, w in zip(ejes, anchos)]
    huecos = []
    for a, w in g:
        ww = min(w, L / len(g) - .7)
        huecos += [(Hueco(a, B2, ww, 2.0, prof=.28), 2)]
        huecos += [(Hueco(a, b, ww, 2.15, prof=.28), k) for k, b in ((3, B3), (4, B4), (5, B5), (6, B6))]
    hw = [h for h, _ in huecos]

    # ---- granito
    arc = []
    z_ini = min(-1.5, (z_min if z_min is not None else Z0) - Z0)
    if arcos:
        arc = [Hueco(a, ALFEIZAR, ARCO_W, CORONA - ALFEIZAR, flecha=ARCO_W / 2, prof=.62) for a in ejes]
    m.muro(f, 0, L, (ALFEIZAR - .1 if arcos and t0 < 16 and t1 < 16 else z_ini) if z_min is None else 0.0, IMP0 + .05, arc, "c_granito_claro", GRANITO)
    if arcos:
        almohadillado(m, f, L, arc, ("inglete", "inglete") if clase == "pabellon" else ("recta", "recta"))
        for h in arc:
            ventanal(m, f, h)
        m.caja(f, 0, L, ALFEIZAR - .42, ALFEIZAR - .02, 0, .42, "c_granito_claro", "#99958d", bisel=.05)
    else:
        with m.en(0):
            m.sillares(f, 0, L, 1.0, IMP0 - .05, .75, 200, "c_granito_claro", GRANITO, saliente=.1, junta=.09, bisel=.035)
    m.moldura(f, 0, L, IMP0, CORDON if not arcos else IMPOSTA, .6, IMP1 - IMP0, "c_granito_claro", "#b0ada5")

    # ---- terracota
    cortes = []
    if clase == "pabellon":
        for i in range(len(g) + 1):
            x = min(max(L / len(g) * i, .62), L - .62)
            cortes += [x - .72, x - .55, x + .55, x + .72]
    with m.en(0, 1):
        m.muro(f, 0, L, IMP1 - .02, 29.2, hw, "c_terracota", TERRA, cortes_a=cortes, cortes_b=(13.45, 14.1, 14.7, 26.3, 26.9, 28.2))
    with m.en(2):
        m.muro(f, 0, L, IMP1 - .02, 29.2, (), "c_terracota", TERRA)
    with m.en(0):
        m.sillares(f, 0, L, IMP1 + .05, 13.0, .46, 200, "c_terracota", TERRA, saliente=.07, junta=.09, bisel=.03, huecos=hw, varia_=.04)
    m.moldura(f, 0, L, 13.02, IMPOSTA, .36, .48, "c_terracota", TERRA)
    for h, piso in huecos:
        x0, x1 = h.a - h.w / 2, h.a + h.w / 2
        if lejos:                                        # Sacramento: no se llega a ver desde el recorrido
            m.cristal(f, x0, x1, h.b, h.b + h.h, -.24, (x0, x1, h.b, h.b + h.h))
            with m.en(0):
                m.aro(f, x0, x1, h.b, h.b + h.h, .06, -.2, -.25, "c_pintura", MARCO)
                m.caja(f, x0, x1, h.b + h.h * .5 - .03, h.b + h.h * .5 + .03, -.24, -.2, "c_pintura", MARCO)
            m.alfeizar(f, h, "c_terracota", TERRA2)
            with m.en(0, 1):
                m.caja(f, x0 - .15, x1 + .15, h.b + h.h, h.b + h.h + .22, 0, .1, "c_terracota", TERRA2)
            continue
        with m.en(0):
            m.ventana(f, h, "guillotina", MARCO)
        with m.en(1):
            m.cristal(f, x0, x1, h.b, h.b + h.h, -.24, (x0, x1, h.b, h.b + h.h))
        with m.en(2):
            m.cristal(f, x0, x1, h.b, h.b + h.h, .02, (x0, x1, h.b, h.b + h.h))
        if piso == 2:
            with m.en(0, 1):
                losa(m, f, [(h.a - .16, h.b + h.h), (h.a + .16, h.b + h.h), (h.a + .28, h.b + h.h + .55), (h.a - .28, h.b + h.h + .55)], 0, .16, "c_terracota", TERRA)
            with m.en(0):
                m.alfeizar(f, h, "c_terracota", TERRA2)
        elif piso == 3 and clase in ("pabellon", "columnas"):
            with m.en(0, 1):
                for sg in (-1, 1):
                    columnilla(m, f, h.a + sg * (h.w / 2 + .28), h.b - .14, h.h + .22, .13, .2)
            m.caja(f, x0 - .48, x1 + .48, h.b + h.h + .08, h.b + h.h + .34, 0, .38, "c_terracota", TERRA, bisel=.015)
            with m.en(0, 1):
                m.fronton(f, x0 - .5, x1 + .5, h.b + h.h + .44, .62, "c_terracota", TERRA, vuelo=.34, grueso=.12)
                m.caja(f, x0 - .5, x1 + .5, h.b - .42, h.b - .14, 0, .34, "c_terracota", TERRA, bisel=.02)
        else:
            with m.en(0):
                m.recercado(f, h, .17, .08, slot="c_terracota", color=TERRA)
                m.alfeizar(f, h, "c_terracota", TERRA2, vuelo=.14, alto=.14)
            with m.en(0):
                losa(m, f, [(h.a - .1, h.b + h.h - .02), (h.a + .1, h.b + h.h - .02), (h.a + .17, h.b + h.h + .34), (h.a - .17, h.b + h.h + .34)], 0, .14, "c_terracota", TERRA2)
            if piso == 3:
                with m.en(0):
                    m.moldura(f, x0 - .28, x1 + .28, h.b + h.h + .34, IMPOSTA, .2, .2, "c_terracota", TERRA2)
        if rng.random() < .75:
            chorreton(m, f, h.a, h.b - .16, .5 + rng.random() * 1.1, h.w * (.5 + rng.random() * .5), rng)

    # ---- orden gigante
    if clase == "pabellon":
        m3 = L / len(g)
        for i in range(len(g) + 1):
            a = min(max(m3 * i, .62), L - .62)
            pilastra_gigante(m, f, a, 1.15)
    return f, L


def columnas_mason(m, f, L):
    """Centro de Mason: seis columnas corintias gigantes, pareadas en los extremos."""
    p = (L - 3.4) / 3
    ejes = (.75, 2.55, 2.55 + p * 1, 2.55 + p * 2 - .1, L - 2.55, L - .75)
    for a in (ejes[0], ejes[1], 1.7 + p * 1 + .0, 1.7 + p * 2, ejes[4], ejes[5]):
        m.caja(f, a - .9, a + .9, 13.15, 13.6, 0, 1.5, "c_terracota", TERRA, bisel=.04)
        with m.en(0):
            m.columna(f, a, 13.6, 13.8, .68, "corintio", "c_terracota", TERRA, c=.82, estrias=0)
        with m.en(1, 2):
            m.torno(f.p(a, 13.6, .82), [(.68, 0), (.57, 12.4), (.95, 13.8)], "c_terracota", TERRA, 8, marco=f)


def cornisas(m):
    """Entablamento, cornisa con ménsulas y antefijas, y peto: dan toda la vuelta."""
    n = len(CONTORNO)
    with m.en(0, 1):
        banda(m, CONTORNO, Z0 + 27.4, [(0, 0), (.5, 0), (.5, .4), (.8, .45), (.8, .8), (1, .85), (1, 1), (0, 1)], .22, .55, "c_terracota", TERRA)
        banda(m, CONTORNO, Z0 + 28.45, IMPOSTA, .24, .22, "c_terracota", TERRA2)
    with m.en(0):
        banda(m, CONTORNO, Z0 + 29.0, CORNISA, 1.3, 1.35, "c_terracota", TERRA2)
    with m.en(1):
        banda(m, CONTORNO, Z0 + 29.0, [(0, 0), (.22, .34), (.74, .36), (.8, .65), (1, .95), (1, 1), (0, 1)], 1.3, 1.35, "c_terracota", TERRA2)
    with m.en(2):
        banda(m, CONTORNO, Z0 + 29.0, [(0, 0), (1, .6), (1, 1), (0, 1)], 1.3, 1.35, "c_terracota", TERRA2)
    with m.en(0):
        banda(m, CONTORNO, Z0 + 30.35, [(1, 0), (1, .2), (.6, .25), (.6, .85), (.9, .88), (.9, 1), (0, 1)], .5, .45, "c_terracota", TERRA2)
    for i in range(n):
        (s0, t0), (s1, t1) = CONTORNO[i], CONTORNO[(i + 1) % n]
        f, L = fac(s0, t0, s1, t1)
        if L < 3:
            continue
        if s0 < 171 or s1 < 171 or max(t0, t1) < 20:          # Mason y California, lo que se mira de cerca
            with m.en(0):
                m.dentellones(f, .2, L - .2, 29.16, .22, .2, .42, "c_terracota", TERRA2)
            with m.en(0):
                m.mensulas(f, .1, L - .1, 29.82, 1.15, .95, .42, "c_terracota", TERRA2, ancho=.2)
        antefijas(m, f, -.2, L + .2, 30.78, .52)


BANDERAS = (("#9d2f2c", "#e4e1d8", "#24406e"), ("#24406e", "#e4e1d8", "#24406e"), ("#2f6b45", "#e4e1d8", "#b23a2c"), ("#c79a2e", "#2d2b28", "#a22f2a"),
            ("#e4e1d8", "#a92c33", "#e4e1d8"), ("#3f74a8", "#e4e1d8", "#3f74a8"), ("#b5482a", "#d9a93a", "#b5482a"), ("#23583b", "#d6a92f", "#23583b"),
            ("#2b3f78", "#2b3f78", "#c23b32"), ("#e4e1d8", "#e4e1d8", "#b03038"))


def pano(m, g, p0, p1, colores):
    """Paño de 0,9 x 0,65 m colgado del tercio alto del asta, con caída en pliegues; cada uno cuelga distinto."""
    a, b = p0 + (p1 - p0) * .5, p0 + (p1 - p0) * .97
    largo = .72 + m.azar.random() * .2
    fase = m.azar.random() * 6.28
    lado = (p1 - p0) * np.array([1, 1, 0])
    lado = np.array([-lado[1], lado[0], 0]) / (np.linalg.norm(lado) or 1)
    for niveles, n in (((0,), 6), ((1,), 2)):
        with m.en(*niveles):
            for i in range(n):
                q = []
                for u, v in ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)):
                    base = a + (b - a) * u
                    q.append(base + np.array([0, 0, -largo * v]) + lado * (.07 * v * math.sin(u * 9 + fase)))
                q = np.array(q)
                col = varia(colores[min(2, int(3 * i / n))], .08, m.azar)
                m.cuad([q], "c_lona", col)
                m.cuad([q[::-1]], "c_lona", col)


def portico(m):
    """Pórtico de granito de Mason: machones almohadillados, columnas jónicas pareadas, gran arco y balaustrada."""
    f, L = fac(164.0, 64.3, 164.0, 47.4)
    c = L / 2
    arco = Hueco(c, 0, 4.3, 7.0, flecha=2.15, prof=.75)
    puertas = [Hueco(c - 4.85, 0, 2.3, 4.6, prof=.75), Hueco(c + 4.85, 0, 2.3, 4.6, prof=.75)]
    huecos = [arco, *puertas]
    m.muro(f, 0, L, -1.0, 8.0, huecos, "c_granito_claro", GRANITO)
    m.recercado(f, arco, .42, .14, slot="c_granito_claro", color="#b2afa7")
    with m.en(0, 1):
        losa(m, f, [(c - .28, 6.55), (c + .28, 6.55), (c + .45, 7.55), (c - .45, 7.55)], 0, .34, "c_granito_claro", "#b2afa7")
    for h in puertas:
        m.recercado(f, h, .24, .09, slot="c_granito_claro", color="#b2afa7")
        # cartelas esculpidas: óvalo, roleos y hojas
        with m.en(0):
            y = 6.2
            m.torno(f.p(h.a, y, .05), [(.05, -.62), (.45, -.42), (.56, 0), (.45, .42), (.05, .62)], "c_granito_claro", "#a9a69e", 14, (-90, 90), f)
            for k in range(-3, 4):
                m.hoja(f.p(h.a + .13 * k, y + .45, .08), f.n, .08, .62 - .07 * abs(k), .24, "c_granito_claro", "#bbb8b0", fina=False, vuelta=2.2)
                m.hoja(f.p(h.a + .12 * k, y - 1.05 + .06 * abs(k), .03), f.n, .05, .42, .2, "c_granito_claro", "#b4b1a9", fina=False, vuelta=1.4)
            for sg in (-1, 1):
                q = np.linspace(0, 4.4, 14)
                m.barras(f.p(h.a + sg * (.72 + .3 * np.exp(-q[:-1] * .3) * np.cos(q[:-1])), y + .45 + .3 * np.exp(-q[:-1] * .3) * np.sin(q[:-1]), .12),
                         f.p(h.a + sg * (.72 + .3 * np.exp(-q[1:] * .3) * np.cos(q[1:])), y + .45 + .3 * np.exp(-q[1:] * .3) * np.sin(q[1:]), .12), .13, "c_granito_claro", "#b4b1a9", lados=6)
                for k in range(5):
                    ang = math.radians(20 + 32 * k)
                    m.hoja(f.p(h.a + sg * (.52 + .34 * math.sin(ang)), y - .75 + .3 * k, .02), f.n, .04, .55, .36, "c_granito_claro", "#b0ada5", fina=False, vuelta=1.8)
    for sg in (-1, 1):
        # pares de columnas jónicas junto al arco
        for d in (2.62, 3.42):
            a = c + sg * d
            m.caja(f, a - .4, a + .4, -.2, 1.0, 0, .92, "c_granito_claro", "#9e9b94", bisel=.04)
            with m.en(0):
                m.columna(f, a, 1.0, 6.35, .34, "jonico", "c_granito_claro", "#b4b1a9", c=.52, estrias=0)
            with m.en(1, 2):
                m.torno(f.p(a, 1.0, .52), [(.34, 0), (.29, 6.0), (.45, 6.35)], "c_granito_claro", "#b4b1a9", 8, marco=f)
    for a0, a1 in ((0, 2.25), (L - 2.25, L)):
        pilar_rollos(m, f, a0, a1, .2, 7.35, paso=.6, vuelo=.26)
    # costados con su arco
    for s0, t0, s1, t1 in ((170.0, 64.3, 164.0, 64.3), (164.0, 47.4, 170.0, 47.4)):
        g, l = fac(s0, t0, s1, t1)
        lat = Hueco(l / 2, 0, 3.4, 6.6, flecha=1.7, prof=.7)
        m.muro(g, 0, l, -1.0, 8.0, [lat], "c_granito_claro", GRANITO)
        m.recercado(g, lat, .3, .1, slot="c_granito_claro", color="#b2afa7")
        for a0, a1 in ((0, l / 2 - 1.95), (l / 2 + 1.95, l)):
            pilar_rollos(m, g, a0, a1, .2, 6.6, paso=.6, vuelo=.3)
    ring = [(170.0, 47.4), (164.0, 47.4), (164.0, 64.3), (170.0, 64.3)]
    ring = [(164.0, 64.3), (164.0, 47.4), (170.0, 47.4), (170.0, 64.3)]
    banda(m, ring, Z0 + 7.45, [(0, 0), (.3, 0), (.3, .45), (.45, .5), (.45, 1), (0, 1)], .5, .75, "c_granito_claro", "#aeaba3")
    banda(m, ring, Z0 + 8.2, CORNISA, .85, .8, "c_granito_claro", "#b4b1a9")
    for s0, t0, s1, t1 in ((164.0, 64.3, 164.0, 47.4), (170.0, 64.3, 164.0, 64.3), (164.0, 47.4, 170.0, 47.4)):
        g, l = fac(s0, t0, s1, t1)
        with m.en(0):
            m.dentellones(g, 0, l, 8.34, .2, .22, .36, "c_granito_claro", "#aeaba3")
        baranda(m, g, .9, l - .9, 9.0, 1.15, .36, "c_granito_claro", "#b4b1a9", c=-.05, pedestales=l / 3)
        for a in (.45, l - .45):
            m.caja(g, a - .5, a + .5, 9.0, 10.35, -.55, .2, "c_granito_claro", "#b4b1a9", bisel=.05)
    # suelo de la terraza y techo del paso
    for z, col, abajo in ((8.95, "#8f8b83", False), (7.4, "#bdb9ae", True)):
        f0, l0 = fac(164.0, 47.4, 164.0, 64.3)
        P = camino([(164.0, 47.4), (170.0, 47.4), (170.0, 64.3), (164.0, 64.3)], Z0 + z)
        m.cuad([P[::-1] if abajo else P], "c_hormigon", col)
    # fondo: puertas de entrada en la fachada principal
    g, l = fac(169.9, 64.3, 169.9, 47.4)
    for h in (Hueco(l / 2, 0, 3.8, 5.6, flecha=1.9), Hueco(l / 2 - 4.85, 0, 2.2, 4.2), Hueco(l / 2 + 4.85, 0, 2.2, 4.2)):
        m.puerta(g, Hueco(h.a, .02, h.w, h.h, flecha=h.flecha, prof=-.05), 2, "#3a2c1c", paneles=((.08, .92, 1),), tirador="c_dorado")
    # farolillos colgados
    with m.en(0, 1):
        for t in (50.4, 61.3):
            x, y = xy(166.5, t)
            m.barras([(x, y, Z0 + 7.4)], [(x, y, Z0 + 6.3)], .03, "c_bronce")
            m.torno((x, y, Z0 + 5.75), [(.05, 0), (.22, .12), (.28, .5), (.1, .62)], "c_bronce", "#3d3a2c", 8)
    # astas de la corona de banderas, con sus paños (qué países ondeaban en 1980 no consta)
    k_bandera = 0
    for g, l, n in ((*fac(164.0, 64.3, 164.0, 47.4), 35), (*fac(170.0, 64.3, 164.0, 64.3), 8), (*fac(164.0, 47.4, 170.0, 47.4), 8)):
        a = .5 + (l - 1.0) * (np.arange(n) + .5) / n
        P0 = g.p(a, 10.0, -.1)
        P1 = g.p(a, 12.3, 1.5)
        with m.en(0):
            m.barras(P0, P1, .045, "c_acero", "#b9b8b2", lados=5)
            m.barras(P1, P1 + (P1 - P0) * .04, .09, "c_dorado", lados=5)
        with m.en(1):
            m.barras(P0[::2], P1[::2], .07, "c_acero", "#b9b8b2", lados=3)
        for p0, p1 in zip(P0, P1):
            pano(m, g, p0, p1, BANDERAS[(k_bandera * 7) % len(BANDERAS)])
            k_bandera += 1


def cubierta(m):
    z = Z0 + 29.9
    # azotea en cuatro franjas alrededor del patio de luces (láser: s 185-212, t 35-80)
    for r in ((170.6, 237.6, 14, 35), (170.6, 185, 35, 80), (212, 237.6, 35, 80), (170.6, 237.6, 80, 98)):
        s0, s1, t0, t1 = r
        m.cuad([camino([(s0, t0), (s1, t0), (s1, t1), (s0, t1)], z)], "c_cubierta", "#77736b")
    # dos paños de cubierta rojo teja junto a California (aéreas de 1981 y 1984; datos/observado1981.json, «tejados»)
    for r in (((175.4, 16.6), (194.1, 16.3), (194.7, 29.4), (176.4, 29.4)), ((196.9, 18.7), (213.7, 18.6), (214.3, 33.1), (198.3, 32.9))):
        m.cuad([camino(r, z + .03)], "c_cubierta", "#b47261")
    for s0, t0, s1, t1 in ((185, 35, 185, 80), (185, 80, 212, 80), (212, 80, 212, 35), (212, 35, 185, 35)):
        f, L = fac(s0, t0, s1, t1)
        g, L2 = fac(s1, t1, s0, t0)
        m.plano(g, 0, L2, 7.0, 29.9, 0, "c_estuco_viejo", "#bdb5a4")
    m.cuad([camino([(185, 35), (212, 35), (212, 80), (185, 80)], Z0 + 7.0)], "c_cubierta", "#6c6860")
    for t in (44.0, 55.8, 67.0):                        # tres claraboyas del patio de luces (aérea de 1981)
        x, y = xy(206.8, t)
        m.torno((x, y, Z0 + 7.0), [(5.8, 0), (5.8, .4), (5.5, .45)], "c_hormigon", "#aaa69a", 24)
        with m.en(0, 1):
            m.torno((x, y, Z0 + 7.45), [(5.5, 0), (4.4, .75), (2.4, 1.3), (0, 1.5)], "c_cubierta", "#969592", 24, suave=20)
        with m.en(2):
            m.torno((x, y, Z0 + 7.45), [(5.5, 0), (0, 1.4)], "c_cubierta", "#969592", 8)
    # casetones medidos con láser
    for s0, s1, t0, t1, h in ((184, 191, 17, 25, 4.0), (200, 207, 84, 92, 3.5), (210, 217, 66, 74, 3.0), (176, 183, 62, 68, 2.5), (228, 234, 70, 78, 4.5)):
        caseton(m, s0, s1, t0, t1, z, Z0 + 29.9 + h)
    # ático de 1927 en la esquina sureste (láser: 125-128 m)
    caseton(m, 217, 235.5, 17, 46, z, Z0 + 37.6, ventanas=True)
    # cuadrado blanco de 9 x 9 m y cúpula blanca de unos 10 m sobre el ático (aéreas de 1981 y 1984; alturas del láser: 128 y 130 m) (z5-008)
    caseton(m, 220.5, 229.5, 17.5, 26.5, Z0 + 37.6, Z0 + 40.0)
    m.cuad([camino([(220.5, 17.5), (229.5, 17.5), (229.5, 26.5), (220.5, 26.5)], Z0 + 40.03)], "c_estuco", "#eeeae0")
    x, y = xy(225.2, 32.5)
    with m.en(0, 1):
        m.torno((x, y, Z0 + 37.6), [(5.0, 0), (5.0, 1.3), (5.2, 1.45), (4.8, 1.6), (4.3, 2.7), (3.0, 3.6), (1.4, 4.1), (0, 4.2)], "c_estuco", "#f0ede4", 24, suave=35)
    with m.en(2):
        m.torno((x, y, Z0 + 37.6), [(5.0, 0), (5.0, 1.45), (3.6, 3.2), (0, 4.2)], "c_estuco", "#f0ede4", 10)
    # mástiles de la azotea, sin paño (dudosos en 1980)
    for s, t, h in ((185, 45, 7.0), (185, 68, 7.0)):
        x, y = xy(s, t)
        m.barras([(x, y, z)], [(x, y, z + h)], .13, "c_pintura", "#e4e2da", lados=8)


def caseton(m, s0, s1, t0, t1, z0, z1, ventanas=False):
    for q in ((s0, t0, s1, t0), (s1, t0, s1, t1), (s1, t1, s0, t1), (s0, t1, s0, t0)):
        f, L = fac(*q, z=z0)
        hu = []
        if ventanas:
            n = int(L / 3.2)
            hu = [Hueco(L * (i + .5) / n, z1 - z0 - 3.2, 1.3, 1.9, prof=.2) for i in range(n)]
        with m.en(0, 1):
            m.muro(f, 0, L, 0, z1 - z0, hu, "c_estuco", "#cdbf9f", orla=0)
            for h in hu:
                m.ventana(f, h, "guillotina", MARCO)
                m.alfeizar(f, h, "c_terracota", TERRA2)
        with m.en(2):
            m.plano(f, 0, L, 0, z1 - z0, 0, "c_estuco", "#cdbf9f")
        m.moldura(f, -.2, L + .2, z1 - z0 - .3, IMPOSTA, .25, .35, "c_terracota", TERRA2)
    m.cuad([camino([(s0, t0), (s1, t0), (s1, t1), (s0, t1)], z1)], "c_cubierta", "#77736b")


def balcones_powell(m):
    """Los dos entrantes de Powell, convertidos en balcones de hierro (NRHP 2001; la fecha no consta)."""
    for t0, t1 in ((31.5, 45.7), (67.5, 80.6)):
        f, L = fac(238.25, t0, 238.25, t1)
        for b in (B3 - .35, B4 - .35, B5 - .35, B6 - .35):
            m.caja(f, 0, L, b - .18, b, 0, .85, "c_terracota", TERRA2)
            with m.en(0, 1):
                m.verja(f, 0, L, b, .95, c=.82, color="#2a2b28", paso=.6, puntas=False)
        with m.en(0, 1):
            for a in np.linspace(.1, L - .1, 5):
                m.barras(f.p(a, B3 - .35, .78), f.p(a, B6 + 2.6, .78), .14, "c_hierro", "#343532", lados=8)


def construir(pz):
    sur = pz.malla("california")
    paño(sur, 170, 13.5, 187.9, 13.6, "pabellon", [1, 1, 1])
    paño(sur, 187.9, 15, 219.1, 15, "centro", [1] * 7)
    paño(sur, 219.2, 13.3, 237.6, 13.3, "pabellon", [1, 1, 1])
    for q in ((187.9, 13.6, 187.9, 15), (219.1, 15, 219.2, 13.3)):
        f, L = fac(*q)
        sur.muro(f, 0, L, -10.0, 29.2, (), "c_terracota", TERRA)
        # el costado del escalón lleva el mismo almohadillado que las pilastras (HAER 1981: no hay paño liso)
        sur.muro(f, 0, L, 0.0, IMP0 + .05, (), "c_granito_claro", GRANITO, c=.02)
        almohadillado(sur, f, L, (), ("inglete", "recta") if q[1] < q[3] else ("recta", "inglete"))
        sur.moldura(f, 0, L, IMP0, IMPOSTA, .6, IMP1 - IMP0, "c_granito_claro", "#b0ada5")

    oeste = pz.malla("mason")
    paño(oeste, 170.1, 99.3, 170.2, 80.8, "pabellon", [1, 1, 1])
    paño(oeste, 172.2, 80.6, 172.3, 67.6, "centro", [1, 1, 1])
    f, L = fac(170.0, 67.5, 170.0, 45.7)
    p = (L - 3.4) / 3
    paño(oeste, 170.0, 67.5, 170.0, 45.7, "columnas", [(1.7 + p * (i + .5),) for i in range(3)], arcos=False)
    columnas_mason(oeste, f, L)
    paño(oeste, 172.6, 45.7, 172.5, 31.7, "centro", [1, 1, 1])
    paño(oeste, 170, 31.5, 170, 13.5, "pabellon", [1, 1, 1])
    for q in ((170.2, 80.8, 172.2, 80.6), (172.3, 67.6, 170, 67.5), (170, 45.7, 172.6, 45.7), (172.5, 31.7, 170, 31.5)):
        g, l = fac(*q)
        hu = [Hueco(l / 2, b, .65, 1.7, prof=.2) for b in (B3, B4, B5, B6)] if l > 1.5 else []
        oeste.muro(g, 0, l, -1.5, 29.2, hu, "c_terracota", TERRA)
        if q[1] > 70 or q[1] < 40:                                        # los retranqueos llevan el mismo granito de rollos
            oeste.muro(g, 0, l, -1.5, IMP0 + .05, (), "c_granito_claro", GRANITO, c=.02)
            almohadillado(oeste, g, l, (), ("inglete", "recta") if (q[0] < q[2]) else ("recta", "inglete"))
            oeste.moldura(g, 0, l, IMP0, IMPOSTA, .6, IMP1 - IMP0, "c_granito_claro", "#b0ada5")
        for h in hu:
            oeste.ventana(g, h, "guillotina", MARCO)
            oeste.alfeizar(g, h, "c_terracota", TERRA2)

    por = pz.malla("portico")
    portico(por)

    resto = pz.malla("norte_este")
    paño(resto, 238.2, 100.3, 219.1, 100.3, "pabellon", [1, 1, 1], arcos=False, lejos=True)
    paño(resto, 219, 98.4, 188.5, 97.7, "centro", [1] * 7, arcos=False, lejos=True)
    paño(resto, 188.5, 99.6, 170.1, 99.3, "pabellon", [1, 1, 1], arcos=False, lejos=True)
    for q in ((219.1, 100.3, 219, 98.4), (188.5, 97.7, 188.5, 99.6)):
        g, l = fac(*q)
        resto.muro(g, 0, l, -12, 29.2, (), "c_terracota", TERRA)
    for q, clase, n in (((237.6, 13.3, 238.0, 31.5), "pabellon", 3), ((238.0, 31.5, 238.1, 45.7), "centro", 3), ((238.1, 45.7, 238.2, 67.5), "pabellon", 3),
                        ((238.2, 67.5, 238.2, 80.6), "centro", 3), ((238.2, 80.6, 238.2, 100.3), "centro", 4)):
        paño(resto, *q, clase, [1] * n, arcos=False, lejos=True)
    balcones_powell(resto)

    cim = pz.malla("cornisa")
    cornisas(cim)
    cubierta(cim)
