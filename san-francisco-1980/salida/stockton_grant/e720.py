"""720-726 California (1926): ladrillo granate, quoins de ladrillo, claves crema, imposta y balconcillos de hierro crema."""
from base import *  # noqa: F403

LAD, LAD2, CREMA, HIERRO, MARCO = "#63403d", "#593735", "#d8d0bc", "#e6e0cc", "#d9d7cc"
BID = "0002215"
Z_PETO = 66.3
FILAS = [(49.9, 2.35, "v"), (53.9, 2.35, "v"), (57.9, 2.35, "v"), (61.9, 2.35, "v")]
Z_BALCON = 45.75      # cara de arriba de la imposta


def reja(m, f, a0, a1, b, c, alto=.95):
    """Barandilla de hierro con aspas."""
    with m.en(0, 1):
        m.barras(f.p([a0, a0], [b + alto, b + .08], [c, c]), f.p([a1, a1], [b + alto, b + .08], [c, c]), .045, "c_pintura", HIERRO)
        n = max(1, round((a1 - a0) / .95))
        x = np.linspace(a0, a1, n + 1)
        m.barras(f.p(x, b, c), f.p(x, b + alto, c), .035, "c_pintura", HIERRO)
        for p, q in zip(x[:-1], x[1:]):
            m.barras(f.p([p, p], [b + .08, b + alto], [c, c]), f.p([q, q], [b + alto, b + .08], [c, c]), .022, "c_pintura", HIERRO)
            with m.en(0):
                m.barras(f.p([(p + q) / 2, p], [b + .08, b + .5], c), f.p([(p + q) / 2, q], [b + alto, b + .5], c), .016, "c_pintura", HIERRO)
    with m.en(2):
        m.caja(f, a0, a1, b + alto - .08, b + alto, c - .04, c, "c_pintura", HIERRO, sin=())


def mensulon(m, f, a, b, vuelo=.62):
    """Ménsula de hierro calado: volutas en S."""
    with m.en(0, 1):
        k = np.array([(0, 0), (vuelo, 0), (vuelo * .92, -.2), (vuelo * .62, -.3), (vuelo * .42, -.52), (vuelo * .5, -.7), (vuelo * .3, -.82), (.08, -.72), (.05, -1.15), (0, -1.2)])
        pts = f.p(np.full(len(k), a), b + k[:, 1], k[:, 0])
        m.barras(pts[:-1], pts[1:], .05, "c_pintura", HIERRO)
        m.barras(f.p([a], [b], [0]), f.p([a], [b - 1.2], [0]), .05, "c_pintura", HIERRO)
    with m.en(0):
        for x, y, r in ((vuelo * .55, -.14, .12), (vuelo * .25, -.45, .17)):
            t = np.linspace(0, 1.8 * math.pi, 9)
            rr = r * (1 - t / 9)
            pts = f.p(np.full(9, a), b + y + rr * np.sin(t), x + rr * np.cos(t))
            m.barras(pts[:-1], pts[1:], .03, "c_pintura", HIERRO)


def colgante(m, f, a, b, vuelo, alto=1.6):
    """Colgante de volutas bajo cada balconcillo (Tim Welsh, 1983): tirantes, volutas y remate en punta."""
    z = vuelo - .06
    with m.en(0, 1):
        for d in (-.42, 0.0, .42):
            largo = alto if d == 0 else alto * .6
            m.barras(f.p([a + d], [b], z), f.p([a + d], [b - largo], z), .035, "c_pintura", HIERRO)
        m.barras(f.p([a - .42, a + .42], [b - alto * .6] * 2, z), f.p([a, a], [b - alto * .85] * 2, z), .03, "c_pintura", HIERRO)
    with m.en(0):
        for d, y, r in ((-.21, -.22, .17), (.21, -.22, .17), (-.17, -.62, .13), (.17, -.62, .13), (-.09, -1.1, .09), (.09, -1.1, .09)):
            sg = 1 if d > 0 else -1
            t = np.linspace(0, 2.6 * math.pi, 16)
            rr = r * (1 - t / 11)
            pts = f.p(a + d + sg * rr * np.cos(t), b + y + rr * np.sin(t), np.full(16, z))
            m.barras(pts[:-1], pts[1:], .026, "c_pintura", HIERRO)


def balaustrada(m, c, q, ancho=2.5, alto=.9):
    """Balaustrada blanca bajo la ventana del extremo del flanco oeste (Tim Welsh, 1983)."""
    f = c.f
    a = c.a(q)
    a0, a1 = max(a - ancho / 2, .05), min(a + ancho / 2, c.L - .05)
    g = min(c.suelo_en(a0), c.suelo_en(a1))
    top = max(c.suelo_en(a0), c.suelo_en(a1)) + alto
    m.caja(f, a0, a1, top - .12, top, 0, .24, "c_prefabricado", "#e4e0d4", bisel=.02)
    m.caja(f, a0, a1, g - .2, top - alto + .16, 0, .22, "c_prefabricado", "#d6d2c6", sin=("atras",))
    with m.en(0, 1):
        for x in np.linspace(a0 + .18, a1 - .18, 9):
            m.torno(f.p(x, top - alto + .16, .12), [(.06, 0), (.04, .07), (.085, .2), (.035, .46), (.06, alto - .28)], "c_prefabricado",
                    "#e4e0d4", 7, marco=f)
    with m.en(2):
        m.plano(f, a0, a1, top - alto, top, .1, "c_prefabricado", "#d6d2c6")


def fachada(m, c, cols, balcones, portal=None):
    """c: Cara; cols: coordenadas de las calles de ventanas; balcones: [(q0, q1, con ménsulas)]."""
    f = c.f
    H = huecos(c, [(q, 1.45) for q in cols], FILAS, prof=.22)
    H += huecos(c, [(q, 1.45) for q in cols], [(46.0, 2.75, "v")], prof=.22)
    bajo = huecos(c, [(q, 1.85) for q in cols], [(41.05, 3.35, "bajo")], prof=.3, flecha=.22)
    # donde la cuesta baja hay semisótano
    sot = huecos(c, [(q, 1.3) for q in cols], [(37.55, 1.9, "sot")], prof=.3)
    todos = H + bajo + sot
    if portal and c.cabe(portal, 1.3):
        a = c.a(portal)
        g = c.suelo_en(a)
        todos = [(h, k) for h, k in todos if abs(h.a - a) > 1.9 or h.b > g + 5.2]
        arco = Hueco(a, g - .05, 2.3, 4.5, flecha=1.15, prof=.7)
        todos.append((arco, "portal"))
    else:
        arco = None
    lienzo(m, c, Z_PETO - .5, "c_ladrillo_klinker", LAD, todos, orla=0)
    for h, k in todos:
        if k in ("v", "sot"):
            if h.b < 50:
                vent(m, f, h, "abatible", color=MARCO, montante=h.h * .2 if h.h > 2 else 0)
            else:
                lisa(m, f, h, MARCO)
                with m.en(0):
                    m.plano(f, h.a - .035, h.a + .035, h.b, h.b + h.h, -h.prof - .015, "c_pintura", MARCO)
                    for k_ in (.22, .76):                             # travesaños bajo y alto (Tim Welsh, 1983)
                        y_ = h.b + h.h * k_
                        m.plano(f, h.a - h.w / 2 + .06, h.a + h.w / 2 - .06, y_ - .028, y_ + .028, -h.prof - .01, "c_pintura", MARCO)
                    if m.azar.random() < .7:                          # montante con el estor crema
                        m.plano(f, h.a - h.w / 2 + .07, h.a + h.w / 2 - .07, h.b + h.h * .79, h.b + h.h - .07, -h.prof - .03, "c_estuco", "#b9ab90")
                with m.en(1):
                    y_ = h.b + h.h * .22
                    m.plano(f, h.a - h.w / 2, h.a + h.w / 2, y_ - .035, y_ + .035, -h.prof + .006, "c_pintura", MARCO)
                    m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b + h.h * .78, h.b + h.h, -h.prof + .006, "c_estuco", "#b9ab90")
                    m.plano(f, h.a - .045, h.a + .045, h.b, h.b + h.h * .78, -h.prof + .009, "c_pintura", MARCO)
            m.alfeizar(f, h, "c_piedra", "#b8ac98", orejas=.04)
            if m.azar.random() < .55:
                chorreton(m, f, h.a, h.w, h.b - .1, 1.2, "c_ladrillo_klinker", LAD, .25)
        elif k == "bajo":
            vent(m, f, h, "fija", color="#cfc8b4", cuerpos=(1, 1), montante=.95, cortina=("estor", float(m.azar.uniform(.2, .7))))
        # claves crema
        if k == "bajo" or (k == "v" and abs(h.b - 53.9) < .1):
            with m.en(0, 1):
                y = h.b + h.h - (.06 if k == "bajo" else 0)
                Q = f.p([h.a - .17, h.a + .17, h.a + .29, h.a - .29], [y, y, y + .82, y + .82], .06)
                m.cuad([Q], "c_piedra", CREMA, marco=f)
                m.cuad([f.p([h.a - .29, h.a + .29, h.a + .29, h.a - .29], [y + .82] * 4, [.06, .06, 0, 0])], "c_piedra", CREMA, marco=f)
                for sg in (-1, 1):
                    X = f.p([h.a + sg * .17, h.a + sg * .29, h.a + sg * .29, h.a + sg * .17], [y, y + .82, y + .82, y], [.06, .06, 0, 0])
                    m.cuad([X if sg > 0 else X[::-1]], "c_piedra", CREMA, marco=f)
        elif k == "v":
            with m.en(0, 1):                                          # dintel de ladrillo a sardinel
                m.caja(f, h.a - h.w / 2 - .12, h.a + h.w / 2 + .12, h.b + h.h, h.b + h.h + .3, 0, .025, "c_ladrillo_klinker", LAD2)
    # imposta crema sobre la planta baja, filete entre la tercera y la cuarta, cornisa y peto
    m.cornisa(f, 0, c.L, 44.95, IMPOSTA, .24, .8, "c_piedra", CREMA)
    m.moldura(f, 0, c.L, 57.25, CORDON, .09, .17, "c_piedra", CREMA)
    m.cornisa(f, 0, c.L, 65.0, CORNISA, .32, .55, "c_piedra", "#bdb4a2")
    m.muro(f, 0, c.L, Z_PETO - .5, Z_PETO, slot="c_ladrillo_klinker", color=LAD2, c=.01)
    m.caja(f, -.05, c.L + .05, Z_PETO, Z_PETO + .12, -.3, .08, "c_piedra", "#c6bfae", sin=())
    for q0, q1, mens in balcones:
        if not (c.cabe(q0, -.2) and c.cabe(q1, -.2)):
            continue
        a0, a1 = sorted((c.a(q0), c.a(q1)))
        a0, a1 = max(a0, .02), min(a1, c.L - .02)
        vu = .72 if mens else .16
        m.caja(f, a0, a1, Z_BALCON - .14, Z_BALCON, 0, vu, "c_pintura", "#8d897e", sin=("atras",))
        reja(m, f, a0 + .03, a1 - .03, Z_BALCON, vu - .05)
        if mens:
            for a in (a0 + .06, a1 - .06):
                reja(m, f.mueve(a, 0, 0, 90), 0, vu - .06, Z_BALCON, 0) if False else None
                m.barras(f.p([a, a], [Z_BALCON + .95, Z_BALCON + .1], .02), f.p([a, a], [Z_BALCON + .95, Z_BALCON + .1], vu - .05), .035, "c_pintura", HIERRO)
            for a in np.arange(a0 + .2, a1 - .1, max(1.3, (a1 - a0 - .4) / max(1, round((a1 - a0) / 2.2)))):
                mensulon(m, f, a, Z_BALCON - .14, vu)
            colgante(m, f, (a0 + a1) / 2, Z_BALCON - .14, vu)
    # esquinas almohadilladas de ladrillo
    for a, lado in ((0, 1), (c.L, -1)):
        if c.L > 6:
            g = c.suelo_en(a)
            m.esquinas(f, a, max(g, 37.0) + .2, 44.9, .6, (1.35, 1.1), "c_ladrillo_klinker", LAD2, .05, lado)
            m.esquinas(f, a, 45.9, 64.9, .62, (1.2, .95), "c_ladrillo_klinker", LAD2, .045, lado)
    # machones almohadillados de la planta baja
    with m.en(0):
        xs = sorted(c.a(q) for q in cols if c.cabe(q, 1.0))
        for p, q in zip(xs[:-1], xs[1:]):
            x0, x1 = p + 1.03, q - 1.03
            if x1 - x0 > .3:
                g = max(c.suelo_en(x0), c.suelo_en(x1))
                for y in np.arange(max(g + .3, 37.6), 44.6, .42):
                    m.caja(f, x0, x1, y, y + .34, 0, .045, "c_ladrillo_klinker", varia(LAD2, .06, m.azar), bisel=.015)
    zocalo(m, c, "c_granito", "#8d877c", .55, .08)
    suciedad(m, c, 1.8, .3)
    if arco is not None:
        g = arco.b
        m.recercado(f, arco, .42, .12, slot="c_piedra", color=CREMA)
        m.recercado(f, Hueco(arco.a, g, arco.w - .1, arco.h - .05, flecha=1.1), .12, .06, slot="c_piedra", color="#c3b9a4", c=-.3)
        dentro_ = Hueco(arco.a, g + .02, 1.9, 4.2, flecha=.95, prof=.05)
        m.puerta(f, dentro_, hojas=2, color="#3c2c22", montante=0, c=-.62, slot_marco="c_madera")
        m.escalones(f, arco.a - 1.15, arco.a + 1.15, g - .35, g + .02, .3, "c_granito", "#99938a", c0=-.6, n=2)
        for sg in (-1, 1):                                            # los dos faroles
            a = arco.a + sg * 1.85
            with m.en(0, 1):
                m.barras(f.p([a, a], [g + 2.9, g + 2.9], [0, .3]), f.p([a, a], [g + 2.9, g + 3.05], [.3, .3]), .04, "c_hierro", "#26241f")
                m.torno(f.p(a, g + 2.45, .3), [(.06, 0), (.13, .08), (.17, .55)], "c_negro", "#b9a878", 6, marco=f)
                m.torno(f.p(a, g + 3.0, .3), [(.22, 0), (.05, .16), (.02, .3)], "c_hierro", "#26241f", 6, marco=f)


def construir(pz):
    m = ligera(pz, "sg_720_california")
    C = caras(BID)
    cols_s = [516.9 + 3.02 * i for i in range(12)]
    cols_t = [17.9 + 3.02 * i for i in range(11)]
    for c in C:
        if c.L < 3:
            lienzo(m, c, Z_PETO, "c_ladrillo_klinker", LAD)
            continue
        if c.lado == "S":
            balc = [(cols_s[i] - 1.0, cols_s[i] + .2, True) for i in (1, 4, 7, 10)] + [(cols_s[i] - .2, cols_s[i] + 1.0, True) for i in (2, 5, 8, 11)]
            balc = [(cols_s[i] - .95, cols_s[i] + .95, True) for i in (1, 2, 4, 5, 7, 8, 10, 11) if cols_s[i] + .95 < 550.3]
            fachada(m, c, cols_s, balc, portal=cols_s[9])
        elif c.lado == "W":
            # flanco oeste: balcón corrido de aspas sin colgantes, y aparte el de la ventana del extremo sur
            fachada(m, c, cols_t, [(cols_t[0] - .9, cols_t[0] + .9, False), (cols_t[1] - 1.1, min(cols_t[-1] + .9, max(c.t0, c.t1)), False)])
            balaustrada(m, c, cols_t[0])
        elif c.lado == "E":
            # testero sobre el Sing Chong: pintado de blanco al norte, ladrillo con ventanas al sur
            H = huecos(c, [(q, 1.3) for q in (19.0, 22.2, 25.4)], FILAS[1:], prof=.2) + huecos(c, [(q, 1.3) for q in (19.0, 22.2)], [(49.9, 2.35, "v")], prof=.2)
            corte = c.a(28.0) if c.cabe(28.0, 0) else c.L * .4
            a0, a1 = (0, corte) if c.a(20) < corte else (corte, c.L)
            m.muro(c.f, a0, a1, 37.0, Z_PETO, [h for h, _ in H], "c_ladrillo_klinker", LAD2, orla=0)
            b0, b1 = (corte, c.L) if a0 == 0 else (0, corte)
            H2 = huecos(c, [(q, 1.1) for q in (31.5, 40.0, 44.0)], FILAS[1:], prof=.18)
            m.muro(c.f, b0, b1, 30.5, Z_PETO, [h for h, _ in H2], "c_estuco_viejo", "#dcd9cf")
            for h, _ in H + H2:
                vent(m, c.f, h, "guillotina", color=MARCO)
                m.alfeizar(c.f, h, "c_piedra", "#b8ac98")
            m.bajante(c.f, c.a(29.6), 44.0, Z_PETO - .4, color="#8d8a80")
            m.caja(c.f, -.05, c.L + .05, Z_PETO, Z_PETO + .12, -.3, .08, "c_piedra", "#c6bfae", sin=())
        else:
            H = huecos(c, [(q, 1.3) for q in np.arange(518, 549, 4.4)], [(z, 2.2, "v") for z in (38.5, 46, 50, 54, 58, 62)], prof=.2)
            lienzo(m, c, Z_PETO, "c_ladrillo_pardo", "#7c5348", H)
            for h, _ in H:
                vent(m, c.f, h, "guillotina", color=MARCO)
    azotea(m, huella(BID), 65.6, "#77726a", casetas=((523, 26, 5, 4, 3.6), (540, 36, 4, 5, 2.4), (546, 22, 2.2, 2.6, 2.0)))
    return m
