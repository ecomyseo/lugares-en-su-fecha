"""600 Stockton (Cogswell College, antes Metropolitan Life): terracota blanca. Ala de California con llagas y ventanas emparejadas,
frente de Stockton con orden jónico, pórtico de seis columnas y frontón, portal de garaje con antepecho calado."""
from base import *  # noqa: F403

TC, TC2, CARP, VIDRIO = "#dcd9ce", "#cfcbc0", "#4a4944", "c_ventana"
BID = "0000336"
Z_B, Z_C, Z_A = 58.9, 69.5, 70.9          # imposta grande, cornisa mayor, peto del cuerpo principal
FILAS = [(40.6, 2.2), (44.2, 2.3), (47.8, 2.3), (51.4, 2.4), (55.0, 2.5)]


def llagas(m, c, z0, z1, H, paso=.45):
    """Llagas horizontales continuas: una ranura hundida y sucia cada hilada, cortada en los huecos."""
    for z in np.arange(z0, z1, paso):
        tramos = [(0.0, c.L)]
        for h in H:
            if h.b - .02 < z < h.b + h.h + .02:
                q0, q1 = h.a - h.w / 2, h.a + h.w / 2
                tramos = [t for x0, x1 in tramos for t in ((x0, min(x1, q0)), (max(x0, q1), x1)) if t[1] - t[0] > .05]
        for x0, x1 in tramos:
            if z < max(c.suelo_en(x0), c.suelo_en(x1)) + .2:
                continue
            with m.en(0):
                m.plano(c.f, x0, x1, z, z + .05, .004, "c_estuco", "#8e8a82")
                m.cuad([c.f.p([x0, x1, x1, x0], [z + .05] * 4, [.02, .02, 0, 0])], "c_estuco", TC, marco=c.f)
            with m.en(1):
                m.plano(c.f, x0, x1, z, z + .06, .004, "c_estuco", "#9a968e")


def vano(m, c, h, sill=True):
    lisa(m, c.f, h, CARP)
    if sill:
        m.alfeizar(c.f, h, "c_estuco", TC2, orejas=.06)


def antefijas(m, f, a0, a1, z, c=.55):
    n = max(1, round((a1 - a0) / 1.15))
    with m.en(0, 1):
        for a in a0 + (np.arange(n) + .5) * (a1 - a0) / n:
            pts = [(-.19, 0), (.19, 0), (.21, .2), (.12, .22), (.16, .38), (0, .56), (-.16, .38), (-.12, .22), (-.21, .2)]
            V = f.p([a + x for x, _ in pts], [z + y for _, y in pts], c)
            T = [[V[0], V[k], V[k + 1]] for k in range(1, len(V) - 1)]
            m.tri(T, "c_estuco", TC, marco=f)


def coronacion(m, c, mensulas_=True):
    f = c.f
    m.moldura(f, 0, c.L, 67.55, IMPOSTA, .14, .45, "c_estuco", TC)
    m.cornisa(f, 0, c.L, 68.55, CORNISA, .95, .95, "c_estuco", TC, mensula=1.6 if mensulas_ else 0)
    antefijas(m, f, 0, c.L, 69.55, .82)
    m.muro(f, 0, c.L, Z_C, Z_A, slot="c_estuco", color=TC, c=.01)
    m.moldura(f, 0, c.L, Z_A - .2, ALBARDILLA, .14, .24, "c_estuco", TC2)


def california(m, c, pares):
    """pares: s del centro de cada pareja de ventanas."""
    f = c.f
    cols = [(q + d, .9) for q in pares for d in (-.82, .82)]
    H = []
    for q, w in cols:
        if not c.cabe(q, w / 2):
            continue
        a = c.a(q)
        g = c.suelo_en(a)
        for z, h in FILAS:
            if z > g + .5:
                H.append(Hueco(a, z, w, h, prof=.32))
    alto = huecos(c, cols, [(60.6, 3.6, "v"), (64.9, 2.4, "v")], prof=.42)
    alto = [h for h, _ in alto]
    # puerta de servicio
    puerta = None
    if c.cabe(497.0, .8):
        a = c.a(497.0)
        g = c.suelo_en(a)
        H = [h for h in H if abs(h.a - a) > 1.1 or h.b > g + 3.3]
        puerta = Hueco(a, g - .02, 1.15, 2.6, prof=.4)
    lienzo(m, c, Z_C, "c_estuco", TC, H + alto + ([puerta] if puerta else []), orla=0)
    llagas(m, c, 37.2, Z_B - .3, H + ([puerta] if puerta else []))
    for h in H + alto:
        vano(m, c, h, h in H)
        if m.azar.random() < .35:
            chorreton(m, f, h.a, h.w, h.b - .1, 1.0, "c_estuco", TC, .2)
    if puerta:
        m.puerta(f, puerta, hojas=1, color="#8d887c", slot="c_pintura", paneles=((.08, .45, 0), (.55, .92, 0)))
    # imposta grande y orden de pilastras
    m.cornisa(f, 0, c.L, Z_B, CORNISA, .42, .75, "c_estuco", TC)
    qs = sorted(pares)
    medios = [(p + q) / 2 for p, q in zip(qs[:-1], qs[1:])] + [qs[0] - 2.73, qs[-1] + 2.73]
    for q in medios:
        if c.cabe(q, .8):
            a = c.a(q)
            m.pilastra(f, a - .78, a + .78, Z_B + .75, 67.6, .24, "c_estuco", TC, basa=.45, capitel=.55)
    for h in alto:
        if h.b > 64:
            continue
        with m.en(0, 1):                                           # antepecho entre los dos pisos del orden
            m.caja(f, h.a - .55, h.a + .55, 64.2, 64.9, -.42, -.28, "c_estuco", TC2)
    coronacion(m, c)
    zocalo(m, c, "c_granito", "#8a857c", .5, .07)
    suciedad(m, c, 2.2, .28)


def stockton(m, c):
    """Frente a Stockton (cara oeste): a = -t."""
    f = c.f
    cols = [t for t in np.arange(-14.3, -93, -5.35)]
    bajas = huecos(c, [(q, 2.6) for q in cols], [(55.9, 2.3, "b")], prof=.4)
    bajas = [h for h, _ in bajas]
    altas = [h for h, _ in huecos(c, [(q, 2.6) for q in cols], [(60.3, 3.1, "a"), (64.1, 2.5, "a")], prof=.55)]
    lienzo(m, c, Z_C, "c_estuco", TC, bajas + altas)
    llagas(m, c, 54.0, Z_B - .2, bajas)
    for h in bajas + altas:
        vent(m, f, h, "guillotina", color=CARP, cuerpos=(1, 2, 1))
        m.alfeizar(f, h, "c_estuco", TC2, orejas=.08)
    m.cornisa(f, 0, c.L, Z_B, CORNISA, .42, .75, "c_estuco", TC)
    # columnas adosadas entre ventanas
    for q in [t for t in np.arange(-11.63, -96, -5.35)]:
        if c.cabe(q, .7) and not (-63.5 < q < -41.5):
            jonica(m, f, c.a(q), Z_B + .75, 66.8 - Z_B - .75, .56, .22, media=True)
    # friso de azulejo verdoso bajo el ático
    m.caja(f, 0, c.L, 66.8, 67.15, 0, .5, "c_estuco", TC, sin=("atras",))
    m.plano(f, 0, c.L, 67.15, 68.5, .08, "c_azulejo", "#7f9c8a")
    with m.en(0, 1):
        for a in np.arange(.9, c.L - .4, 2.4):
            disco(m, f, a, 67.82, .09, .42, "c_estuco", TC)
            disco(m, f, a, 67.82, .13, .24, "c_azulejo", "#7fa890")
    m.cornisa(f, 0, c.L, 68.55, CORNISA, .95, .95, "c_estuco", TC, mensula=1.6)
    antefijas(m, f, 0, c.L, 69.55, .82)
    m.muro(f, 0, c.L, Z_C, Z_A, slot="c_estuco", color=TC, c=.01)
    m.moldura(f, 0, c.L, Z_A - .2, ALBARDILLA, .14, .24, "c_estuco", TC2)
    zocalo(m, c, "c_granito", "#8a857c", .5, .07)
    suciedad(m, c, 1.8, .25)


def disco(m, f, a, b, c, r, slot, color, n=10):
    g = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    V = f.p(a + r * np.cos(g), b + r * np.sin(g), np.full(n, c))
    m.tri([[V[0], V[k], V[k + 1]] for k in range(1, n - 1)], slot, color, marco=f)


def figura(m, f, a, b, alto, tumbada, c):
    """Figura del grupo de Patigian: cuerpo envuelto en paños y cabeza, sentada o recostada hacia el centro."""
    r = alto
    if tumbada:
        d = -1 if tumbada < 0 else 1
        p = [f.p(a + d * .75 * r, b + .1, c), f.p(a + d * .1 * r, b + .25 * r, c), f.p(a - d * .25 * r, b + .65 * r, c + .03)]
    else:
        p = [f.p(a, b + .02, c), f.p(a + .08, b + .45 * r, c + .1), f.p(a, b + .78 * r, c)]
    m.barras(p[:-1], p[1:], [.3 * r, .26 * r], "c_estuco", TC, lados=6)
    cab = p[-1] + np.array([0, 0, .17 * r])
    m.torno(cab - np.array([0, 0, .12 * r]), [(.02, 0), (.1 * r, .05 * r), (.12 * r, .13 * r), (.08 * r, .22 * r), (.01, .25 * r)], "c_estuco", TC, 7, marco=f)
    m.barras([p[-1], p[-1]], [p[-1] + f.u * .35 * r - f.k * .25 * r, p[-1] - f.u * .3 * r - f.k * .35 * r + f.n * .12], .09 * r, "c_estuco", TC, lados=4)


def portico(m, c):
    """Pórtico de seis columnas jónicas sobre podio con paso de coches, centrado en la parte saliente de la huella (t = -52,5)."""
    f = c.f
    am = c.a(-52.5)
    g = min(c.suelo_en(am - 11), c.suelo_en(am + 11))
    zp = 60.0
    vuelo = 3.6
    # podio: cuatro machones y dintel sobre el paso de coches
    for x in (-11.0, -4.2, 4.2, 11.0):
        m.caja(f, am + x - .7, am + x + .7, g - 1.0, zp - 1.0, .4, vuelo + .2, "c_estuco", TC, sin=("atras",), bisel=.04)
        with m.en(0):
            for z in np.arange(g + .5, zp - 1.2, .5):
                m.caja(f, am + x - .72, am + x + .72, z, z + .035, .39, vuelo + .22, "c_estuco", "#8e8a82", sin=("atras",))
    m.caja(f, am - 11.9, am + 11.9, zp - 1.0, zp, 0, vuelo + .35, "c_estuco", TC, sin=("atras",), bisel=.03)
    m.moldura(f, am - 11.9, am + 11.9, zp - .3, CORNISA, .3, .34, "c_estuco", TC, c=vuelo + .35, vueltas=(vuelo, vuelo))
    calado(m, f, am - 11.7, am + 11.7, zp, vuelo + .15, 1.05)
    # seis columnas estriadas
    xs = [am - 9.6 + 3.84 * i for i in range(6)]
    for x in xs:
        jonica(m, f, x, zp, 66.8 - zp, .62, vuelo - 1.5)
    cf = vuelo - .75
    m.caja(f, am - 10.6, am + 10.6, 66.8, 67.3, 0, cf, "c_estuco", TC, sin=("atras",), bisel=.02)
    m.plano(f, am - 10.6, am + 10.6, 67.3, 68.55, cf - .06, "c_azulejo", "#8da392")
    m.caja(f, am - 10.6, am + 10.6, 67.3, 68.55, 0, cf - .1, "c_estuco", TC, sin=("atras",))
    with m.en(0, 1):
        for x in np.arange(am - 9.9, am + 10, 2.2):
            disco(m, f, x, 67.92, cf - .03, .44, "c_estuco", TC, 12)
            disco(m, f, x, 67.92, cf - .01, .27, "c_azulejo", "#7fa890", 12)
        with m.en(0):
            for x in np.arange(am - 10.3, am + 10.4, .31):
                if abs((x - am + 9.9 + 1.1) % 2.2 - 1.1) > .5:
                    m.barras(f.p([x, x - .08], [67.45, 67.9], cf - .04), f.p([x, x + .08], [68.4, 68.2], cf - .04), .05, "c_estuco", TC)
    m.cornisa(f, am - 10.7, am + 10.7, 68.55, CORNISA, .7, .65, "c_estuco", TC, c=cf, vueltas=(cf, cf), dentellon=.3)
    # frontón
    z0 = 69.2
    alto = 3.3
    q = np.array([[am - 11.1, z0], [am, z0 + alto], [am + 11.1, z0]])
    V = f.p(q[:, 0], q[:, 1], cf + .1)
    m.tri([V[[0, 2, 1]]], "c_estuco", "#c3c0b6", marco=f)
    for p0, p1 in ((q[0], q[1]), (q[1], q[2])):
        A, B = f.p(p0[0], p0[1], cf + .55), f.p(p1[0], p1[1], cf + .55)
        m.barras([A], [B], .42, "c_estuco", TC)
        m.barras([A + f.k * .28 + f.n * .1], [B + f.k * .28 + f.n * .1], .2, "c_estuco", TC2)
        up = np.array([0, 0, .2])
        Q = [f.p(p0[0], p0[1], 0) + up, f.p(p1[0], p1[1], 0) + up, B + up, A + up]
        m.cuad([Q[::-1] if np.cross(Q[1] - Q[0], Q[2] - Q[0])[2] < 0 else Q], "c_estuco", TC2, marco=f)
    with m.en(0, 1):
        for x, al, tum in ((-7.8, .8, -1), (-6.0, 1.05, -1), (-4.1, 1.35, 0), (-2.2, 1.75, 0), (0, 2.25, 0), (2.2, 1.75, 0), (4.1, 1.35, 0), (6.0, 1.05, 1), (7.8, .8, 1)):
            figura(m, f, am + x, z0 + .08, al, tum, cf + .32)
        for x, z in ((0, z0 + alto + .25), (-10.9, z0 + .25), (10.9, z0 + .25)):
            pts = [(-.45, 0), (.45, 0), (.6, .4), (.25, .45), (.3, .85), (0, 1.15), (-.3, .85), (-.25, .45), (-.6, .4)]
            V = f.p([am + x + u for u, _ in pts], [z + v for _, v in pts], cf + .5)
            T = [[V[0], V[k], V[k + 1]] for k in range(1, len(V) - 1)]
            m.tri(T, "c_estuco", TC, marco=f)


def calado(m, f, a0, a1, z, c, alto=1.0):
    """Antepecho calado: pilastrillas y paños con flores de ocho pétalos."""
    with m.en(0, 1):
        m.caja(f, a0, a1, z, z + .14, c - .2, c + .03, "c_estuco", TC, sin=("abajo",))
        m.caja(f, a0, a1, z + alto - .14, z + alto, c - .22, c + .06, "c_estuco", TC, sin=(), bisel=.015)
        n = max(1, round((a1 - a0) / .95))
        x = np.linspace(a0, a1, n + 1)
        for p in x:
            m.caja(f, max(a0, p - .09), min(a1, p + .09), z + .14, z + alto - .14, c - .16, c, "c_estuco", TC, sin=("abajo", "arriba"))
        for p, q in zip(x[:-1], x[1:]):
            cx, cz = (p + q) / 2, z + alto / 2
            rx, rz = (q - p) / 2 - .1, alto / 2 - .15
            with m.en(0):
                for u, v in ((1, 0), (0, 1), (1, 1), (1, -1)):
                    m.barras(f.p([cx - rx * u], [cz - rz * v], c - .08), f.p([cx + rx * u], [cz + rz * v], c - .08), .075, "c_estuco", TC)
                disco(m, f, cx, cz, c - .02, .1, "c_estuco", TC, 8)
            with m.en(1):
                m.barras(f.p([cx - rx, cx - rx], [cz - rz, cz + rz], c - .08), f.p([cx + rx, cx + rx], [cz + rz, cz - rz], c - .08), .08, "c_estuco", TC)
    with m.en(2):
        m.plano(f, a0, a1, z, z + alto, c, "c_estuco", TC2)


def garaje(m):
    """Cuerpo bajo del garaje, adelantado, con hueco rectangular y antepecho calado encima (s 529,2 a 544)."""
    f = CAL(-12.05, "norte")          # a = -s
    g0, g1 = suelo(531, -11), suelo(538, -11)
    c = Cara(f.mueve(-544.0, 0, 0), 14.8)
    h = Hueco(c.a(534.4), suelo(534.4, -11.5) - .25, 6.0, 4.6, prof=1.6)
    lienzo(m, c, 42.6, "c_estuco", TC, [h], z0=34.5)
    llagas(m, c, 36.8, 42.2, [h])
    m.plano(c.f, h.a - 3.0, h.a + 3.0, h.b, h.b + h.h, -1.62, "c_negro", "#161513")
    with m.en(0, 1):
        m.caja(c.f, h.a - 3.0, h.a + 3.0, h.b + h.h - .75, h.b + h.h, -1.0, -.8, "c_estuco", "#b9b5aa", sin=("atras",))
        for x in (-2.6, 2.6):
            m.barras(c.f.p([h.a + x], [h.b - .2], -.1), c.f.p([h.a + x], [h.b + 1.1], -.1), .16, "c_pintura", "#c9a23c", lados=8)
    m.cornisa(c.f, 0, c.L, 42.3, CORNISA, .35, .45, "c_estuco", TC)
    calado(m, c.f, 0, c.L, 42.75, .05, 1.0)
    azotea(m, np.array([P(s, t, 0)[:2] for s, t in ((529.3, -12.1), (544, -12.1), (544, -16.1), (529.3, -16.1))]), 42.5, "#6f6b63")
    east = Cara(Marco(P(544.0, -12.05, 0), -NT), 4.0)
    lienzo(m, east, 42.6, "c_estuco", TC, z0=34.5)


def construir(pz):
    m = ligera(pz, "sg_600_california")
    C = caras(BID)
    pares = [461.1 + 5.47 * i for i in range(13)]
    st = []
    for c in C:
        if c.lado == "N" and c.t > -13 and c.L > 2:
            california(m, c, pares)
        elif c.lado == "W" and c.s < 459:
            st.append(c)
        elif c.lado == "N" and c.s < 459 and c.L > 1:
            lienzo(m, c, Z_C, "c_estuco", TC)
            llagas(m, c, 54, Z_B - .2, [])
            m.cornisa(c.f, 0, c.L, Z_B, CORNISA, .42, .75, "c_estuco", TC)
            coronacion(m, c, False)
        else:
            # testeros y patio: lisos con sus ventanas, sin molduras
            if max(c.s0, c.s1) <= 531 and c.lado in "SE" and c.L > 6:
                H = []
                for a in np.arange(2.0, c.L - 1.5, 3.3):
                    g = c.suelo_en(a)
                    H += [Hueco(a, z, 1.1, 2.2, prof=.2) for z in (48.0, 51.6, 55.2, 60.8, 64.6) if z > g + .5]
                lienzo(m, c, Z_A, "c_estuco", TC2, H)
                for h in H:
                    with m.en(0, 1):
                        m.plano(c.f, h.a - .55, h.a + .55, h.b, h.b + h.h, -.14, "c_negro", "#2a2c2e")
                        m.caja(c.f, h.a - .55, h.a + .55, h.b + 1.05, h.b + 1.12, -.14, -.1, "c_pintura", CARP)
                    with m.en(2):
                        m.plano(c.f, h.a - .55, h.a + .55, h.b, h.b + h.h, .01, "c_negro", "#2a2c2e")
            else:
                lienzo(m, c, Z_A, "c_estuco", TC2)
    for c in st:
        if c.L > 25:
            stockton(m, c)
        elif c.L > 1:
            lienzo(m, c, Z_C, "c_estuco", TC)
            llagas(m, c, 54, Z_B - .2, [])
            m.cornisa(c.f, 0, c.L, Z_B, CORNISA, .42, .75, "c_estuco", TC)
            coronacion(m, c, False)
    azotea(m, huella(BID), 70.3, "#8d877b")
    # cuerpo alto del ala de 1954 (hasta 75,2 m según el láser), retirado de la línea de fachada
    f = CAL(-13.2, "norte")
    a0, a1 = -529.0, -488.0
    H = [Hueco(a, 71.6, 1.0, 1.9, prof=.2) for a in np.arange(a0 + 2.2, a1 - 1.5, 2.74)]
    m.muro(f, a0, a1, 70.3, 74.6, H, "c_estuco", TC)
    for h in H:
        vent(m, f, h, "guillotina", color=CARP)
    m.cornisa(f, a0, a1, 74.4, CORNISA, .4, .55, "c_estuco", TC, vueltas=(6, 6))
    for s, giro_ in ((488.0, "este"), (529.0, "oeste")):
        g = Marco(P(s, -13.2 if giro_ == "este" else -29.0, 0), -NT if giro_ == "este" else NT)
        m.plano(g, 0, 15.8, 70.3, 74.6, 0, "c_estuco", TC2)
    m.tapa(f, [(a0, 0), (a1, 0), (a1, -15.8), (a0, -15.8)], 74.8, "c_cubierta_clara", "#8d877b")
    m.plano(Marco(P(488.0, -29.0, 0), US), 0, 41, 70.3, 74.8, 0, "c_estuco", TC2)
    # ático retirado del extremo oeste (78 m según el láser) y faldón del ala de 1954 hasta la cumbrera (77,5 m)
    g = CAL(-14.7, "norte")
    H = [Hueco(a, 72.3, 1.0, 2.4, prof=.2) for a in np.arange(-485.0, -461.0, 5.47)]
    pano(m, g, -488.0, -459.0, 70.3, 77.4, H, "c_estuco", TC)
    for h in H:
        lisa(m, g, h, CARP)
    m.cornisa(g, -488.0, -459.0, 77.2, CORNISA, .4, .6, "c_estuco", TC)
    m.tapa(g, [(-488, 0), (-459, 0), (-459, -19), (-488, -19)], 77.8, "c_cubierta", "#77726a")
    for s, u in ((459.0, -NT), (488.0, NT)):
        m.plano(Marco(P(s, -33.7 if u is NT else -14.7, 0), NT if s > 470 else -NT), 0, 19, 70.3, 77.8, 0, "c_estuco", TC2)
    a, b = [P(s, -13.4, 75.0) for s in (488.0, 529.0)], [P(s, -23.0, 77.5) for s in (488.0, 529.0)]
    d = [P(s, -33.0, 75.0) for s in (488.0, 529.0)]
    for q in ([a[0], a[1], b[1], b[0]], [b[0], b[1], d[1], d[0]]):
        Q = np.array(q)
        m.cuad([Q if np.cross(Q[1] - Q[0], Q[2] - Q[0])[2] > 0 else Q[::-1]], "c_cubierta", "#6f6a62")
    for k, s in enumerate((488.0, 529.0)):
        V = np.array([a[k], b[k], d[k]])
        fuera = US if k else -US
        m.tri([V if np.cross(V[1] - V[0], V[2] - V[0])[:2] @ fuera > 0 else V[::-1]], "c_estuco", TC2)
    garaje(m)
    mp = ligera(pz, "sg_600_portico")
    for c in st:
        if c.L > 25 and c.cabe(-52.5, 11):
            portico(mp, c)
            break
    else:
        lado = Cara(Marco(P(449.1, -11.0, 0), -NT), 84.0)
        portico(mp, lado)
    return m
