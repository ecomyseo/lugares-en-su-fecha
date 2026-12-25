"""Hotel Stanford Court, 905 California: el bloque de apartamentos de 1912, hotel desde 1972. Huella oficial, láser (azotea a 106 m)
y la foto de 2013 desde la esquina de Powell."""
from comun import *  # noqa: F403

EST, ESTC = "c_estuco", "#cdb38c"
PIE, PIEC = "c_piedra", "#c9ad85"
CORN = "#cfb58d"
MARCOV = "#4a4238"
FILAS = [72.4, 75.7, 79.0, 82.3, 85.7, 88.9, 92.1, 95.3, 98.4]     # antepechos; la última planta, la del ático, va en ATICO
ATICO = 102.1
TEJ = 106.0
PATIO_Z = 76.6
T_CAL = -12.95


def ventanas_de(m, f, H, color_muro=ESTC, slot=EST, sill="#c7ad86"):
    for h in H:
        jambas(m, f, h, slot, color_muro)
        hoja_guillotina(m, f, h, MARCOV, 0, sill)


def huecos_columnas(m, f, cols, omitir=None, filas=FILAS, atico=True):
    """cols: [(a, anchos)] con anchos = lista de (desfase, ancho). Devuelve los huecos que asoman sobre el suelo."""
    H = []
    for a, g in cols:
        for d, w in g:
            for b in filas + ([ATICO] if atico else []):
                hh = 1.6 if b == ATICO else 1.95
                if b < suelo_en(f, a + d, .5) + .55:
                    continue
                if omitir and omitir(a + d, b):
                    continue
                H.append(Hueco(a + d, b, w, hh, prof=.28))
    return H


UNA = [(0, 1.45)]
FINA = [(0, 1.15)]
PAR = [(-.68, 1.02), (.68, 1.02)]
TRIO = [(-1.38, .95), (0, 1.2), (1.38, .95)]


def ventanas_hotel(m, f, H):
    """Frente de California: las sueltas, de dos hojas verticales; las de grupo, con su travesaño bajo (captura actual del usuario; forma)."""
    for h in H:
        jambas(m, f, h, EST, ESTC)
        m.ventana(f, h, "fija", color=MARCOV)
        z = -h.prof
        with m.en(2):                                        # de lejos la luna va delante del paño entero
            m.cristal(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .03, (h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h))
        with m.en(0, 1):
            if h.w > 1.1 and h.w != 1.2:
                m.caja(f, h.a - .03, h.a + .03, h.b, h.b + h.h, z, z + .05, "c_pintura", MARCOV, sin=("atras", "arriba", "abajo"))
            else:
                m.caja(f, h.a - h.w / 2, h.a + h.w / 2, h.b + .55, h.b + .61, z, z + .05, "c_pintura", MARCOV, sin=("atras", "lados"))
        with m.en(0):
            m.caja(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + .085, z, .085, "c_piedra", "#c7ad86", sin=("atras", "lados", "abajo"))


def llaves(m, f, H):
    """Claves y sobreventanas de la última planta antes del ático y de la primera."""
    with m.en(0):
        for h in H:
            if h.b in (98.4, 85.7):
                m.caja(f, h.a - .14, h.a + .14, h.b + h.h, h.b + h.h + .42, 0.0, .09, PIE, PIEC, bisel=.03)


def remates(m, f, L, v=(0, 0), cornisa_alta=True):
    """Fajas, cornisa volada con canecillos y antepecho."""
    m.cornisa(f, 0, L, 84.45, IMPOSTA, .3, .5, PIE, PIEC, vueltas=v)
    m.cornisa(f, 0, L, 101.15, IMPOSTA, .42, .55, PIE, PIEC, vueltas=v)
    with m.en(0, 1):
        m.caja(f, 0, L, 104.35, 104.95, 0.0, .1, PIE, PIEC, sin=("atras", "lados"))
    if cornisa_alta:
        m.cornisa(f, -.0, L, 104.95, CORNISA, 1.25, 1.05, PIE, CORN, vueltas=v)
        with m.en(0):
            m.mensulas(f, .2, L - .2, 105.34, 1.05, .8, .46, PIE, CORN, ancho=.22)
        with m.en(0):
            m.dentellones(f, 0, L, 104.98, .16, .17, .2, PIE, CORN)
    m.caja(f, 0, L, 105.9, 107.0, -.3, .02, EST, ESTC, sin=("abajo",))
    m.cornisa(f, 0, L, 106.85, IMPOSTA, .14, .22, PIE, PIEC, vueltas=v)


def cadena(m, f, a, b0=84.95, b1=101.15, ancho=.95):
    """Pilastra de sillares alternos (la cadena de las esquinas y de los tercios)."""
    n = int((b1 - b0) / .5)
    with m.en(0):
        for i in range(n):
            y0 = b0 + (b1 - b0) * i / n
            w = ancho if i % 2 else ancho * .68
            m.caja(f, a - w / 2, a + w / 2, y0 + .03, y0 + (b1 - b0) / n - .03, 0.0, .07, PIE, "#cbb088", bisel=.022)
    with m.en(1):
        m.caja(f, a - ancho * .42, a + ancho * .42, b0, b1, 0.0, .06, PIE, "#c8ac84", sin=("atras", "arriba", "abajo"))


def rayado(m, f, L, huecos, b1=84.4):
    """Almohadillado horizontal del basamento: listeles que saltan los huecos."""
    base = min(suelo_en(f, a, .5) for a in (0, L * .25, L * .5, L * .75, L))
    with m.en(0, 1):
        y = b1 - .42
        while y > base + .2:
            tramos = [(0.0, L)]
            for h in huecos:
                if h.b - .12 < y + .3 and h.b + h.h + .1 > y:
                    c0, c1 = h.a - h.w / 2 - .06, h.a + h.w / 2 + .06
                    tramos = [z for x0, x1 in tramos for z in ((x0, min(x1, c0)), (max(x0, c1), x1)) if z[1] - z[0] > .1]
            # extremos sueltos: si el listel acaba bajo un relieve, la sombra horneada se queda en el primer palmo
            T_ = [z for x0, x1 in tramos for z in (((x0, x0 + .35), (x0 + .35, x1 - .35), (x1 - .35, x1)) if x1 - x0 > 1.0 else ((x0, x1),))]
            m.cajas(f, [(x0, x1, y, y + .36, 0.0, .045) for x0, x1 in T_], EST, "#c9ae86", sin=("atras", "lados"))
            y -= .42


def paredon(m, f, L, H, extra=(), base=None, color=ESTC):
    if base is None:
        base = min(suelo_en(f, a, .5) for a in (0, L / 2, L)) - 1.5
    pano(m, f, 0, L, base, TEJ, H + list(extra), EST, color, cortes_b=(84.4,))
    return base


def saliente(m, f, a, ancho=6.2, vuelo=1.05):
    """Mirador curvo de tres ventanas."""
    n = 14
    t = np.linspace(0, 1, n + 1)
    xs = a - ancho / 2 + ancho * t
    cs = vuelo * np.sin(np.pi * t) ** .65
    b0, b1 = 82.0, 101.15
    for i0, i1, win in ((0, 2, False), (2, 5, True), (5, 9, True), (9, 12, True), (12, 14, False)):
        p, q = f.p(xs[i0], 0, cs[i0]), f.p(xs[i1], 0, cs[i1])
        g = Marco(p, q - p)
        l = float(np.linalg.norm(q - p))
        w = 1.35 if i1 - i0 == 4 else .85
        H = [Hueco(l / 2, b, w, 1.95, prof=.22) for b in FILAS[2:] if b >= suelo_en(g, l / 2) + .6 and b < 100] if win else []
        pano(m, g, 0, l, b0, b1, H, EST, ESTC)
        ventanas_de(m, g, H)
    camino = list(zip(xs[::2], cs[::2]))
    for y, al, vu in ((82.0, .5, .2), (84.45, .5, .26), (101.15, .55, .42)):
        m.moldura(f, a - ancho / 2, a + ancho / 2, y, IMPOSTA, vu, al, PIE, PIEC, camino=camino)
    m.tapa(f, [(x, c) for x, c in zip(xs, cs)], 101.6, "c_cubierta", "#8d8578")
    m.tapa(f, [(x, c) for x, c in zip(xs, cs)], 82.0, PIE, PIEC, abajo=True)


def frente_california(m):
    f, L = cara((281.4, T_CAL), (223.6, T_CAL))                   # a = 0 en la esquina de Powell
    ejes = [(3.3, UNA), (10.6, FINA), (15.6, TRIO), (20.8, FINA), (25.4, PAR), (30.4, PAR), (35.4, PAR), (40.0, FINA), (45.2, PAR), (54.4, UNA)]
    centro = 281.4 - 250.8                                          # eje de la puerta cochera
    omitir = lambda a, b: abs(a - centro) < 6.6 and b < 86.3
    H = huecos_columnas(m, f, ejes, omitir)
    paso = Hueco(centro, 76.0, 7.6, 6.0, flecha=3.5, prof=.5)     # arranque a 78,5 y clave a 82
    paredon(m, f, L, H, [paso])
    ventanas_hotel(m, f, H)
    llaves(m, f, H)
    rayado(m, f, L, H + [paso, Hueco(centro, 60.0, 12.2, 26.3)] + [Hueco(a, 60.0, .95, 45.0) for a in (.55, 6.6, 50.9, L - .55)])   # ni bajo el pórtico ni bajo las cadenas
    for a in (.55, 6.6, 50.9, L - .55):
        cadena(m, f, a)
    remates(m, f, L, v=(.6, .6))
    porche(m, f, centro, paso)
    tejadillo(m, f, 281.4 - 277.2)
    with m.en(0):                                            # repisas labradas junto a las ventanas del ático (HAER 1981)
        for h in H:
            if h.b == ATICO:
                for s_ in (-1, 1):
                    x = h.a + s_ * (h.w / 2 + .14)
                    m.caja(f, x - .08, x + .08, h.b + h.h - .42, h.b + h.h + .12, 0.0, .15, PIE, CORN, sin=("atras",), bisel=.04)


def voluta(m, f, x, c0, z0, alto=1.9, ancho=.44):
    """Ménsula grande de voluta con su guirnalda colgando."""
    q = [(0, 0), (.16, .02), (.3, .28), (.26, .62), (.34, 1.0), (.6, 1.28), (.86, 1.45), (.92, 1.72), (.8, 1.9), (0, 1.9)]
    q = np.array(q) * [1.0, alto / 1.9]
    with m.en(0, 1):
        for a0, a1 in zip(q[:-2], q[1:-1]):                  # canto de la voluta
            m.cuad([[f.p(x - ancho / 2, z0 + a0[1], c0 + a0[0]), f.p(x + ancho / 2, z0 + a0[1], c0 + a0[0]),
                     f.p(x + ancho / 2, z0 + a1[1], c0 + a1[0]), f.p(x - ancho / 2, z0 + a1[1], c0 + a1[0])]], BLS, BLC, marco=f)
        T = triangular(q)
        for s_ in (-1, 1):                                   # costados
            V = f.p([x + s_ * ancho / 2] * len(q), z0 + q[:, 1], c0 + q[:, 0])[T]
            m.tri(np.concatenate([V, V[:, ::-1]]), BLS, BLC, marco=f)
    with m.en(0):
        florón(m, f, x, z0 + alto * .8, .17, BLS, BLC, c0 + .72, 8)
        for k in range(4):
            florón(m, f, x, z0 - .12 - .24 * k, .15 - .022 * k, BLS, BLC, c0, 7)


def pilar_granito(m, f, x, c):
    """Pilar de granito gris almohadillado, con capitel y farol de hierro negro con corona."""
    g = suelo_en(f, x, c)
    GR, GRC = "c_granito", "#8f8d88"
    with m.en(0, 1):
        m.caja(f, x - .55, x + .55, g - .4, g + .65, c - .55, c + .55, GR, GRC, sin=("abajo",), bisel=.05)
        for k in range(6):
            y = g + .65 + .36 * k
            m.caja(f, x - .4, x + .4, y + .025, y + .36, c - .4, c + .4, GR, GRC if k % 2 else "#98958f", sin=("abajo",), bisel=.035)
        for y0, y1, w in ((2.81, 2.95, .46), (2.95, 3.2, .56), (3.2, 3.3, .42)):
            m.caja(f, x - w, x + w, g + y0, g + y1, c - w, c + w, GR, GRC, sin=("abajo",), bisel=.03)
    with m.en(2):
        m.caja(f, x - .42, x + .42, g - .4, g + 3.3, c - .42, c + .42, GR, GRC, sin=("abajo",))
    p = f.p(x, g + 3.3, c)
    with m.en(0, 1):
        m.torno(p, [(.14, 0), (.07, .12), (.06, .34), (.17, .4), (.27, .92), (.34, .96), (.2, 1.06), (.1, 1.12), (.14, 1.2), (0, 1.36)], "c_hierro", "#1f1d18", 6, marco=f)
    with m.en(0):
        for u in np.linspace(0, 2 * math.pi, 9)[:-1]:        # las puntas de la corona
            base = p + f.u * math.cos(u) * .3 + f.n * math.sin(u) * .3 + np.array([0, 0, .96])
            m.barras([base], [base + np.array([0, 0, .18])], .035, "c_hierro", "#1f1d18")
    with m.en(2):
        m.caja(f, x - .2, x + .2, g + 3.3, g + 4.4, c - .2, c + .2, "c_hierro", "#1f1d18", sin=("abajo",))


BLS, BLC = "c_terracota", "#efece3"                      # la piedra blanca del pórtico


def porche(m, f, ce, paso):
    """Puerta cochera: cuerpo blanco almohadillado que sale de la fachada, gran arco, ménsulas de voluta, dos balaustradas y pilares de granito.
    La forma sale de una captura actual del usuario (el edificio no ha cambiado); sin toldo ni letrero, que son modernos."""
    S = 1.0                                                 # lo que sale el cuerpo
    w, zs, zk = paso.w / 2, paso.b + paso.h - paso.flecha, paso.b + paso.h
    x0, x1 = ce - 6.1, ce + 6.1
    base = min(suelo_en(f, x, S) for x in (x0, ce, x1)) - .5
    hb, zb = 83.9, 86.3                                     # suelo del balcón y remate del piso blanco
    hueco = Hueco(ce, paso.b, paso.w, paso.h, flecha=paso.flecha, prof=S)
    pano(m, f, x0, x1, base, hb, [hueco], BLS, BLC, c=S)
    with m.en(0, 1):
        m.jambas(f, hueco, BLS, BLC, S)
        for x, sg in ((x0, -1), (x1, 1)):                   # costados
            m.cuad([[f.p(x, base, 0), f.p(x, base, S), f.p(x, hb, S), f.p(x, hb, 0)][::-sg]], BLS, BLC, marco=f)

    def medio(y):
        """Media anchura del arco (con sus dos roscas) a la cota y."""
        if y <= zs:
            return w
        k = (y - zs) / (paso.flecha + 1.0)
        return (w + 1.0) * math.sqrt(max(0.0, 1 - k * k)) if k < 1 else 0.0
    with m.en(0, 1):                                        # hiladas almohadilladas
        y = base + .5
        while y + .4 < hb - .35:
            m_ = max(medio(y), medio(y + .4))
            if y <= zs:
                m_ = max(m_, w + 1.0)
            tramos = [(x0, ce - m_), (ce + m_, x1)] if m_ > 0 else [(x0, x1)]
            for p, q in tramos:                            # junta hundida en sombra (bloques sueltos manchaban la oclusión)
                if q - p > .1:
                    m.barras([f.p(p, y, S + .012)], [f.p(q, y, S + .012)], .035, BLS, "#aaa69c")
            y += .45
    for nivel, n in ((0, 22), (1, 10), (2, 6)):             # las dos roscas de dovelas
        with m.en(nivel):
            q = hueco.arco(n)[::-1]
            m.barrido(f.p(q[:, 0], q[:, 1], S), f.n, [(1.0, 0), (1.0, .09), (.52, .09), (.5, .05), (.48, .13), (0, .13), (0, 0)], BLS, BLC, marco=f)
    with m.en(0):
        q = hueco.arco(16)
        c_ = np.array([ce, zs - .4])
        for p in q[1:-1]:                                   # juntas radiales
            d = (p - c_) / np.linalg.norm(p - c_)
            for r0, r1, z in ((.02, .47, S + .135), (.55, .98, S + .095)):
                m.barras([f.p(*(p + d * r0), z)], [f.p(*(p + d * r1), z)], .03, BLS, "#b9b5aa")
    with m.en(0, 1):                                        # clave con cartela
        m.caja(f, ce - .34, ce + .34, zk - .15, zk + 1.15, S, S + .24, BLS, BLC, sin=("atras",), bisel=.08)
    with m.en(0):
        florón(m, f, ce, zk + .55, .34, BLS, BLC, S + .24, 10)
        for s_ in (-1, 1):
            florón(m, f, ce + s_ * .55, zk + .65, .24, BLS, BLC, S, 8)
    for a0, a1 in ((x0 - .15, ce - w), (ce + w, x1 + .15)):  # zócalos lisos en talud
        g = min(suelo_en(f, a0, S + .5), suelo_en(f, a1, S + .5)) - .3
        t = 78.3
        V = [f.p(a0, g, S + .7), f.p(a1, g, S + .7), f.p(a1, t, S + .25), f.p(a0, t, S + .25)]
        A = [f.p(a0, g, S), f.p(a1, g, S), f.p(a1, t, S), f.p(a0, t, S)]
        with m.en(0, 1, 2):
            m.cuad([V, [V[3], V[2], A[2], A[3]], [A[0], V[0], V[3], A[3]], [V[1], A[1], A[2], V[2]]], BLS, BLC, marco=f)
    for x in (ce - 4.9, ce - 2.6, ce + 2.6, ce + 4.9):
        voluta(m, f, x, S + .045, hb - 2.0)
    m.caja(f, x0 - .25, x1 + .25, hb - .1, hb + .2, 0.0, S + .95, BLS, BLC, sin=("atras",), bisel=.04)   # balcón
    pies = (-6.15, -3.7, -1.25, 1.25, 3.7, 6.15)

    def antepecho(y, c):
        for a0, a1 in zip(pies[:-1], pies[1:]):
            baranda(m, f, ce + a0 + .17, ce + a1 - .17, y, alto=.95, paso=.28, slot=BLS, color=BLC, c=c, grueso=.2, radio=.08)
        with m.en(0, 1, 2):
            for a in pies:
                m.caja(f, ce + a - .18, ce + a + .18, y, y + 1.08, c - .18, c + .18, BLS, BLC, sin=("abajo",), bisel=.03)
    antepecho(hb + .2, S + .72)
    # piso blanco retranqueado con ventanas apaisadas y segunda balaustrada
    vs = [Hueco(ce + x, 84.95, 1.6, .85, prof=.2) for x in (-4.9, -2.45, 0, 2.45, 4.9)]
    pano(m, f, x0, x1, hb + .2, zb, vs, BLS, BLC, c=.55)
    for h in vs:
        m.ventana(f, h, "fija", color="#e8e5da", paneles=(3, 1), c=.55, cortina=("nada", 0))
        with m.en(0):
            m.jambas(f, h, BLS, BLC, .55)
    with m.en(2):                                            # de lejos: ventanas y boca del arco delante de los paños enteros
        for h in vs:
            m.cristal(f, h.a - .8, h.a + .8, h.b, h.b + h.h, .58, (h.a - .8, h.a + .8, h.b, h.b + h.h), "c_ventana", ("nada", 0))
        q = hueco.arco(8)
        V = np.vstack([[ce - w, base], [ce + w, base], q[::-1]])
        T = f.p(V[:, 0], V[:, 1], S + .02)[triangular(V)]
        x = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) @ f.n
        m.tri(np.where((x < 0)[:, None, None], T[:, ::-1], T), "c_negro", "#17130f", marco=f)
    with m.en(0, 1):
        for x, sg in ((x0, -1), (x1, 1)):
            m.cuad([[f.p(x, hb + .2, 0), f.p(x, hb + .2, .55), f.p(x, zb, .55), f.p(x, zb, 0)][::-sg]], BLS, BLC, marco=f)
    m.caja(f, x0 - .15, x1 + .15, zb, zb + .25, 0.0, .95, BLS, BLC, sin=("atras",), bisel=.04)
    antepecho(zb + .25, .72)
    for x in (ce - 5.55, ce + 5.55):
        pilar_granito(m, f, x, S + 1.9)
    tim = Hueco(ce, paso.b, paso.w, paso.h, flecha=paso.flecha).arco(28)    # fondo del arco sobre el techo del paso
    tim = tim[tim[:, 1] > 80.15]
    if len(tim) > 2:
        V = f.p(tim[:, 0], tim[:, 1], -.5)[triangular(tim)]
        x = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]) @ f.n
        V = np.where((x < 0)[:, None, None], V[:, ::-1], V)
        m.tri(V, EST, "#8f7d62", marco=f)
    # el paso: del 13 al 26,6 de t; paredes, techo y la cúpula de cristal emplomado
    s_c = 281.4 - ce
    s0, s1 = s_c - 3.8, s_c + 3.8
    t0, t1 = T_CAL - .5, -26.6
    for p, q in (((s0, t1), (s0, t0)), ((s1, t0), (s1, t1))):
        g, l = cara(p, q)
        H = [Hueco(l * k, 76.9, 1.6, 2.4, prof=.15) for k in (.28, .72)]
        m.muro(g, 0, l, 75.0, 80.2, H, EST, "#b89a72", orla=0)
        for h in H:
            m.ventana(g, h, "abatible", color="#3a3128", paneles=(2, 3))
        m.cornisa(g, 0, l, 79.75, IMPOSTA, .22, .35, PIE, PIEC)
    g, l = cara((s1, t1), (s0, t1))                              # fondo abierto al patio
    m.muro(g, 0, l, 79.2, 80.2, (), EST, ESTC, orla=0)
    cs, ct = s_c, (t0 + t1) / 2
    r = 3.2
    n = 24
    ang = np.linspace(0, 2 * math.pi, n + 1)
    # techo alrededor de la cúpula
    esq = [(s1, ct), (s1, t0), (s_c, t0), (s0, t0), (s0, ct), (s0, t1), (s_c, t1), (s1, t1)]
    aro = [PT(cs + r * math.cos(a), ct + r * math.sin(a), 80.1) for a in ang]
    for i in range(n):
        a = (ang[i] + ang[i + 1]) / 2
        d = np.array([math.cos(a), math.sin(a)])
        def borde(u):
            d_ = np.array([math.cos(u), math.sin(u)])
            k = min((s1 - s_c) / max(abs(d_[0]), 1e-6), (t0 - ct) / max(abs(d_[1]), 1e-6))
            return PT(cs + d_[0] * k, ct + d_[1] * k, 80.1)
        q = [aro[i], borde(ang[i]), borde(ang[i + 1]), aro[i + 1]]
        m.tri([[q[0], q[2], q[1]], [q[0], q[3], q[2]]], EST, "#c6ab84")
    # cúpula vista desde abajo, gajos de colores entre nervios
    niveles = [(1.0, 80.1), (.93, 80.62), (.74, 81.05), (.46, 81.35), (.16, 81.5)]
    for j in range(len(niveles) - 1):
        (k0, z0), (k1, z1) = niveles[j], niveles[j + 1]
        for i in range(n):
            p = [PT(cs + r * k0 * math.cos(ang[i]), ct + r * k0 * math.sin(ang[i]), z0), PT(cs + r * k0 * math.cos(ang[i + 1]), ct + r * k0 * math.sin(ang[i + 1]), z0),
                 PT(cs + r * k1 * math.cos(ang[i + 1]), ct + r * k1 * math.sin(ang[i + 1]), z1), PT(cs + r * k1 * math.cos(ang[i]), ct + r * k1 * math.sin(ang[i]), z1)]
            uv = [(i / n * 3, j / 4), ((i + 1) / n * 3, j / 4), ((i + 1) / n * 3, (j + 1) / 4), (i / n * 3, (j + 1) / 4)]
            m.tri([[p[0], p[1], p[2]], [p[0], p[2], p[3]]], "mark_vidriera", None, UV=[[uv[0], uv[1], uv[2]], [uv[0], uv[2], uv[3]]])
    with m.en(0):
        for i in range(0, n, 3):
            P = [PT(cs + r * k * math.cos(ang[i]), ct + r * k * math.sin(ang[i]), z - .03) for k, z in niveles]
            m.barras(P[:-1], P[1:], .06, "c_bronce", "#6d5a34")
    m.torno(PT(cs, ct, 81.2), [(0, 0), (.35, .12), (.5, .3)], "c_bronce", "#6d5a34", 8)


def tejadillo(m, f, a):
    """Tejadillo inclinado de chapa con su cupulita redonda, junto a la esquina de Powell (HAER CA-12-4, 1981)."""
    g0 = suelo_en(f, a, .8)
    x0, x1, z0, z1, v = a - 2.5, a + 2.5, g0 + 4.6, g0 + 5.7, 1.5
    q = [f.p(x0, z0, v), f.p(x1, z0, v), f.p(x1, z1, 0.0), f.p(x0, z1, 0.0)]
    with m.en(0, 1, 2):
        m.cuad([q], "c_cobre", "#6f7470", marco=f)
        m.cuad([[p - np.array([0, 0, .06]) for p in q[::-1]]], "c_pintura", "#4a4640", marco=f)
        for x, sg in ((x0, -1), (x1, 1)):
            T = [f.p(x, z0, v), f.p(x, z0, 0.0), f.p(x, z1, 0.0)]
            m.tri([T, T[::-1]], "c_pintura", "#55504a", marco=f)
    with m.en(0):
        for x in np.arange(x0 + .12, x1, .36):               # nervios de la chapa
            m.barras(f.p(x, z0 + .02, v), f.p(x, z1 + .02, 0.0), .045, "c_cobre", "#7b807b")
        for x in (x0 + .15, x1 - .15):
            m.barras(f.p(x, z0 - .7, .05), f.p(x, z0 - .03, v - .15), .07, "c_hierro", "#1f1d18")
    m.caja(f, x0, x1, z0 - .14, z0, v - .08, v, "c_pintura", "#55504a", sin=())
    c = f.p(a - 1.0, z0 + .45, .75)
    m.torno(c, [(.26, 0), (.26, .65), (.34, .68), (.34, .76)], "c_pintura", "#b9b3a4", 12)
    m.torno(c, [(.66, .76), (.68, .82), (.56, 1.06), (.32, 1.24), (.08, 1.31), (.05, 1.42), (0, 1.46)], "c_cobre", "#8b857a", 14)


def frente_powell(m):
    # tres planos según la huella: s = 281, 280,3 y 278
    f, L = cara((281.4, -30.3), (281.4, T_CAL))                    # pabellón de la esquina de California
    f0, L0 = f, L
    H = huecos_columnas(m, f0, [(14.3, UNA)])
    paredon(m, f0, L0, H)
    ventanas_de(m, f0, H)
    llaves(m, f0, H)
    saliente(m, f0, 6.0)
    for a in (.4, 11.4, L0 - .55):
        cadena(m, f0, a)
    rayado(m, f0, L0, H)
    remates(m, f0, L0, v=(1.0, .6))
    f, L = cara((280.3, -64.7), (280.3, -30.3))
    cols = [(2.4, UNA), (6.4, FINA), (10.2, PAR), (15.4, FINA), (19.0, PAR), (24.2, PAR), (29.0, FINA), (32.2, FINA)]
    H = huecos_columnas(m, f, cols)
    arcos = [Hueco(h.a, h.b - .2, h.w + .15, 2.5, flecha=.65, prof=.3) for h in H if h.b == 82.3 and 8 < h.a < 26]
    H = [h for h in H if not (h.b == 82.3 and 8 < h.a < 26)]
    paredon(m, f, L, H, arcos)
    ventanas_de(m, f, H)
    llaves(m, f, H)
    ventanas_de(m, f, arcos, sill=None) if False else None
    for h in arcos:
        jambas(m, f, h, EST, ESTC)
        m.ventana(f, h, "fija", color=MARCOV, paneles=(3, 3))
        with m.en(0):
            m.recercado(f, h, ancho=.2, vuelo=.07, slot=PIE, color=PIEC, hasta_abajo=False)
    for a in (.55, 27.0):
        cadena(m, f, a)
    rayado(m, f, L, H + arcos)
    remates(m, f, L)
    f, L = cara((278.1, -81.0), (278.1, -64.7))
    H = huecos_columnas(m, f, [(2.8, UNA)])
    paredon(m, f, L, H)
    ventanas_de(m, f, H)
    llaves(m, f, H)
    saliente(m, f, 10.0)
    for a in (.5, 5.6, L - .4):
        cadena(m, f, a)
    rayado(m, f, L, H)
    remates(m, f, L, v=(.8, .3))
    for p, q in (((280.3, -30.3), (281.4, -30.3)), ((278.1, -64.7), (280.3, -64.7))):   # resaltos
        g, l = cara(p, q)
        pano(m, g, 0, l, 60.0, TEJ, [], EST, ESTC)
        remates(m, g, l, cornisa_alta=False)


def resto(m):
    # costado del Mark Hopkins (oeste) y trasera (sur)
    f, L = cara((223.6, T_CAL), (223.6, -81.0))
    H = huecos_columnas(m, f, [(3.0 + 5.1 * i, PAR if i % 3 == 1 else UNA) for i in range(13)])
    paredon(m, f, L, H, color="#bda079")
    ventanas_de(m, f, H, "#bda079")
    remates(m, f, L, v=(.6, .6))
    cadena(m, f, .55)
    f, L = cara((223.6, -81.0), (278.1, -81.0))
    H = huecos_columnas(m, f, [(3.0 + 4.9 * i, PAR if i % 3 == 1 else UNA) for i in range(11)], filas=FILAS[2:])
    paredon(m, f, L, H, base=70.0)
    ventanas_de(m, f, H)
    remates(m, f, L, v=(.6, .6))
    # el patio interior
    s0, s1, ta, tb = 238.0, 264.0, -21.0, -61.0
    lados = (((s0, tb), (s0, ta)), ((s0, ta), (s1, ta)), ((s1, ta), (s1, tb)), ((s1, tb), (s0, tb)))
    for p, q in lados:
        g, l = cara(p, q)
        n = int(l / 3.7)
        H = [Hueco(l * (k + .5) / n, b, 1.15, 1.8, prof=.18) for k in range(n) for b in FILAS[3:] + [ATICO]]
        a_la_calle = p[1] == ta and q[1] == ta
        paso = [Hueco(l * ((250.8 - p[0]) / (q[0] - p[0])), 75.0, 7.6, 4.6, prof=.3)] if a_la_calle else []
        if not a_la_calle:
            paso = []
        pano(m, g, 0, l, 75.0, 106.6, H, EST, "#cbb491")
        for h in H:
            with m.en(0, 1):
                m.cristal(g, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -.14, (h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h))
            jambas(m, g, h, EST, "#cbb491")
        m.cornisa(g, 0, l, 101.2, IMPOSTA, .25, .4, PIE, PIEC)
    # azotea en cuatro tiras, con sus casetones medidos por el láser
    for pl in ([(223.8, -13.2), (281.2, -13.2), (281.2, -21.0), (223.8, -21.0)], [(223.8, -61.0), (277.9, -61.0), (277.9, -80.8), (223.8, -80.8)],
               [(223.8, -21.0), (238.0, -21.0), (238.0, -61.0), (223.8, -61.0)], [(264.0, -21.0), (278.0, -21.0), (278.0, -61.0), (264.0, -61.0)]):
        m.cubierta_laser(np.array([XY(*p) for p in pl]), "c_cubierta", "#8a8276", z_fija=106.1, color_casetas="#b49a76", minimo=2.5)
    # chimeneas de las esquinas, que asoman sobre la cornisa
    with m.en(0, 1, 2):
        f, L = cara((281.4, T_CAL), (223.6, T_CAL))
        for a in (3.6, L - 3.6, 26.0):
            m.caja(f, a - 1.3, a + 1.3, 106.0, 109.3, -2.6, -.8, EST, ESTC, sin=("abajo",))
            m.caja(f, a - 1.5, a + 1.5, 109.3, 109.65, -2.8, -.6, PIE, CORN, sin=())
            m.caja(f, a - 1.38, a + 1.38, 109.05, 109.3, -2.68, -.72, PIE, PIEC, sin=("arriba",))
            m.caja(f, a - 1.15, a + 1.15, 109.65, 109.95, -2.45, -.95, EST, ESTC, sin=("abajo",))
    # cuerpo trasero de hormigón beis sobre el muro de Pine
    pl = [(221.6, -81.0), (275.6, -81.0), (275.6, -94.8), (221.6, -94.8)]
    for i in range(1, 4):
        p, q = pl[i], pl[(i + 1) % 4]
        if i == 1:
            p, q = pl[1], pl[2]
        g, l = cara(q, p) if False else cara(p, q)
        if float(np.dot(np.subtract(st_de(g, l / 2, 1), (248.6, -88)), np.subtract(st_de(g, l / 2, 0), (248.6, -88)))) < float(np.dot(np.subtract(st_de(g, l / 2, 0), (248.6, -88)), np.subtract(st_de(g, l / 2, 0), (248.6, -88)))):
            g, l = cara(q, p)
        m.muro(g, 0, l, 59.0, 76.0, (), "c_hormigon", "#c4b296", orla=0)
        with m.en(0, 1):
            m.cajas(g, [(x - .03, x + .03, 66.0, 75.2, 0.0, .04) for x in np.arange(1.8, l - 1, 1.8)] + [(0, l, 75.3, 76.0, 0.0, .18), (0, l, 70.2, 70.6, 0.0, .12)], "c_hormigon", "#a8987f", sin=("atras",))
    P = np.array([XY(*p) for p in pl])
    if geo.area(P) < 0:
        P = P[::-1]
    m.tri(np.column_stack([P, np.full(4, 76.0)])[triangular(P)], "c_cubierta", "#8a8276")


def construir(pz):
    m = pz.malla("stanford_court")
    for fn in (frente_california, frente_powell, resto):
        fn(m)
