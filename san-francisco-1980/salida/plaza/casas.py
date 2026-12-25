"""562-574 Grant (SG-012), 675 California (SG-014) y el cuerpo sur de Grant (SG-013)."""
from base import *  # noqa: F401,F403

ESTUCO, MOLDURA, CARP = "#948975", "#8b8270", "#3b332c"


def mancha(m, f, a, b0, b1, ancho, fuerza, color="#3c352a"):
    p0, p1 = f.p(a - ancho / 2, b0, -.6), f.p(a + ancho / 2, b1, .25)
    m.manchas((np.minimum(p0, p1), np.maximum(p0, p1)), fuerza, color, hacia_abajo=True)


def pano(m, f, w, b0, b1, huecos, slot="c_estuco_viejo", color=ESTUCO, fino=.45):
    with m.en(0):
        m.muro(f, 0, w, b0, b1, huecos, slot, color, cortes_a=np.arange(fino, w - .1, fino), cortes_b=np.arange(b0 + .5, b1, .55))
    with m.en(1, 2):
        m.muro(f, 0, w, b0, b1, huecos, slot, color, cortes_b=[b0 + 1.6, b1 - 1.6])


def ventanas_arco(m, f, hs, r):
    for h in hs:
        m.ventana(f, h, "guillotina", CARP, paneles=(1, 1), reparto=.46, marco=.065)
        m.alfeizar(f, h, "c_estuco", MOLDURA, vuelo=.09, alto=.1)
        m.recercado(f, h, .11, .04, slot="c_estuco", color=MOLDURA, hasta_abajo=True)
        mancha(m, f, h.a - .3, h.b - 1.3, h.b, .25, r.uniform(.2, .45))
        mancha(m, f, h.a + .35, h.b - 1.0, h.b, .2, r.uniform(.2, .45))


def roleos(m, f, a0, a1, b, c):
    """Volutas de la barandilla de los balcones."""
    for a in np.arange(a0 + .17, a1 - .1, .345):
        for k in (.18, .80):
            v = np.linspace(0, 3.6 * np.pi, 20)
            rr = .068 * (1 - v / (4.3 * np.pi))
            Q = f.p(a + rr * np.cos(v), b + k + rr * np.sin(v) * (1 if k < .5 else -1), c)
            m.barras(Q[:-1], Q[1:], .009, "c_hierro", "#17181a")


def grant562(pz):
    m = pz.malla("grant562")
    r = np.random.default_rng(562)
    z = acera(591.3, -10.4)
    f = Marco.calle(595.2, -10.65, z, "norte")                              # a=0 en el extremo este; 7,6 m al oeste hasta Grant
    W = 7.6
    alto = 13.72
    ventana = Hueco(2.1, 1.75, 1.25, 1.6, prof=.32)
    tienda = Hueco(5.35, .05, 2.75, 3.0, prof=.30)
    pisos = [Hueco(a, b, .86, h, flecha=.2, prof=.30) for b, h in ((5.2, 2.85), (9.1, 2.6)) for a in (1.55, 2.85, 4.15)]
    pano(m, f, W, -1.5, alto, [ventana, tienda, *pisos])
    m.ventana(f, ventana, "guillotina", CARP, paneles=(2, 1))
    m.alfeizar(f, ventana, "c_estuco", MOLDURA, vuelo=.12, alto=.13)
    m.escaparate(f, tienda, color="#2c2724", lunas=2, zocalo=.55, color_zocalo="#3a2426", montante=.45)
    ventanas_arco(m, f, pisos, r)
    # pilastra ancha de esquina e imposta doble
    for b0, b1, v in ((-1.5, 4.3, .13), (5.1, 12.45, .09)):
        m.caja(f, 6.78, 7.6, b0, b1, 0, v, "c_estuco_viejo", "#8f8572", bisel=.015)
    m.moldura(f, 0, W, 4.30, IMPOSTA, .16, .24, "c_estuco", MOLDURA, vueltas=(0, .3))
    m.moldura(f, 0, W, 4.78, IMPOSTA, .24, .32, "c_estuco", MOLDURA, vueltas=(0, .3))
    m.moldura(f, 0, W, 8.55, IMPOSTA, .07, .14, "c_estuco", MOLDURA)
    m.cornisa(f, 0, W, 12.45, CORNISA, .42, .55, "c_estuco", MOLDURA, vueltas=(0, .5), mensula=.95)
    m.moldura(f, 0, W, alto - .1, ALBARDILLA, .1, .14, "c_hormigon", "#7f786a", vueltas=(0, .3))
    # paño granate de lamas sobre el toldo (el toldo y sus letras son de «carteles»)
    for a in np.arange(4.05, 6.7, .165):
        m.caja(f, a, a + .12, 3.95, 4.28, 0, .06, "c_pintura", varia("#4a2029", .1, r), bisel=.01)
    m.caja(f, 4.0, 6.75, 3.1, 3.95, 0, .03, "c_pintura", "#3a1b22")
    # escalera de incendios: dos balcones de hierro negro y la escala recta
    m.escalera_incendios(f, .18, 5.0, [5.14, 9.04], vuelo=.95, color="#17181a", baranda=1.02, suelta=False)
    with m.en(0):
        roleos(m, f, .18, 5.0, 5.14, .935)
        roleos(m, f, .18, 5.0, 9.04, .935)
    with m.en(0, 1):
        for b in (5.14, 9.04):
            for a in (.4, 2.6, 4.75):                                       # ménsulas
                m.barras([f.p(a, b - .75, .02), f.p(a, b - .06, .02)], [f.p(a, b - .06, .85), f.p(a, b - .06, .85)], .035, "c_hierro", "#17181a")
            m.barras(f.p(.18, b + 1.02, .935), f.p(5.0, b + 1.02, .935), .045, "c_hierro", "#17181a")
        for a in (.62, 1.02):
            m.barras(f.p(a, 5.3, .10), f.p(a, 10.1, .10), .032, "c_hierro", "#1c1d1f")
        for b in np.arange(5.4, 9.0, .3):
            m.barras(f.p(.62, b, .10), f.p(1.02, b, .10), .018, "c_hierro", "#1c1d1f")
    m.bajante(f, .09, -.1, 12.4, color="#5d584d")
    for a in r.uniform(.3, 7.4, 22):
        top = float(r.choice([4.3, 5.1, 9.0, 12.45, 13.2]))
        mancha(m, f, a, top - r.uniform(.8, 2.8), top, r.uniform(.15, .5), r.uniform(.18, .5))
    mancha(m, f, 3.8, -1.5, 1.0, 7.8, .5)

    # ---- fachada de Grant (oeste, 18 m): bajo comercial y dos pisos de ventanas de arco en grupos de tres
    g = Marco.calle(587.6, -10.65, z, "oeste")
    L = 17.95
    zg = lambda a: acera(587.3, -10.65 - a) - z
    locales = [Hueco(a, zg(a) + .05, 3.3, 3.0, prof=.3) for a in (2.6, 6.8, 11.0, 15.4)]
    altas = [Hueco(c + d, b, .86, h, flecha=.2, prof=.28) for c in (4.5, 13.4) for d in (-1.35, 0, 1.35) for b, h in ((5.2, 2.75), (9.1, 2.6))]
    pano(m, g, L, -1.5, alto, [*locales, *altas], fino=.6)
    for i, h in enumerate(locales):
        m.escaparate(g, h, color=("#2c2724", "#4a2029", "#23352c", "#2c2724")[i], lunas=3, zocalo=.5, color_zocalo="#2e2a28")
    ventanas_arco(m, g, altas, r)
    for a0, a1 in ((0, .8), (8.7, 9.3), (17.2, 17.95)):
        m.caja(g, a0, a1, -1.5, 4.3, 0, .11, "c_estuco_viejo", "#8f8572", bisel=.015)
    for b, v, h_ in ((4.30, .16, .24), (4.78, .24, .32)):
        m.moldura(g, 0, L, b, IMPOSTA, v, h_, "c_estuco", MOLDURA)
    m.cornisa(g, 0, L, 12.45, CORNISA, .42, .55, "c_estuco", MOLDURA, mensula=.95)
    m.moldura(g, 0, L, alto - .1, ALBARDILLA, .1, .14, "c_hormigon", "#7f786a")
    for a in r.uniform(.3, 17.6, 30):
        top = float(r.choice([4.3, 9.0, 12.45, 13.2]))
        mancha(m, g, a, top - r.uniform(.8, 2.6), top, r.uniform(.2, .6), r.uniform(.15, .45))
    m.bajante(g, 17.7, zg(17.7), 12.4, color="#5d584d")
    # medianera este (por encima de 675) y trasera
    e = Marco.calle(595.2, -28.6, z, "este")
    pano(m, e, L, -1.5, alto, [], color="#857b69", fino=1.2)
    s_ = Marco.calle(587.6, -28.6, z, "sur")
    m.muro(s_, 0, 7.6, 11.0, alto, (), "c_estuco_viejo", "#857b69")
    azotea(m, [(587.6, -10.65), (595.2, -10.65), (595.2, -28.6), (587.6, -28.6)], z + 12.9, r, 588.0, -26.5)


def azotea(m, esquinas, z, r, s0, t0, casetas=True):
    superficie(m, Polygon(esquinas).buffer(-.02), z, "c_cubierta", "#6a665e")
    if not casetas:
        return
    f = Marco.calle(s0, t0, z, "norte")
    m.caja(f, -3.4, -1.0, 0, 1.35, -2.2, 0, "c_estuco_viejo", "#837a69", sin=("abajo",))
    m.caja(f, -3.5, -.9, 1.35, 1.45, -2.3, .1, "c_cubierta", "#55524c", sin=())
    for a, c in ((-4.8, 3.0), (-5.6, 6.5), (-2.0, 9.0)):
        g = f.mueve(a, 0, c)
        m.barras(g.p(0, 0, 0), g.p(0, .9, 0), .22, "c_pintura", "#6d6a63", 8)
        m.barras(g.p(0, .9, 0), g.p(0, 1.0, 0), .34, "c_pintura", "#55524c", 8)


def california675(pz):
    m = pz.malla("california675")
    r = np.random.default_rng(675)
    z = acera(600.9, -10.5)
    f = Marco.calle(603.6, -10.85, z, "norte")                              # a=0 en Quincy
    zg = lambda a: acera(603.6 - a, -10.5) - z
    AL = "#b2b6b6"
    top = lambda a: 8.55 + a / 5.3 * 1.05                                   # remate inclinado, más alto hacia Grant

    def muro_cortina(g, a0, a1, bahias, techo, puerta=None, base=zg):
        A = np.linspace(a0, a1, bahias + 1)
        bandas = [(.55, 2.85, "v"), (2.85, 3.45, "p"), (3.45, 5.75, "v"), (5.75, 6.35, "p"), (6.35, None, "v")]
        for i, (x0, x1) in enumerate(zip(A[:-1], A[1:])):
            for b0, b1, tipo in bandas:
                c0, c1 = (b1, b1) if b1 else (techo(x0), techo(x1))
                if tipo == "v":
                    m.cristal(g, 0, 0, 0, 0, -.11, (x0, x1, b0, max(c0, c1)), cortina=("nada", 0) if r.random() < .7 else ("lamas", float(r.uniform(.2, .7))),
                              contorno=[[x0, b0], [x1, b0], [x1, c1], [x0, c0]])
                else:
                    m.plano(g, x0, x1, b0, b1, -.08, "c_pintura", "#1b1d20" if (i + int(b0)) % 3 else "#d8d6cc")
            zb = base((x0 + x1) / 2)
            m.caja(g, x0, x1, -1.5, .55, -.12, -.02, "c_azulejo", "#17191b")
            with m.en(0):                                                    # hojas practicables
                for b0, b1 in ((3.55, 4.5), (6.45, 7.4)):
                    m.aro(g, x0 + .09, x1 - .09, b0, b1, .045, -.07, -.11, "c_acero", "#8f9496")
        for x in A:
            m.caja(g, x - .045, x + .045, base(x) - .2, techo(x), -.12, .09, "c_acero", AL, bisel=.008)
        for b in (.55, 2.85, 3.45, 5.75, 6.35):
            m.caja(g, a0, a1, b - .032, b + .032, -.12, .03, "c_acero", AL)
        for x0, x1 in zip(A[:-1], A[1:]):
            y0, y1 = techo(x0), techo(x1)
            for c, dy, col in ((.11, .22, AL),):
                m.cuad([g.p([x0, x1, x1, x0], [y0 - dy, y1 - dy, y1, y0], c)], "c_acero", col, marco=g)
                m.cuad([g.p([x0, x1, x1, x0], [y0, y1, y1, y0], [c, c, -.3, -.3])], "c_acero", col, marco=g)
                m.cuad([g.p([x0, x1, x1, x0], [y0 - dy, y1 - dy, y1 - dy, y0 - dy], [-.12, -.12, c, c])], "c_acero", col, marco=g)

    muro_cortina(f, 0, 5.3, 4, top)
    with m.en(0, 1):                                                        # puerta de aluminio
        x0, x1 = 1.37, 2.63
        y = zg(2.0) + .02
        for a0, a1 in ((x0, (x0 + x1) / 2 - .02), ((x0 + x1) / 2 + .02, x1)):
            m.aro(f, a0, a1, y, y + 2.45, .07, -.02, -.09, "c_acero", "#c3c6c6")
            m.cristal(f, a0 + .07, a1 - .07, y + .07, y + 2.38, -.08, (a0, a1, y, y + 2.45), "c_escaparate", ("nada", 0))
        for a in (1.93, 2.07):
            m.barras(f.p(a, y + .85, .03), f.p(a, y + 1.35, .03), .03, "c_dorado", "#b99a55", 8)
    # paño macizo azul oscuro junto a la casa de Grant
    m.muro(f, 5.3, 8.4, -1.5, 11.65, (), "c_estuco", "#222c40", c=.02, cortes_a=np.arange(5.8, 8.4, .5), cortes_b=np.arange(0, 11.5, .6))
    m.moldura(f, 5.3, 8.4, 11.55, ALBARDILLA, .09, .14, "c_pintura", "#39435a", vueltas=(.6, 0))
    g5 = Marco.calle(598.3, -12.5, z, "este")                               # su costado, visto desde Quincy
    m.muro(g5, 0, 1.65, 7.5, 11.65, (), "c_estuco", "#222c40")
    for a in (5.9, 6.9, 7.9):
        mancha(m, f, a, 8, 11.55, .3, .25, "#0f1320")
    mancha(m, f, 6.8, -1.5, 1.2, 3.4, .35)
    # costado de Quincy: tres bahías de muro cortina con la escalera tras el vidrio y el resto de obra
    e = Marco.calle(603.6, -28.6, z, "este")                                # a crece hacia el norte
    L = 17.75
    ze = lambda a: acera(604.2, -28.6 + a) - z
    hs = [Hueco(a, b, 1.5, 1.45, prof=.16) for a in (1.8, 4.6, 7.4, 10.2) for b in (1.35, 4.25, 6.75)]
    m.muro(e, 0, 12.4, -1.5, 8.6, hs, "c_estuco", "#b7b2a4", cortes_a=np.arange(.7, 12, .7), cortes_b=np.arange(0, 8, .7))
    for h in hs:
        m.ventana(e, h, "corredera", "#a9adae", "c_acero")
        m.alfeizar(e, h, "c_hormigon", "#aaa59a")
        mancha(m, e, h.a, h.b - 1.1, h.b, .7, .2)
    muro_cortina(e, 12.4, L, 4, lambda a: 8.55, base=ze)
    with m.en(0, 1):
        for b0 in (.4, 3.3):                                                # tramos de escalera que se ven tras el vidrio
            p0, p1 = (12.7, b0), (17.2, b0 + 2.9)
            m.barras(e.p(p0[0], p0[1], -.095), e.p(p1[0], p1[1], -.095), .09, "c_pintura", "#b9b7ae")
            m.barras(e.p(p0[0], p0[1] + .95, -.095), e.p(p1[0], p1[1] + .95, -.095), .045, "c_acero", "#c6c9ca")
    m.moldura(e, 0, 12.4, 8.5, ALBARDILLA, .09, .14, "c_hormigon", "#a5a095")
    m.bajante(e, .2, ze(.2), 8.4, color="#77736a")
    azotea(m, [(595.2, -10.95), (603.5, -10.95), (603.5, -28.6), (595.2, -28.6)], z + 8.2, r, 597.0, -24.0, casetas=False)


def grant_sur(pz):
    m = pz.malla("grant_sur")
    r = np.random.default_rng(13)
    z = acera(587.6, -31.5)
    col = "#9b8f7b"
    alto = 11.6
    o = Marco.calle(588.1, -28.6, z, "oeste")
    loc = Hueco(3.0, acera(587.6, -31.6) - z + .05, 4.2, 3.0, prof=.3)
    hs = [Hueco(a, b, 1.1, 2.1, prof=.22) for a in (1.7, 4.4) for b in (4.9, 8.2)]
    pano(m, o, 6.1, -1.5, alto, [loc, *hs], color=col)
    m.escaparate(o, loc, color="#23352c", lunas=2)
    for h in hs:
        m.ventana(o, h, "guillotina", "#4a3f33")
        m.alfeizar(o, h, "c_estuco", MOLDURA)
        m.dintel(o, h, slot="c_estuco", color=MOLDURA)
        mancha(m, o, h.a, h.b - 1.3, h.b, .6, .3)
    m.cornisa(o, 0, 6.1, 10.7, CORNISA, .35, .5, "c_estuco", MOLDURA)
    e = Marco.calle(603.5, -34.5, z, "este")
    ze = lambda a: acera(604.2, -34.5 + a) - z
    hs = [Hueco(a, b, 1.05, 1.8, prof=.2) for a in (1.6, 4.3) for b in (1.6, 4.9, 8.2)]
    pano(m, e, 5.9, -2.5, alto, hs, "c_ladrillo_pintado", "#a89d89")
    for h in hs:
        m.ventana(e, h, "guillotina", "#d8d2c2")
        m.alfeizar(e, h, "c_hormigon", "#a5a095")
        mancha(m, e, h.a, h.b - 1.4, h.b, .5, .35)
    m.bajante(e, 5.6, ze(5.6), 11.6, color="#5d584d")
    m.moldura(e, 0, 5.9, alto - .1, ALBARDILLA, .1, .14, "c_hormigon", "#7f786a")
    n = Marco.calle(603.5, -28.62, z, "norte")                              # asoma sobre la azotea de 675
    hs = [Hueco(a, 8.9, 1.0, 1.4, prof=.18) for a in (2.2, 5.6)]
    m.muro(n, 0, 8.3, 7.5, alto, hs, "c_ladrillo_pintado", "#a89d89")
    for h in hs:
        m.ventana(n, h, "guillotina", "#d8d2c2")
        m.alfeizar(n, h, "c_hormigon", "#a5a095")
    m.moldura(n, 0, 8.3, alto - .1, ALBARDILLA, .1, .14, "c_hormigon", "#7f786a")
    s_ = Marco.calle(588.1, -34.65, z, "sur")
    m.muro(s_, 0, 15.3, 10.5, alto, (), "c_ladrillo_pintado", "#8f8573")
    azotea(m, [(588.15, -28.65), (603.45, -28.65), (603.45, -34.6), (588.15, -34.6)], z + 11.2, r, 598.0, -33.5, casetas=False)


def construir(pz):
    grant562(pz)
    california675(pz)
    grant_sur(pz)
