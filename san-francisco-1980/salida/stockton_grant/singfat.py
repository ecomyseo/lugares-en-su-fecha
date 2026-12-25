"""Sing Fat (1908): ladrillo ocre, imposta gris, pilastras de azulejo verde, cornisa blanca de arquillos y torre pagoda de tres tejados rojos."""
from base import *  # noqa: F403

LAD, VERDE, PIEDRA, BLANCO, MARCO = "#b0895c", "#3f7a58", "#8c8a82", "#e8e6dc", "#d9d3c2"
ROJO = Estilo(teja="#8f4d47", canto="#a8433a", sofito="#2b2b28", can="#2f5347", lima="#c85a45", punta="#d2604a", bola=True)
BID = "0004867"
F2, F3, F4 = (35.4, 2.25), (39.5, 2.2), (43.3, 2.15)
Z_PETO = 48.1
Z_B = 47.4            # filo del tejado grande de la torre
ESQ = (567.6, 576.5, -18.4, -9.25)      # cuerpo de esquina


def arquillos(m, f, a0, a1, z):
    """La cornisa blanca de arquillos en punta."""
    m.caja(f, a0, a1, z + .42, z + .62, 0, .22, "c_prefabricado", BLANCO, sin=("atras",))
    n = max(1, round((a1 - a0) / .55))
    x = np.linspace(a0, a1, n + 1)
    with m.en(0, 1):
        for p, q in zip(x[:-1], x[1:]):
            c = (p + q) / 2
            for pts in ([(p, -.1), (p + .07, -.1), (c, .34), (c, .42), (p, .42)], [(c, .34), (q - .07, -.1), (q, -.1), (q, .42), (c, .42)]):
                V = f.p([u for u, _ in pts], [z + v for _, v in pts], .09)
                m.tri([[V[0], V[1], V[2]], [V[0], V[2], V[3]], [V[0], V[3], V[4]]], "c_prefabricado", BLANCO, marco=f)
    with m.en(2):
        m.plano(f, a0, a1, z + .1, z + .42, .09, "c_prefabricado", BLANCO)


def azulejos(m, f, a0, a1, z0, z1):
    """Banda de azulejo verde: piezas sueltas de tono distinto."""
    if a1 - a0 < .05 or z1 - z0 < .05:
        return
    ver = (z1 - z0) > (a1 - a0)
    n = max(1, round((z1 - z0 if ver else a1 - a0) / .42))
    with m.en(0):
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            col = varia(VERDE, .14, m.azar)
            if ver:
                m.caja(f, a0, a1, z0 + (z1 - z0) * u0 + .008, z0 + (z1 - z0) * u1 - .008, 0, .035, "c_azulejo", col, sin=("atras",), bisel=.006)
            else:
                m.caja(f, a0 + (a1 - a0) * u0 + .008, a0 + (a1 - a0) * u1 - .008, z0, z1, 0, .035, "c_azulejo", col, sin=("atras",), bisel=.006)
    with m.en(1, 2):
        m.plano(f, a0, a1, z0, z1, .03, "c_azulejo", VERDE)


def fachada(m, c, cols, pilas, local=True):
    f = c.f
    H = huecos(c, cols, [(*F2, "v"), (*F3, "v"), (*F4, "v")], prof=.2)
    bajos = []
    if local:
        n = max(1, round(c.L / 3.9))
        for i in range(n):
            a0, a1 = c.L * i / n + .3, c.L * (i + 1) / n - .3
            if a1 - a0 < 1:
                continue
            g = max(c.suelo_en(a0), c.suelo_en(a1))
            if 34.55 - g > 1.9:
                bajos.append(Hueco((a0 + a1) / 2, g + .05, a1 - a0, 34.55 - g - .05, prof=.4))
    lienzo(m, c, Z_PETO, "c_ladrillo_crema", LAD, H + [(h, 0) for h in bajos])
    for h, _ in H:
        vent(m, f, h, "guillotina", color=MARCO)
        m.alfeizar(f, h, "c_piedra", "#a89f8c", orejas=.05)
        with m.en(0):
            m.caja(f, h.a - h.w / 2 - .08, h.a + h.w / 2 + .08, h.b + h.h, h.b + h.h + .24, 0, .02, "c_ladrillo_pardo", "#94683f")
        if m.azar.random() < .6:
            chorreton(m, f, h.a, h.w, h.b - .1, 1.3, "c_ladrillo_crema", LAD, .3)
    for i, h in enumerate(bajos):
        m.escaparate(f, h, color=["#3b342e", "#6e2620", "#2f3d35"][i % 3], lunas=2, zocalo=.45, color_zocalo="#2c2a28", montante=.55)
        with m.en(0):
            for k in range(8):
                x = h.a - h.w / 2 + .2 + (h.w - .4) * m.azar.random()
                y = h.b + .5 + m.azar.choice([0, .5, 1.0])
                m.torno(f.p(x, y, -.6), [(.03, 0), (.13, .16), (.07, .32)], "c_pintura",
                        str(m.azar.choice(["#b8503a", "#3d6f6a", "#c9a23c", "#e6dfcd", "#31507a"])), 5, marco=f)
    m.moldura(f, 0, c.L, 34.65, IMPOSTA, .14, .28, "c_piedra", "#8f877a")
    m.moldura(f, 0, c.L, 38.45, IMPOSTA, .2, .55, "c_piedra", PIEDRA)
    azulejos(m, f, 0, c.L, 45.85, 46.15)
    arquillos(m, f, 0, c.L, 46.3)
    for q in pilas:
        if c.cabe(q, .24):
            a = c.a(q)
            azulejos(m, f, a - .24, a + .24, 39.05, 46.3)
    m.caja(f, -.03, c.L + .03, Z_PETO, Z_PETO + .1, -.28, .07, "c_prefabricado", "#b9b4a6", sin=())
    zocalo(m, c, "c_granito", "#5f5952", .4, .05)
    suciedad(m, c, 1.6, .3)


def baranda_china(m, f, a0, a1, z, c, alto=.95):
    """Barandilla verde de la torre: pasamanos, montantes y greca."""
    with m.en(0, 1):
        m.caja(f, a0, a1, z + alto - .1, z + alto, c - .08, c, "c_pintura", "#2f6354", sin=())
        m.caja(f, a0, a1, z + .08, z + .16, c - .07, c - .01, "c_pintura", "#2f6354", sin=())
        n = max(2, round((a1 - a0) / .8))
        x = np.linspace(a0 + .04, a1 - .04, n + 1)
        m.barras(f.p(x, z, c - .04), f.p(x, z + alto + .12, c - .04), .09, "c_pintura", "#2a5a4c")
        with m.en(0):
            for p, q in zip(x[:-1], x[1:]):
                e = (q - p) * .25
                m.barras(f.p([p, p + e, q - e, p + e, q - e], [z + .5, z + .3, z + .3, z + .7, z + .7], c - .04),
                         f.p([q, p + e, q - e, q - e, p + e], [z + .5, z + .7, z + .7, z + .7, z + .3], c - .04), .035, "c_pintura", "#3a7560")
    with m.en(2):
        m.plano(f, a0, a1, z + .2, z + alto, c - .04, "c_pintura", "#2f6354")


def torre(m):
    s0, s1, t0, t1 = ESQ
    sm, tm = (s0 + s1) / 2, (t0 + t1) / 2

    def cuadro(medio):
        q = [geo.de_calle(s, t) for s, t in ((sm - medio, tm - medio), (sm + medio, tm - medio), (sm + medio, tm + medio), (sm - medio, tm + medio))]
        return [Cara(f, l) for f, l in marcos_de(np.array(q, float), 0.0)], np.array(q, float)
    # el tejado grande, sobre el cuerpo de esquina
    medio = (s1 - s0) / 2 - .1
    B, q = cuadro(medio)
    for c in B:
        lienzo(m, c, Z_B + .1, "c_ladrillo_crema", LAD, z0=46.9)
        alero(m, c.f, 0, c.L, Z_B, 1.35, 1.15, ROJO, dentro=1.6, alza=.6, paso=.42)
    azotea(m, cuadro(medio - 1.55)[1], Z_B + 1.15, "#3a3330")
    # tres cuerpos menguantes: galería con barandilla, fondo oscuro, pies derechos y tejado
    for z_base, medio, z_alero in ((48.55, 2.75, 50.9), (51.6, 2.15, 53.55), (54.15, 1.65, 55.7)):
        C, q = cuadro(medio)
        D, qd = cuadro(medio - .65)
        azotea(m, q, z_base, "#35473f")
        for c in C:
            m.caja(c.f, 0, c.L, z_base - .2, z_base, -.2, 0, "c_pintura", "#2f5347", sin=())
            baranda_china(m, c.f, 0, c.L, z_base, 0, .85)
        for c in D:
            m.plano(c.f, 0, c.L, z_base, z_alero + .2, 0, "c_pintura", "#23312c")
            for x in (.06, c.L / 2, c.L - .06):
                m.caja(c.f, x - .08, x + .08, z_base, z_alero, -.02, .12, "c_pintura", "#2f5347", sin=())
            with m.en(0, 1):
                m.barras(c.f.p([.06, c.L - .06], [z_alero - .7] * 2, .06), c.f.p([c.L / 2, c.L / 2], [z_alero - .1] * 2, .06), .09, "c_pintura", "#2f5347")
            alero(m, c.f, 0, c.L, z_alero, 1.2, .75, ROJO, dentro=.35, alza=.5, canes=False, paso=.42)
        azotea(m, cuadro(medio - 1.0)[1], z_alero + .75, "#3a3330")
    # campana de remate: rojo salmón con costillas doradas y florón
    cen = P(sm, tm, 56.4)
    perfil = [(1.35, 0), (1.12, .22), (.95, .7), (.78, 1.35), (.55, 1.95), (.3, 2.3), (.2, 2.42)]
    m.torno(P(sm, tm, 56.0), [(.55, 0), (.55, .45)], "c_pintura", "#2f5347", 8)
    with m.en(0, 1):
        m.torno(cen, perfil, "c_pintura", "#d4604f", 8, suave=20)
        for k in range(8):
            g = math.radians(45 * k)
            d = np.array([math.sin(g), math.cos(g), 0])
            _, us, nt, _ = geo.eje_california()
            pts = [cen + d * (r * 1.02) + np.array([0, 0, z]) for r, z in perfil]
            m.barras(pts[:-1], pts[1:], .09, "c_dorado", "#d9a83a")
            m.barras([pts[0]], [pts[0] + d * .25 + np.array([0, 0, .28])], .1, "c_dorado", "#d9a83a")
    with m.en(2):
        m.torno(cen, [(1.35, 0), (.8, 1.3), (.2, 2.4)], "c_pintura", "#d4604f", 6)
    m.torno(cen + np.array([0, 0, 2.4]), [(.2, 0), (.3, .12), (.12, .24), (.34, .52), (.1, .72), (.22, .92), (.07, 1.06), (.12, 1.2), (.01, 1.5)], "c_dorado", "#e0b443", 10)
    with m.en(0):
        z = cen[2] + 3.0
        for k in range(6):
            g = math.radians(60 * k)
            d = np.array([math.sin(g), math.cos(g), 0])
            m.barras([cen + [0, 0, 2.9]], [cen + d * .42 + [0, 0, 3.25]], .06, "c_dorado", "#e0b443")


def construir(pz):
    m = ligera(pz, "sg_sing_fat")
    for c in caras(BID):
        if c.lado == "N" and c.L > 3:
            cols = [(q, .95) for q in (545.8, 547.4, 551.2, 554.0, 556.6, 559.4, 562.2, 565.0, 569.2, 570.8, 573.2, 574.8)]
            # la puerta de Yamato, a California, con marco crema
            a = c.a(548.0) if c.cabe(548.0, 1.2) else None
            fachada(m, c, cols, (549.2, 567.8, 576.2), local=False)
            if a is not None:
                g = c.suelo_en(a)
                m.caja(c.f, a - 1.25, a + 1.25, g - .3, g + 3.55, 0, .09, "c_estuco", "#e6dcc2", bisel=.03)
                m.plano(c.f, a - .85, a + .85, g, g + 3.0, .1, "c_negro", "#14100d")
                m.puerta(c.f, Hueco(a, g + .03, 1.6, 2.9, prof=.01), hojas=2, color="#5a3624", c=.2, montante=.45)
                m.escalones(c.f, a - .95, a + .95, g - .35, g + .04, .28, "c_granito", "#8a857c", c0=.1, n=1)
            # escaparates estrechos cuesta abajo, donde el bajo tiene altura
            bajos = huecos(c, [(q, 2.6) for q in (556.0, 560.0, 564.0, 572.0)], [], prof=.3)
            for q in (557.0, 561.5, 565.8, 572.0):
                if c.cabe(q, 1.3):
                    a2 = c.a(q)
                    g = max(c.suelo_en(a2 - 1.3), c.suelo_en(a2 + 1.3))
                    if 34.3 - g > 1.2:
                        h = Hueco(a2, g + .5, 2.4, min(2.6, 34.3 - g - .5), prof=.1)
                        m.plano(c.f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .012, "c_negro", "#15120f")
                        m.escaparate(c.f, h, color="#4a2a22", lunas=2, zocalo=0, montante=.4, c=.16)
        elif c.lado == "E" and c.L > 3:
            fachada(m, c, [(q, .95) for q in (-30.6, -27.6, -25.6, -23.6, -21.2, -16.6, -15.0, -12.6, -11.0)], (-31.9, -18.4, -9.5))
        elif c.lado == "E" or c.lado == "N":
            fachada(m, c, [], (), local=False)
        else:
            H = huecos(c, [(q, .9) for q in (548, 553, 558, 563, 568)] if c.lado == "S" else [(q, .9) for q in (-27, -22)], [(*F3, "v"), (*F4, "v")], prof=.15)
            lienzo(m, c, Z_PETO, "c_ladrillo_pintado" if c.lado == "W" else "c_ladrillo_pardo", "#6a4a3c" if c.lado == "W" else "#8d6f50", H)
            if c.lado != "W":
                for h, _ in H:
                    vent(m, c.f, h, "guillotina", color=MARCO)
            m.caja(c.f, -.03, c.L + .03, Z_PETO, Z_PETO + .1, -.28, .07, "c_prefabricado", "#8f8a80", sin=())
    azotea(m, huella(BID), 47.6, "#c2bcb0", casetas=((550, -20, 2.2, 3, 2.2), (556, -27, 4, 3, 1.4), (563, -16, 1.6, 1.6, 1.0)))
    torre(m)
    # escaleras de incendios: crema, en California y en Grant
    f = CAL(-11.05, "norte")
    m.escalera_incendios(f, -563.6, -558.8, [F2[0] - .2, F3[0] - .2, F4[0] - .2], vuelo=.9, color="#e2ddcc", slot="c_pintura")
    with m.en(0, 1):
        for x in (-561.6, -561.0):
            m.barras(f.p([x, x], [45.3, 49.4], [.5, .5]), f.p([x, x], [49.4, 49.4], [.5, -.3]), .07, "c_pintura", "#e2ddcc")
    g = Marco(P(576.55, -31.0, 0), NT)
    m.escalera_incendios(g, g.local(P(576.55, -26.6, 0))[0], g.local(P(576.55, -20.4, 0))[0], [F2[0] - .2, F3[0] - .2, F4[0] - .2], vuelo=.9, color="#e2ddcc", slot="c_pintura")
    # tejadillo rojo del cuerpo del extremo oeste, con su bajante verde
    alero(m, f, -550.0, -544.4, 46.9, 1.0, .65, ROJO, ing=(False, False), alza=.45)
    m.bajante(f, -550.1, 36.0, 46.8, color="#2f5d4a", d=.14)
    return m
