"""1055 California, garaje del 1045, casa del 1021 y The Morsehead (1001)."""
from comun import *  # noqa: F403

# ================================================================ 1055
BL, C_BL = "c_estuco", "#e2e0d9"
NEGRO = "#1c1c1e"


def c1055(pz):
    m = pz.malla("california1055")
    f = norte(73.8, -11.85)                  # a = 73,8 - s ; 22 m
    L = 22.0
    Z0 = suelo(62.8, -11.0)
    ejes = [1.75 + i * 3.083 for i in range(7)]
    F = [Z0 + 5.2, Z0 + 9.2, Z0 + 13.2, Z0 + 17.0]       # plantas 2 a 5
    Z6, ZA = Z0 + 21.6, Z0 + 25.3
    bajos = []
    for i, a in enumerate(ejes):
        g = suelo(73.8 - a, -11.2)
        puerta = i in (0, 3, 6)
        bajos.append(Hueco(a, g + (.02 if puerta else 1.1), 1.35, Z0 + 3.55 - g - (.02 if puerta else 1.1), prof=.32))
    base = base_de((52, -12), (74, -12))
    m.muro(f, 0, L, base, Z0 + 4.95, bajos, BL, C_BL, orla=0)
    m.sillares(f, 0, L, Z0 + .95, Z0 + 4.9, .47, 6.0, BL, C_BL, .035, .045, .012, huecos=bajos, traba=False, varia_=.015)
    for i, h in enumerate(bajos):
        if i in (0, 3, 6):
            m.puerta(f, h, 2, NEGRO, slot="c_pintura", paneles=((.06, .34, 0), (.40, .96, 1)))
        else:
            m.ventana(f, h, "abatible", NEGRO, paneles=(1, 3))
            with m.en(0, 1):
                reja(m, f, h.a - .66, h.a + .66, h.b + .03, -.12, h.h - .1, lados=False)
        # panel esculpido de hojas sobre cada hueco
        b = h.b + h.h + .18
        m.caja(f, h.a - .72, h.a + .72, b, b + .82, 0, .05, BL, "#cfccc3", bisel=.02)
        with m.en(0):
            disco(m, f, h.a, b + .41, .2, .05, .10, BL, "#e6e3da", 10)
            r = np.random.default_rng(i)
            for l in (-1, 1):
                for k in range(9):
                    x, y = h.a + l * (.18 + .055 * k), b + .41 + .2 * math.sin(k * .9) + r.uniform(-.04, .04)
                    placa(m, f, [(x, y - .1), (x + l * .07, y), (x, y + .1), (x - l * .04, y)], .05, .09, BL, "#e4e1d8")
    for a0, a1 in zip([0] + [a + .68 for a in ejes], [a - .68 for a in ejes] + [L]):
        g = suelo(73.8 - (a0 + a1) / 2, -11.2)
        m.caja(f, a0, a1, g - .3, Z0 + 1.0, 0, .07, "c_granito", NEGRO)
    m.cornisa(f, 0, L, Z0 + 4.75, CORNISA, .42, .42, BL, C_BL)
    altos = [(F[0], 2.75), (F[1], 2.65), (F[2], 2.6), (F[3], 2.7)]
    H = [Hueco(a, b + .25, 1.15, h_, prof=.24, flecha=.3 if j == 3 else 0) for j, (b, h_) in enumerate(altos) for a in ejes]
    m.muro(f, 0, L, Z0 + 4.95, Z0 + 20.8, H, BL, C_BL, orla=0, cortes_b=[b for b, _ in altos])
    for k, h in enumerate(H):
        j, i = divmod(k, 7)
        m.ventana(f, h, "abatible", "#2a2a2c", paneles=(1, 4), montante=.45 if not h.flecha else 0)
        m.recercado(f, h, .17, .07, slot=BL, color="#efede6")
        if j in (1, 2):
            m.cornisa(f, h.a - .82, h.a + .82, h.b + h.h + .2, CORNISA, .2, .2, BL, "#e9e7e0")
        if j == 0 and 2 <= i <= 4:
            continue
        sale = j == 1 and i == 3
        if sale:
            m.caja(f, h.a - 1.0, h.a + 1.0, h.b - .2, h.b - .04, 0, .72, PIE_, "#d5d2c9", sin=("atras",), bisel=.04)
            for d in (-.7, .7):
                mensula(m, f, h.a + d, h.b - .2, .55, .42, .14, "#d5d2c9")
            reja(m, f, h.a - .95, h.a + .95, h.b - .04, .66, 1.05)
        else:
            m.caja(f, h.a - .82, h.a + .82, h.b - .14, h.b - .02, 0, .26, BL, "#d9d6cd", sin=("atras",), bisel=.015)
            reja(m, f, h.a - .76, h.a + .76, h.b - .02, .22, 1.0)
    # balcón corrido de la segunda planta en los ejes centrales, con macetas
    x0, x1 = ejes[2] - .9, ejes[4] + .9
    m.caja(f, x0, x1, F[0] + .03, F[0] + .23, 0, .8, PIE_, "#d5d2c9", sin=("atras",), bisel=.04)
    reja(m, f, x0 + .05, x1 - .05, F[0] + .23, .74, 1.0)
    for a in (ejes[2] - .4, ejes[3] - 1.4, ejes[3] + 1.4, ejes[4] + .4):
        mensula(m, f, a, F[0] + .03, .62, .55, .18, "#d5d2c9")
    with m.en(0, 1):
        for a in (ejes[2], ejes[3] + .6, ejes[4] + .2):
            p = f.p(a, F[0] + .23, .45)
            m.torno(p, [(.17, 0), (.24, .38), (.26, .42)], "c_terracota", "#8a6a50", 9)
            m.torno(p, [(.2, .38), (.33, .58), (.3, .82), (.14, .98), (0, 1.02)], "masonic_hiedra", "#3a5328", 9, suave=70)
    # balcón corrido alto sobre ménsulas y cornisa
    m.muro(f, 0, L, Z0 + 20.8, Z6, (), BL, C_BL, orla=0)
    m.cornisa(f, 0, L, Z0 + 20.85, CORNISA, .55, .5, BL, "#e6e4dd", dentellon=.13)
    m.caja(f, -.02, L + .02, Z6 - .22, Z6 - .02, 0, 1.0, PIE_, "#d5d2c9", sin=("atras",), bisel=.04)
    with m.en(0, 1):
        m.mensulas(f, .2, L - .2, Z6 - .22, 1.54, .85, .7, BL, "#e2dfd6")
    reja(m, f, .05, L - .05, Z6 - .02, .94, 1.0)
    sexta = [Hueco(a, Z6 + .02, 1.1, 2.55, prof=.22, flecha=.0) for a in ejes]
    m.muro(f, 0, L, Z6, ZA - .7, sexta, BL, C_BL, orla=0)
    for h in sexta:
        m.ventana(f, h, "abatible", "#2a2a2c", paneles=(1, 4))
        m.recercado(f, h, .15, .06, slot=BL, color="#efede6")
    m.muro(f, 0, L, ZA - .7, ZA, (), BL, C_BL, orla=0)
    m.cornisa(f, 0, L, ZA - .75, CORNISA, .75, .65, BL, "#e6e4dd", dentellon=.14, mensula=.9)
    m.caja(f, 0, L, ZA - .1, ZA + .55, -.35, -.02, BL, "#dcdad2", sin=("abajo",))
    m.bajante(f, L - .12, Z0 + .2, Z0 + 4.7, "c_pintura", "#b9b6ad")
    chorreon(m, f, 0, L, Z0 - 1, Z0 + 1.6, .25)
    chorreon(m, f, 0, L, Z6 - 2.0, Z6 - .4, .15)
    for b in F:
        chorreon(m, f, 0, L, b - .9, b, .07)
    # medianeras lisas y patios de luces (la de levante asoma sobre el garaje)
    def med(p0, p1, z1, ventanas=False):
        a, b = XY(*p0), XY(*p1)
        g = Marco.entre(a, b, 0.0)
        l = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        hs = [Hueco(x, z, 1.0, 1.7, prof=.15) for z in (Z0 + 6, Z0 + 10, Z0 + 14, Z0 + 18, Z0 + 22) for x in np.arange(1.6, l - 1.0, 3.0)] if ventanas else []
        m.muro(g, 0, l, base_de(p0, p1), z1, hs, BL, "#dad8d0", orla=0, cortes_a=np.arange(4, l, 4), cortes_b=(Z0 + 8, z1 - 2))
        for h in hs:
            luna(m, g, h, "#55524c", None, 0)
    z1 = ZA + .1
    # recorrido horario visto desde arriba: cada paño mira hacia fuera
    med((73.85, -48.4), (73.85, -32.5), z1)
    med((73.85, -32.5), (69.0, -32.5), z1, True)
    med((69.0, -32.5), (69.0, -20.9), z1, True)
    med((69.0, -20.9), (73.85, -20.9), z1, True)
    med((73.85, -20.9), (73.85, -11.85), z1)
    med((51.8, -11.85), (51.8, -20.9), z1)
    med((51.8, -20.9), (56.9, -20.9), z1, True)
    med((56.9, -20.9), (56.9, -32.5), z1, True)
    med((56.9, -32.5), (51.8, -32.5), z1, True)
    med((51.8, -32.5), (51.8, -48.4), z1)
    med((51.8, -48.4), (73.85, -48.4), z1, True)
    prisma_st(m, [(51.9, -12.2), (73.7, -12.2), (73.7, -20.9), (69, -20.9), (69, -32.5), (73.7, -32.5), (73.7, -48.3), (51.9, -48.3), (51.9, -32.5), (56.9, -32.5), (56.9, -20.9), (51.9, -20.9)],
              ZA - .5, ZA - .2, "c_cubierta", None)
    prisma_st(m, [(60, -24), (66, -24), (66, -30), (60, -30)], ZA - .2, ZA + 2.4, BL, "#cfccc2")
    with m.en(0, 1):
        for s, t in ((55, -15), (70, -17), (60, -40)):
            f_ = norte(s, t)
            m.caja(f_, -.5, .5, ZA - .2, ZA + 1.3, -.4, .4, "c_ladrillo_pintado", "#b5aea0", sin=("abajo",))


PIE_ = "c_piedra"


# ================================================================ garaje 1045
def garaje(pz):
    m = pz.malla("garaje1045")
    f = norte(105.8, -11.8)                  # a = 105,8 - s ; 32 m
    L = 31.95
    HO, C_HO = "c_prefabricado", "#c4bcad"
    Z0 = suelo(90, -11.0)
    za, zb, zc, zt = Z0 + 2.75, Z0 + 4.15, Z0 + 6.85, Z0 + 7.55
    base = base_de((74, -12), (106, -12))
    boca = [(1.0, 15.4), (16.2, 30.9)]
    for a0, a1 in ((0, 1.0), (15.4, 16.2), (30.9, L)):
        m.caja(f, a0, a1, base, za, -.9, 0, HO, C_HO, sin=("abajo", "arriba"))
    # boca: interior en sombra con pilares, rampa y luces
    for a0, a1 in boca:
        m.plano(f, a0, a1, base, za, -7.5, "c_hormigon", "#4a4844")
        m.cuad([f.p([a0, a1, a1, a0], [suelo(105.8 - a0, -11.3) + .01, suelo(105.8 - a1, -11.3) + .01, suelo(105.8 - a1, -11.3) - .1, suelo(105.8 - a0, -11.3) - .1], [0, 0, -7.5, -7.5])], "c_hormigon", "#55524c", marco=f)
        m.tapa(f, [(a0, -7.5), (a1, -7.5), (a1, 0), (a0, 0)], za, "c_hormigon", "#8a867c", abajo=True)
        for a in np.linspace(a0, a1, 4)[1:-1]:
            m.caja(f, a - .18, a + .18, base, za, -4.2, -3.8, "c_hormigon", "#9a958a", sin=("abajo", "arriba"))
        with m.en(0, 1):
            for a in np.arange(a0 + 1.2, a1 - 1, 3.2):
                m.caja(f, a, a + 1.3, za - .07, za - .01, -2.4, -2.1, "c_pintura", "#e9e6d0", sin=())
    for a in (1.05, 15.3, 16.3, 30.8):
        with m.en(0, 1):
            g = suelo(105.8 - a, -11.3)
            m.barras(f.p(a, g - .1, .12), f.p(a, g + .8, .12), .16, "c_pintura", "#c9a227", 8)
    # banda corrida de las letras (carteles pone GARAGE a +3,3)
    m.muro(f, 0, L, za, zb, (), HO, C_HO, orla=0, cortes_a=np.arange(1.33, L, 1.33))
    with m.en(0):
        x = np.arange(0, L, 1.33)
        m.cajas(f, np.column_stack([x, x + .012, np.full(len(x), za), np.full(len(x), zb), np.zeros(len(x)), np.full(len(x), .004)]), HO, "#8d877a")
    m.caja(f, -.02, L + .02, za - .08, za + .02, -.5, .05, HO, "#b4ac9d", sin=())
    m.caja(f, -.02, L + .02, zb, zb + .12, -.6, .1, HO, "#cbc4b5", sin=())
    # jardinera y lamas
    m.plano(f, 0, L, zb, zc, -.85, "c_hormigon", "#4a4844")
    for a0, a1 in ((0, .9), (L - .9, L)):
        m.caja(f, a0, a1, zb + .1, zc, -.85, 0, HO, C_HO, sin=("atras", "abajo"))
    x = np.arange(1.35, L - 1.1, .82)
    m.cajas(f, np.column_stack([x, x + .46, np.full(len(x), zb + .1), np.full(len(x), zc), np.full(len(x), -.85), np.full(len(x), -.12)]), HO, "#cac3b4", sin=("atras", "arriba", "abajo"), bisel=.02)
    m.muro(f, 0, L, zc, zt, (), HO, C_HO, orla=0)
    m.caja(f, -.03, L + .03, zt, zt + .14, -.45, .12, HO, "#d0c9ba", sin=())
    with m.en(0):
        r = np.random.default_rng(6)
        n = 500
        a = r.uniform(1.0, L - 1.2, n)
        a = a[np.sin(a * 1.9) + np.sin(a * .7) > .5]
        k = len(a)
        b = zb + .1 + r.uniform(0, .28, k)
        c = r.uniform(-.35, -.02, k)
        m.cuad(np.stack([f.p(a, b, c), f.p(a + .07, b + .02, c + .03), f.p(a + .08, b + .1, c + .05), f.p(a, b + .08, c)], 1), "masonic_hiedra", "#56663a", marco=f)
    chorreon(m, f, 0, L, zc - 1.3, zc + .1, .22)
    chorreon(m, f, 0, L, Z0 - 2, Z0 + .9, .35)
    chorreon(m, f, 0, L, za, za + .5, .15)
    # costados y cubierta
    prisma_st(m, [(73.95, -19.3), (105.75, -19.3), (105.75, -56.0), (73.95, -56.0)], base_de((74, -56), (106, -56), (90, -30)), zt - .7, HO, "#bbb4a6")
    for s in (73.95, 105.75):
        prisma_st(m, [(s - .05, -12.6), (s + .05, -12.6), (s + .05, -19.3), (s - .05, -19.3)], za, zt, HO, C_HO)
    with m.en(0, 1):
        for s in (80, 92, 100):
            g = norte(s, -30)
            m.caja(g, -1, 1, zt - .7, zt + .4, -1, 1, "c_acero", "#8f918d", sin=("abajo",))


# ================================================================ 1021
def c1021(pz):
    """Casa de Herbert Law (1911). Sin foto de la fachada: frente clásico sobrio de un solo eje ancho (dudoso)."""
    m = pz.malla("california1021")
    f = norte(110.8, -11.75)                 # a = 110,8 - s ; 5 m
    L = 5.0
    S, C = "c_piedra", "#cdc3ae"
    Z0 = suelo(108.2, -11.0)
    F = [Z0 + 4.0, Z0 + 7.6, Z0 + 10.6]
    ZT = Z0 + 13.0
    puerta = Hueco(3.55, suelo(107.2, -11.2), 1.3, 3.2, flecha=.65, prof=.45)
    vent = Hueco(1.45, Z0 + 1.0, 1.4, 2.3, flecha=.7, prof=.28)
    H = [Hueco(a, F[0] + .25, 1.1, 2.6, prof=.22) for a in (1.45, 3.55)] + [Hueco(a, F[1] + .45, 1.05, 2.0, prof=.2) for a in (1.45, 3.55)] + [Hueco(a, F[2] + .3, 1.0, 1.5, prof=.2) for a in (1.45, 3.55)]
    base = base_de((106, -12), (111, -12))
    m.muro(f, 0, L, base, F[0], [puerta, vent], S, C, orla=0)
    m.sillares(f, 0, L, Z0 + .6, F[0] - .1, .45, 1.4, S, C, .035, .03, huecos=[puerta, vent], varia_=.03)
    m.puerta(f, puerta, 2, "#2e2a20", paneles=((.08, .4, 0), (.46, .94, 1)))
    m.ventana(f, vent, "abatible", "#2e2d29", paneles=(2, 3))
    with m.en(0, 1):
        reja(m, f, .8, 2.1, vent.b + .05, -.1, 1.3, lados=False)
    m.escalones(f, 2.8, 4.3, puerta.b - .3, puerta.b, .2, "c_granito", None, -.4, 2)
    for h in (puerta, vent):
        m.recercado(f, h, .2, .08, slot=S, color="#d8d0bd")
    m.caja(f, 0, L, base, Z0 + .6, 0, .08, "c_granito", "#8d877d")
    m.cornisa(f, 0, L, F[0] - .2, CORNISA, .4, .4, S, "#d8d0bd")
    m.muro(f, 0, L, F[0], ZT - .5, H, S, C, orla=0)
    for k, h in enumerate(H):
        m.ventana(f, h, "abatible" if k < 2 else "guillotina", "#e2ddd0", paneles=(1, 3) if k < 2 else (2, 1))
        m.recercado(f, h, .14, .06, slot=S, color="#dcd4c1")
        m.alfeizar(f, h, S, "#c5bba6")
        if k < 2:
            m.fronton(f, h.a - .78, h.a + .78, h.b + h.h + .28, .42, S, "#dcd4c1", .16, .12, curvo=False)
    reja(m, f, .6, 4.4, F[0] + .22, .34, .95)
    m.caja(f, .5, 4.5, F[0] + .08, F[0] + .22, 0, .42, S, "#d8d0bd", sin=("atras",), bisel=.03)
    for a in (.8, 2.5, 4.2):
        mensula(m, f, a, F[0] + .08, .35, .38, .16, "#d8d0bd")
    for a0, a1 in ((0, .32), (L - .32, L)):
        m.pilastra(f, a0, a1, F[0] + .2, F[2] - .2, .07, S, "#d5cdba", .3, .35)
    m.moldura(f, 0, L, F[2] - .12, IMPOSTA, .16, .2, S, "#d8d0bd")
    m.muro(f, 0, L, ZT - .5, ZT, (), S, C, orla=0)
    m.cornisa(f, 0, L, ZT - .55, CORNISA, .6, .55, S, "#dcd4c1", dentellon=.11)
    m.balaustrada(f, 0, L, ZT + .02, .85, .22, S, "#cfc6b2", c=-.15, grueso=.2, pedestales=2.5)
    m.bajante(f, .12, Z0 + .1, ZT - .6, "c_pintura", "#8d877a")
    chorreon(m, f, 0, L, Z0 - 1, Z0 + 1.1, .3)
    chorreon(m, f, 0, L, F[0] - 1.4, F[0] - .2, .18)
    prisma_st(m, [(106.0, -12.2), (110.6, -12.2), (110.6, -30.4), (106.0, -30.2)], base_de((106, -30), (111, -30)), ZT - .1, "c_estuco", "#b9b2a2")


# ================================================================ The Morsehead
CR, C_CR = "c_estuco", "#d6c0a8"
AD, C_AD = "c_piedra", "#dccbb4"


def frente_curvo(L, bahias, c0, c1, n=7):
    """Planta (a, c) de una fachada con miradores curvos: c0 = paño, c1 = lo que salen. Devuelve los tramos [(p0, p1, tipo)]."""
    pts = [(0.0, c0, "p")]
    for x0, x1 in bahias:
        pts.append((x0, c0, "b"))
        for k in range(1, n):
            u = k / n
            pts.append((x0 + (x1 - x0) * u, c0 + (c1 - c0) * math.sin(math.pi * u) ** .55, "b"))
        pts.append((x1, c0, "p"))
    pts.append((L, c0, "p"))
    return [((a, c), (a2, c2), t) for (a, c, t), (a2, c2, _) in zip(pts[:-1], pts[1:]) if a2 - a > .02]


def guirnalda(m, f, a, b, w, color):
    with m.en(0):
        t = np.linspace(0, 1, 7)
        arriba = [(a - w / 2 + w * u, b - .22 * math.sin(math.pi * u) + .03 + .05 * math.sin(math.pi * u)) for u in t]
        abajo = [(a - w / 2 + w * u, b - .22 * math.sin(math.pi * u) - .03 - .08 * math.sin(math.pi * u)) for u in t]
        placa(m, f, abajo + arriba[::-1], 0, .07, AD, color)
        disco(m, f, a, b + .05, .15, 0, .09, AD, color, 10)
        for l in (-1, 1):
            placa(m, f, [(a + l * w / 2 - .04, b), (a + l * w / 2 + .04, b), (a + l * w / 2, b - .4)], 0, .05, AD, color)


def fachada_morse(m, f, L, bahias, c0, c1, suelo_de, base, portal=None):
    Z0 = suelo_de(L / 2)
    Z1 = 92.6                                  # imposta sobre la planta baja
    PIS = [Z1 + .2 + 3.55 * i for i in range(6)]
    ZK = PIS[-1] + 3.55                        # cornisa principal (~114,1)
    tramos = frente_curvo(L, bahias, c0, c1)
    camino = [tramos[0][0]] + [t[1] for t in tramos]

    def marco(p0, p1):
        P0, P1 = f.p(p0[0], 0, p0[1]), f.p(p1[0], 0, p1[1])
        return Marco(P0, P1 - P0), float(np.linalg.norm(P1 - P0))
    # qué ventanas lleva cada tramo
    ejes = []
    planos = [t for t in tramos if t[2] == "p"]
    for p0, p1, _ in planos:
        w = p1[0] - p0[0]
        n = max(0, int(w / 2.7)) if w > 1.6 else 0
        for i in range(n):
            ejes.append((p0, p1, (i + .5) * w / n, 1.25))
    for x0, x1 in bahias:
        bt = [t for t in tramos if t[2] == "b" and x0 - .01 <= t[0][0] < x1 - .01]
        for k in (1, 3, 5):
            p0, p1, _ = bt[k]
            _, l = marco(p0, p1)
            ejes.append((p0, p1, l / 2, min(.82, l - .14)))
    for p0, p1, tipo in tramos:
        g, l = marco(p0, p1)
        mios = [(x, w) for q0, q1, x, w in ejes if q0 == p0]
        med = p0[0] + (p1[0] - p0[0]) / 2
        bajos = []
        if tipo == "p":
            for x, w in mios:
                gz = suelo_de(p0[0] + x)
                es = portal is not None and abs(p0[0] + x - portal) < 1.6
                bajos.append(Hueco(x, gz + (.02 if es else .9), 1.7 if es else 1.35, Z1 - .9 - gz - (.02 if es else .9), flecha=.6, prof=.45 if es else .28))
        else:
            for x, w in mios:
                gz = suelo_de(med)
                bajos.append(Hueco(x, gz + .9, w, Z1 - 1.1 - gz - .9, flecha=w / 2, prof=.2))
        m.muro(g, 0, l, base, Z1, bajos, CR, "#d0bca4", orla=0)
        m.sillares(g, 0, l, Z0 + .7, Z1 - .2, .46, 1.6, CR, "#d3bfa6", .045, .05, huecos=bajos, traba=False, varia_=.02)
        for h in bajos:
            if h.b < suelo_de(p0[0] + h.a) + .3:
                m.puerta(g, h, 2, "#3a281c", paneles=((.08, .36, 0), (.42, .95, 1)))
                m.recercado(g, h, .28, .14, slot=AD, color=C_AD)
                guirnalda(m, g, h.a, h.b + h.h + .45, 1.5, C_AD)
            else:
                m.ventana(g, h, "abatible", "#e3dccd", paneles=(1, 2))
                m.recercado(g, h, .14, .07, slot=AD, color=C_AD)
                with m.en(0, 1):
                    reja(m, g, h.a - h.w / 2 + .02, h.a + h.w / 2 - .02, h.b + .02, -.1, 1.1, "#2a2a28", lados=False)
        H = [Hueco(x, b + (.15 if j == 0 else .55), w, 2.75 if j == 0 else 2.2, prof=.22, flecha=(w / 2 if j == 5 else (.18 if j == 0 else 0))) for j, b in enumerate(PIS) for x, w in mios]
        m.muro(g, 0, l, Z1, ZK, H, CR, C_CR, orla=0, cortes_b=PIS)
        for h in H:
            j = int((h.b - Z1) / 3.55)
            m.ventana(g, h, "abatible" if j == 0 else "guillotina", "#e8e2d3", paneles=(1, 3) if j == 0 else (2, 1), paneles_abajo=None if j == 0 else (1, 1))
            m.recercado(g, h, .12, .06, slot=AD, color=C_AD, hasta_abajo=True)
            if j > 0:
                m.alfeizar(g, h, AD, C_AD, .08, .1, .06)
            if tipo == "p":
                if j in (0, 1, 3):
                    m.cornisa(g, h.a - h.w / 2 - .26, h.a + h.w / 2 + .26, h.b + h.h + .34, CORNISA, .24, .22, AD, C_AD)
                    for d in (-1, 1):
                        mensula(m, g, h.a + d * (h.w / 2 + .13), h.b + h.h + .34, .18, .34, .11, C_AD)
                    guirnalda(m, g, h.a, h.b + h.h + .24, h.w * .75, C_AD)
                elif j == 2:
                    m.fronton(g, h.a - h.w / 2 - .28, h.a + h.w / 2 + .28, h.b + h.h + .3, .5, AD, C_AD, .18, .13, curvo=True)
                else:
                    guirnalda(m, g, h.a, h.b + h.h + .42, h.w, C_AD)
            elif j in (0, 2, 4):
                guirnalda(m, g, h.a, h.b + h.h + .28, h.w * .8, C_AD)
        chorreon(m, g, 0, l, Z0 - 2, Z0 + 1.2, .25, -.5, .3)
        chorreon(m, g, 0, l, ZK - 1.4, ZK - .2, .2, -.5, .3)
    # molduras que siguen la planta curva
    for b, per, v, a, col in ((Z1 - .25, CORNISA, .5, .45, C_AD), (PIS[1] - .1, IMPOSTA, .14, .22, C_AD), (PIS[5] - .2, CORNISA, .34, .36, C_AD)):
        m.moldura(f, 0, L, b, per, v, a, AD, col, camino=camino)
    m.cornisa(f, 0, L, ZK - .15, CORNISA, .85, .85, AD, C_AD, camino=camino)
    # dentellones y ménsulas de la cornisa principal, balaustrada baja y balcones curvos
    for p0, p1, tipo in tramos:
        g, l = marco(p0, p1)
        with m.en(0):
            m.dentellones(g, 0, l, ZK - .08, .12, .16, .26, AD, C_AD)
        with m.en(0, 1):
            for x in np.arange(.3, l, .85):
                mensula(m, g, float(x), ZK + .2, .55, .42, .14, C_AD)
    for x0, x1 in bahias:
        bt = [t for t in tramos if t[2] == "b" and x0 - .01 <= t[0][0] < x1 - .01]
        for j in (0, 1, 3, 5):
            b = PIS[j] - (.02 if j else .05)
            for k, (p0, p1, _) in enumerate(bt):
                g, l = marco(p0, p1)
                m.caja(g, -.14, l + .14, b - .2, b, -.05, .5, AD, "#d8c6ae", sin=("atras",))
                if j == 0:
                    m.balaustrada(g, 0, l, b, .95, .22, AD, C_AD, c=.36, grueso=.18)
                else:
                    reja(m, g, -.05, l + .05, b, .42, .95, "#242424", volutas=False, lados=False)
                if k in (1, 5):
                    mensula(m, g, l / 2, b - .2, .42, .6, .2, C_AD)
    for p0, p1, x, w in ejes:
        g, l = marco(p0, p1)
        if abs(c1 - p0[1]) > 0 and p0[1] == c0 and p1[1] == c0:
            b = PIS[0] - .05
            m.caja(g, x - .95, x + .95, b - .18, b, 0, .55, AD, "#d8c6ae", sin=("atras",), bisel=.03)
            m.balaustrada(g, x - .9, x + .9, b, .95, .22, AD, C_AD, c=.42, grueso=.18)
            for d in (-.7, .7):
                mensula(m, g, x + d, b - .18, .46, .55, .18, C_AD)
            reja(m, g, x - .72, x + .72, PIS[3] + .5, .2, .9, "#242424", volutas=False)
    # ático, cornisa de remate y mansarda de pizarra con lucernas
    for p0, p1, tipo in tramos:
        g, l = marco(p0, p1)
        m.muro(g, 0, l, ZK, ZK + 1.6, (), CR, C_CR, orla=0)
        if l > 1.0:
            m.caja(g, .2, l - .2, ZK + .9, ZK + 1.4, 0, .05, AD, "#d3c0a6", bisel=.015)
    m.moldura(f, 0, L, ZK + 1.55, CORNISA, .42, .4, AD, C_AD, camino=camino)
    zm, zr = ZK + 1.9, ZK + 5.0
    m.cuad([f.p([.3, L - .3, L - 1.6, 1.6], [zm, zm, zr, zr], [c0 - .35, c0 - .35, c0 - 2.0, c0 - 2.0])], "c_pizarra", "#55565c", marco=f)
    for p0, p1, tipo in tramos:
        m.tapa(f, [(p0[0], c0 - .6), (p1[0], c0 - .6), p1, p0], ZK + 1.9, "c_cubierta", None)
    for x in np.arange(2.4, L - 2.0, 3.4):
        g = f.mueve(0, 0, c0 - .7)
        h = Hueco(float(x), zm + .5, .85, 1.3, flecha=.42, prof=.12)
        m.muro(g, x - .72, x + .72, zm, zm + 2.15, [h], AD, "#d3c0a6", orla=0)
        luna(m, g, h, "#e6e0d0", None, 1)
        m.fronton(g, x - .78, x + .78, zm + 2.15, .5, AD, C_AD, .14, .12, curvo=True)
        for d in (-.72, .72):
            m.cuad([g.p([x + d] * 4, [zm, zm, zm + 2.15, zm + 2.15], [0, -.9, -.9, 0])[::(1 if d > 0 else -1)]], "c_pizarra", "#4d4e54", marco=g)
        m.cuad([g.p([x - .72, x + .72, x + .72, x - .72], [zm + 2.15, zm + 2.15, zm + 2.3, zm + 2.3], [0, 0, -1.1, -1.1])], "c_pizarra", "#4d4e54", marco=g)
    with m.en(0, 1):
        for x in np.arange(.5, L, 2.7):
            m.torno(f.p(float(x), ZK + 1.95, c0 - .05), [(.16, 0), (.08, .1), (.22, .36), (.2, .48), (.07, .6), (.1, .7), (0, .82)], AD, C_AD, 9)
    return zr


def morsehead(pz):
    m = pz.malla("morsehead")
    # California: a = 136,5 - s
    f = norte(136.5, -11.75)
    L = 25.7
    base = base_de((111, -11), (137, -11))
    de = lambda a: suelo(136.5 - a, -10.3)
    bahias = [(1.5, 7.4), (18.3, 24.2)]
    zr = fachada_morse(m, f, L, bahias, 0.0, 1.4, de, base, portal=12.85)
    # Mason (levante): a = metros desde t = -31,2 hacia California
    e = Marco.calle(135.55, -31.2, 0.0, "este")
    LE = 19.45
    base = base_de((137, -31), (137, -12))
    fachada_morse(m, e, LE, [(1.3, 7.2), (12.3, 18.2)], 0.0, 1.25, lambda a: suelo(137.0, -31.2 + a), base)
    # costado de poniente y fondo: paños con ventanas sencillas
    for p0, p1 in (((110.85, -11.75), (110.85, -31.2)), ((110.85, -31.2), (135.55, -31.2))):
        g = Marco.entre(XY(*p0), XY(*p1), 0.0)
        l = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        hs = [Hueco(float(x), b, 1.1, 1.9, prof=.16) for b in (93.6 + 3.55 * np.arange(6)) for x in np.arange(2.2, l - 1.2, 3.4)]
        m.muro(g, 0, l, base_de(p0, p1), 115.6, hs, CR, "#cbb8a0", orla=.15)
        for h in hs:
            luna(m, g, h, "#e3dccd", "#cfbda4", 0)
        m.cornisa(g, 0, l, 113.9, CORNISA, .4, .5, AD, C_AD)
    prisma_st(m, [(111.2, -13.5), (134.6, -13.5), (134.6, -30.9), (111.2, -30.9)], 115.5, 116.0, "c_cubierta", None)
    prisma_st(m, [(116, -18), (132, -18), (132, -29), (116, -29)], 116.0, 120.0, CR, "#c6b39a")
    with m.en(0, 1):
        for s, t in ((113, -16), (113, -27), (130, -15), (121, -15)):
            g = norte(s, t)
            m.caja(g, -.55, .55, 116, 120.3, -.45, .45, "c_ladrillo_pintado", "#c2ad94", sin=("abajo",))
            m.caja(g, -.65, .65, 120.3, 120.5, -.55, .55, "c_piedra", "#b9aa92", sin=())
