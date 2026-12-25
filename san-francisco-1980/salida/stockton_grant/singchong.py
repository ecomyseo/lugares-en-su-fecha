"""Sing Chong (1908): ladrillo crema, torre de esquina con tres tejados, aleros rojos curvos y escalera de incendios verde agua."""
from base import *  # noqa: F403

LAD, OCRE, ROJO, AGUA = "#e0d3b0", "#b98d3e", "#8f302c", "#86ab9c"
EST = Estilo(teja="#bcae92", canto="#8c2c34", sofito="#8b3039", can="#6f8d8b", lima="#96323a", punta="#8c2c34")
BID = "0007662"
# cotas absolutas
F2, F3, F4 = (33.9, 2.35), (38.2, 2.45), (42.35, 2.25)
Z_DRAG, Z_TM, Z_TECHO = 45.7, 47.55, 47.4
Z_TORRE = 48.45
TORRE = (570.55, 575.8, 13.6, 19.3)          # s0, s1, t0, t1


def ventana(m, c, h, cuerpos=(1, 1), transom=True):
    # Sing Chong hacia 1979-1981: carpintería de aluminio claro en la última planta, madera oscura en la tercera y roja abajo
    color, filete = ("#a9bcc0", "#b9a681") if h.b >= F4[0] - .01 else ("#3e2a25", "#b9a681") if h.b >= F3[0] - .01 else (ROJO, OCRE)
    vent(m, c.f, h, "abatible" if h.w < 1.6 else "fija", color=color, cuerpos=cuerpos if h.w >= 1.6 else None, montante=h.h * .26 if transom else 0,
              paneles=(2, 2) if h.w < 1.6 else (1, 1))
    with m.en(0):
        m.recercado(c.f, h, .06, .025, LISO, "c_pintura", filete, hasta_abajo=True)
    m.alfeizar(c.f, h, "c_ladrillo_crema", "#cabb99", orejas=.1)
    if m.azar.random() < .5:
        chorreton(m, c.f, h.a, h.w, h.b - .1, .9, "c_ladrillo_crema", LAD, .2)


def pano_hundido(m, c, a0, a1, z0, z1):
    """Recuadro del escudo: resalte de ladrillo alrededor (las letras y los dragones los pone «carteles»)."""
    with m.en(0, 1):
        m.cajas(c.f, [(a0, a1, z1, z1 + .09, 0, .04), (a0, a1, z0 - .09, z0, 0, .04), (a0 - .09, a0, z0 - .09, z1 + .09, 0, .04), (a1, a1 + .09, z0 - .09, z1 + .09, 0, .04)],
                "c_ladrillo_crema", "#cebf9b")


def cara_california(m, c):
    f = c.f
    lista = []        # (Hueco, cuerpos, transom)

    def pon(q, w, z, h, cuerpos=(1, 1), tr=True, prof=.2):
        if c.cabe(q, w / 2) and z > c.suelo_en(c.a(q)) + .2:
            lista.append((Hueco(c.a(q), z, w, h, prof=prof), cuerpos, tr))
    # cuerpo oeste (portada con su alero propio)
    pon(552.8, 2.4, *F3, (1, 2, 1))
    pon(552.8, 2.4, *F4, (1, 2, 1), False)
    # tramo central según la foto de 1979-1981: ventanas anchas de tres hojas y, junto a la torre, el hueco estrecho de la escalera
    # de incendios (al oeste de s 558 la foto no alcanza: se deja la ventana estrecha)
    for q, w, cu in ((556.6, 1.15, (1, 1)), (560.2, 2.0, (1, 2, 1)), (565.3, 2.0, (1, 2, 1)), (569.7, .9, (1, 1))):
        pon(q, w, *F3, cu)
        pon(q, w, *F4, cu, tr=False)
    # cuerpo de la torre
    pon(573.2, 3.1, F3[0], 3.0, (1, 2, 1))
    pon(573.2, 3.1, *F4, (1, 2, 1))
    pon(573.2, 3.1, F2[0] - .2, F2[1] + .2, (1, 1, 1), False)
    H = [h for h, _, _ in lista]
    # ventanal corrido del restaurante
    resto = []
    for q0, q1 in ((555.7, 562.1), (562.4, 569.8)):
        if c.cabe(q0, 0) and c.cabe(q1, 0):
            a0, a1 = c.a(q0), c.a(q1)
            h = Hueco((a0 + a1) / 2, F2[0], a1 - a0, F2[1], prof=.25)
            resto.append(h)
    # portada del restaurante (alta, oscura, con su escalera dentro)
    portada = []
    if c.cabe(552.8, 1.3):
        a = c.a(552.8)
        g = c.suelo_en(a)
        portada.append(Hueco(a, g - .05, 2.5, F2[0] + F2[1] - g + .05, prof=.55))
    sot = []
    for q in (560.0, 565.2):
        if c.cabe(q, .6):
            a = c.a(q)
            g = c.suelo_en(a)
            if 33.1 - g > 1.2:
                sot.append(Hueco(a, max(g + .55, 31.2), 1.15, min(1.25, 33.2 - max(g + .55, 31.2)), prof=.25))
    lienzo(m, c, Z_TECHO, "c_ladrillo_crema", LAD, [(h, 0) for h in H + resto + portada + sot])
    for h, cu, tr in lista:
        ventana(m, c, h, cu, tr)
    for h in resto:
        m.escaparate(f, h, color="#7c2b2a", lunas=max(2, round(h.w / 1.6)), zocalo=0, montante=.55, cortina=("visillo", .25))
        m.alfeizar(f, h, "c_pintura", "#9a5a62", alto=.16, vuelo=.1)
    for h in portada:
        m.puerta(f, Hueco(h.a, h.b + .02, 2.3, 2.9, prof=.02), hojas=2, color="#6f1f1c", c=-.52, montante=.4)
        m.plano(f, h.a - 1.25, h.a + 1.25, h.b + 2.92, h.b + h.h, -.52, "c_pintura", "#6f201d")
        m.escalones(f, h.a - 1.2, h.a + 1.2, h.b - .3, h.b + .04, .28, "c_granito", "#8f8a80", c0=-.5, n=2)
    for h in sot:
        vent(m, f, h, "fija", color="#4a3b34")
        with m.en(0):
            m.verja(f, h.a - h.w / 2 + .03, h.a + h.w / 2 - .03, h.b + .02, h.h - .1, .13, .02, color="#24211f", c=-.02, puntas=False)
    # impostas de ladrillo en resalte
    for z, v in ((33.2, .13), (37.35, .07), (41.45, .07)):
        m.moldura(f, 0, c.L, z, IMPOSTA, v, .24, "c_ladrillo_crema", "#bfac86")
    # cuerpos extremos: recuadros de los escudos y sus aleros
    if c.cabe(552.8, 1.3):       # el cuerpo del extremo oeste mide 3,06 m: los aleros vuelan por los costados
        a = c.a(552.8)
        pano_hundido(m, c, a - 1.3, a + 1.3, 44.75, 46.75)
        alero(m, f, a - 1.65, a + 1.65, 41.45, .95, .55, EST, ing=(False, False), alza=.42)
        lienzo(m, Cara(f.mueve(a - 1.53, 0, .001), 3.06), 49.5, "c_ladrillo_crema", LAD, z0=Z_TECHO)
        alero(m, f, a - 1.55, a + 1.55, 48.75, 1.15, .85, EST, ing=(False, False), alza=.6)
    if c.cabe(573.2, 1.8):
        a = c.a(573.2)
        pano_hundido(m, c, a - 1.75, a + 1.75, 44.85, 46.75)
    # alero largo del tramo central
    if c.cabe(562.0, 2.0):
        a0, a1 = c.a(556.3), min(c.a(569.9), c.L - .05)
        alero(m, f, a0, a1, 45.55, 1.15, .95, EST, ing=(False, False), alza=.55)
    zocalo(m, c, "c_ladrillo_crema", "#a2906c", .45, .05)
    suciedad(m, c, 1.5, .28)


def entrada_museo(m, c, puertas):
    """Esquina de Grant: zócalo de azulejo rojo con llaga negra, pilastra con el cartel rojo vertical (las letras son de «carteles»),
    puertas retranqueadas y cuatro vitrinas altas de las figuras (fotos de 1979 y 1982)."""
    f = c.f
    for h in puertas:
        m.puerta(f, Hueco(h.a, h.b + .02, h.w - .2, 2.45, prof=.02), hojas=2, color="#2a1d18", c=-.86, montante=.3)
        m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b + 2.47, h.b + h.h, -.84, "c_pintura", "#3a1512")
    for q in (14.2, 16.6, 18.75):                            # pilastras entre las puertas
        a = c.a(q)
        gg = c.suelo_en(a)
        m.caja(f, a - .28, a + .28, gg - .2, 33.0, 0, .07, "c_estuco", "#b9a47c", sin=("atras",), bisel=.015)
        m.plano(f, a - .3, a + .3, gg - .05, gg + .93, .072, "c_negro", "#141211")
        with m.en(0):                                        # azulejo rojo cuadrado del zócalo
            for i in range(4):
                for j in range(6):
                    x, y = a - .3 + .15 * i, gg + .02 + .15 * j
                    m.caja(f, x + .006, x + .144, y + .006, y + .144, .07, .085, "c_azulejo", varia("#8a2420", .13, m.azar), sin=("atras",))
        with m.en(1, 2):
            m.plano(f, a - .3, a + .3, gg, gg + .92, .085, "c_azulejo", "#84231f")
    a = c.a(14.2)
    gg = c.suelo_en(a)
    m.caja(f, a - .22, a + .22, gg + 1.0, gg + 2.85, .07, .11, "c_pintura", "#b02a1e", sin=("atras",), bisel=.01)
    with m.en(0, 1):
        m.aro(f, a - .19, a + .19, gg + 1.03, gg + 2.82, .022, .12, .11, "c_dorado", "#c9a23c")
    for q in (14.85, 16.05, 17.15, 18.35):                   # vitrinas estrechas e iluminadas
        a = c.a(q)
        gg = c.suelo_en(a)
        with m.en(0, 1):
            m.aro(f, a - .17, a + .17, gg + .75, gg + 2.45, .04, .05, -.02, "c_pintura", "#8a6a2a")
        m.plano(f, a - .13, a + .13, gg + .79, gg + 2.41, .012, "c_estuco", "#d9c9a0")
        with m.en(0):
            m.torno(f.p(a, gg + .85, .02), [(.02, 0), (.09, .1), (.05, .7), (.11, 1.05), (.03, 1.18), (.07, 1.3), (.02, 1.42)], "c_pintura",
                    str(m.azar.choice(["#5a2a30", "#2c3b52", "#4a4038", "#7a5a2a"])), 6, arco=(-90, 90), marco=f)
    a0, a1 = sorted((c.a(14.6), c.a(18.4)))
    g = c.suelo_en(c.L / 2)
    m.escalones(f, a0, a1, g - .5, g - .03, .25, "c_granito", "#7d766c", c0=-.9, n=1)


def cara_grant(m, c):
    f = c.f
    lista = []

    def pon(q, w, z, h, cuerpos=(1, 1), tr=True):
        if c.cabe(q, w / 2):
            lista.append((Hueco(c.a(q), z, w, h, prof=.2), cuerpos, tr))
    pon(16.45, 3.1, F3[0], 3.0, (1, 2, 1))
    pon(16.45, 3.1, *F4, (1, 2, 1))
    pon(16.45, 3.1, *F2, (1, 2, 1), False)
    for q in (20.7, 22.5, 24.3, 26.1):
        for z in (F3, F4):
            pon(q, 1.05, *z, tr=z is F3)
    pon(22.6, 5.0, *F2, (1, 1, 1), False)          # el ventanal ancho del restaurante sobre el museo (foto de 1979)
    pon(26.1, 1.05, *F2, tr=False)
    for z in (F2, F3, F4):
        pon(29.5, 2.7, *z, (1, 2, 1), z is F3)
    H = [(h, 0) for h, _, _ in lista]
    g = c.suelo_en(c.L / 2)
    museo = 13.0 < min(c.t0, c.t1) < 14.5 and c.L > 4      # el tramo de la esquina: entrada del museo de cera
    bajos = []
    n = 0 if museo else max(1, round(c.L / 3.6))
    for i in range(n):
        a0, a1 = c.L * i / n + .28, c.L * (i + 1) / n - .28
        if a1 - a0 > 1:
            gg = c.suelo_en((a0 + a1) / 2)
            bajos.append(Hueco((a0 + a1) / 2, gg + .02, a1 - a0, 33.0 - gg, prof=.35))
    puertas = []
    if museo:
        for q in (15.45, 17.75):
            a = c.a(q)
            gg = c.suelo_en(a)
            puertas.append(Hueco(a, gg + .02, 1.7, 33.0 - gg, prof=.9))
    lienzo(m, c, Z_TECHO, "c_ladrillo_crema", LAD, H + [(h, 0) for h in bajos + puertas])
    if museo:
        entrada_museo(m, c, puertas)
    for h, cu, tr in lista:
        ventana(m, c, h, cu, tr)
    for i, h in enumerate(bajos):
        m.escaparate(f, h, color=["#7c2b2a", "#3d3430", "#8a2c25"][i % 3], lunas=2, zocalo=.55, color_zocalo="#7a241f", montante=.6,
                     cortina=("nada", 0))
        with m.en(0):
            for k in range(9):                                       # género en el escaparate
                x = h.a - h.w / 2 + .2 + (h.w - .4) * m.azar.random()
                y = h.b + .62 + m.azar.choice([0, .55, 1.1])
                m.torno(f.p(x, y, -.55), [(.03, 0), (.14, .16), (.07, .34)], "c_pintura",
                        str(m.azar.choice(["#b8503a", "#3d6f6a", "#c9a23c", "#e6dfcd", "#2f4a6e"])), 5, marco=f)
            m.caja(f, h.a - h.w / 2, h.a + h.w / 2, h.b + .57, h.b + .61, -.75, -.4, "c_madera", "#4a3323")
    for z, v in ((33.2, .13), (37.35, .07), (41.45, .07)):
        m.moldura(f, 0, c.L, z, IMPOSTA, v, .24, "c_ladrillo_crema", "#bfac86")
    if c.cabe(16.45, 1.8):
        a = c.a(16.45)
        pano_hundido(m, c, a - 1.75, a + 1.75, 44.85, 46.75)
    if c.cabe(29.5, 2.0):
        a = c.a(29.5)
        pano_hundido(m, c, a - 1.65, a + 1.65, 44.75, 46.75)
        alero(m, f, a - 2.0, a + 2.0, 41.45, .95, .55, EST, ing=(False, False), alza=.42)
        lienzo(m, Cara(f.mueve(a - 2.3, 0, .001), 4.6), 49.5, "c_ladrillo_crema", LAD, z0=Z_TECHO)
        alero(m, f, a - 2.1, a + 2.1, 48.75, 1.15, .85, EST, ing=(False, False), alza=.6)
    if c.cabe(23.4, 3.0):
        alero(m, f, c.a(19.7), c.a(27.0), 45.55, 1.15, .95, EST, ing=(False, False), alza=.55)
        # balcones de hierro verde del tramo central
        with m.en(0, 1):
            for z in (F3[0] - .1, F4[0] - .1):
                a0, a1 = c.a(20.0), c.a(26.8)
                m.caja(f, a0, a1, z - .1, z, 0, .65, "c_pintura", AGUA)
                m.verja(f, a0, a1, z, .95, .14, .016, color="#24302d", c=.62, puntas=False)
    # toldillos granate sobre las ventanas de la segunda planta (foto de 1979)
    for q, w in ((16.45, 3.3), (22.6, 5.4), (26.1, 1.3)):
        if c.cabe(q, w / 2):
            a = c.a(q)
            m.toldo(f, a - w / 2, a + w / 2, F2[0] + F2[1] + .28, .6, .62, faldon=.18, color=str(m.azar.choice(["#6e2228", "#621d24", "#77262a"])))
    # faja negra de la tienda de novias (el rótulo es de «carteles»)
    if c.cabe(25.4, 1.6):
        a = c.a(25.4)
        m.caja(f, a - 1.6, a + 1.6, 32.35, 33.08, 0, .1, "c_pintura", "#171514", bisel=.015)
    zocalo(m, c, "c_granito", "#6d625a", .25, .05)
    suciedad(m, c, 1.4, .25)
    for _ in range(int(c.L * 1.6)):                          # chorretones bajo las impostas
        a = float(m.azar.uniform(.2, max(.21, c.L - .2)))
        chorreton(m, f, a, float(m.azar.uniform(.15, .7)), float(m.azar.choice([33.2, 37.35, 41.45])), 1.1, "c_ladrillo_crema", LAD, .35)


def torre(m):
    s0, s1, t0, t1 = TORRE
    xy = [geo.de_calle(s, t) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
    L = [Cara(f, l) for f, l in marcos_de(np.array(xy, float), 0.0)]
    # cuerpo de ladrillo que sobresale de la azotea hasta el primer tejado de la torre
    for c in L:
        lienzo(m, c, Z_TORRE, "c_ladrillo_crema", LAD, z0=Z_TECHO)
    for c in L:
        alero(m, c.f, 0, c.L, Z_TORRE, 1.25, .85, EST, dentro=.25, alza=.65)
    # tejados de los pisos 3 y 4 en las dos caras de la calle
    azotea(m, np.array(xy, float), Z_TORRE + .85, "#7a3338")
    # linterna abierta: basa, pies derechos, jabalcones y segundo tejado
    z = Z_TORRE + .8
    for c in L:
        a0, a1 = .55, c.L - .55
        m.caja(c.f, a0 - .1, a1 + .1, z, z + .28, -.6, -.45, "c_pintura", "#7d9a96", sin=())
        xs = np.linspace(a0, a1, 3)
        for x in xs:
            m.caja(c.f, x - .09, x + .09, z + .28, z + 2.35, -.62, -.44, "c_pintura", EST.can, sin=())
            with m.en(0, 1):
                for sg in (-1, 1):
                    if a0 - .1 < x + sg * .55 < a1 + .1:
                        m.barras(c.f.p([x], [z + 1.7], -.53), c.f.p([x + sg * .55], [z + 2.3], -.53), .08, "c_pintura", EST.can)
        m.caja(c.f, a0 - .15, a1 + .15, z + 2.3, z + 2.5, -.62, -.44, "c_pintura", EST.can, sin=())
        with m.en(0):
            m.verja(c.f, a0, a1, z + .28, .7, .2, .03, "c_pintura", "#6f8d8b", c=-.53, puntas=False)
        alero(m, c.f, .45, c.L - .45, z + 2.75, 1.25, .8, EST, dentro=.75, alza=.62)
    # remate: dado crema y tejadillo a cuatro aguas
    z2 = z + 3.45
    sm, tm = (s0 + s1) / 2, (t0 + t1) / 2
    q = [geo.de_calle(s, t) for s, t in ((sm - 1.15, tm - 1.15), (sm + 1.15, tm - 1.15), (sm + 1.15, tm + 1.15), (sm - 1.15, tm + 1.15))]
    R = [Cara(f, l) for f, l in marcos_de(np.array(q, float), 0.0)]
    for c in R:
        m.plano(c.f, 0, c.L, z2 - .4, z2 + .6, 0, "c_pintura", "#d5cfba")
        for x in (.08, c.L / 2, c.L - .08):
            m.caja(c.f, x - .07, x + .07, z2 + .6, z2 + 1.45, -.12, .02, "c_pintura", EST.can, sin=())
        alero(m, c.f, 0, c.L, z2 + 1.6, .8, 1.35, EST, dentro=1.1, alza=.55)
    cen = P(sm, tm, z2 + 2.95)
    m.torno(cen, [(.2, -.1), (.28, .1), (.12, .25), (.18, .42), (.06, .6), (.04, 1.0), (.01, 1.1)], "c_pintura", "#7d9a96", 10)
    # asta junto a la torre
    with m.en(0, 1):
        m.barras([P(sm, tm, z2 + 3.9)], [P(sm, tm, z2 + 4.9)], .06, "c_acero", "#8a8c8a", lados=6)


def construir(pz):
    m = ligera(pz, "sg_sing_chong")
    for c in caras(BID):
        if c.lado == "S" and c.L > .9:
            cara_california(m, c)
        elif c.lado == "E" and c.L > 2:
            cara_grant(m, c)
        else:
            H = huecos(c, [(q, 1.1) for q in (23.0, 27.0)], [(z, h, "v") for z, h in (F3, F4)], prof=.18) if c.lado == "W" else []
            lienzo(m, c, Z_TECHO, "c_ladrillo_crema", "#bfae8a", H)
            for h, _ in H:
                vent(m, c.f, h, "guillotina", color=ROJO)
    azotea(m, huella(BID), Z_TECHO - .35, "#8a8070", peto=.3, color_peto="#b7a887", casetas=((558.5, 27, 3.4, 3, 1.9), (566, 24, 1.8, 2.2, 1.3)))
    torre(m)
    # aleros de la torre sobre los pisos (dos caras de la calle)
    for c in caras(BID):
        if c.lado == "S" and c.cabe(573.2, 1.8):
            a = c.a(573.2)
            alero(m, c.f, a - 2.45, min(a + 2.55, c.L), 41.45, 1.0, .6, EST, ing=(False, True), alza=.5)
        if c.lado == "E" and c.cabe(16.45, 1.8):
            a = c.a(16.45)
            alero(m, c.f, max(a - 2.65, 0), a + 2.6, 41.45, 1.0, .6, EST, ing=(True, False), alza=.5)
    # escalera de incendios verde agua sobre California, entre el tramo central y la torre
    f = CAL(13.35)
    m.escalera_incendios(f, 564.6, 574.6, [F2[0] - .3, F3[0] - .2], vuelo=1.05, color=AGUA, suelta=False, slot="c_pintura")
    m.escalera_incendios(f, 567.0, 570.8, [F3[0] - .2, F4[0] - .2], vuelo=.9, color=AGUA, suelta=False, lado=-1, slot="c_pintura")
    m.bajante(f, 569.0, 33.0, 45.0, color="#8fa69a")
    return m
