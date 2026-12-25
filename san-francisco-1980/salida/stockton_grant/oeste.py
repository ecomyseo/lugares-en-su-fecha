"""790 y 770 California (fotos de Tim Welsh, 1983) y lo menudo de la pieza: antepecho de Stockton y césped del patio."""
from base import *  # noqa: F403
from c600 import calado

GRIS, GRIS2, MARCO = "#aba89f", "#9b988f", "#3f3d38"


def ventanas(m, c, H, marco=MARCO, tipo="abatible", recerco=True):
    for h in H:
        vent(m, c.f, h, tipo, color=marco, paneles=(1, 3))
        m.alfeizar(c.f, h, "c_estuco", GRIS2, orejas=.06)
        if recerco:
            m.recercado(c.f, h, .11, .035, ARQUITRABE, "c_estuco", GRIS2)
        if m.azar.random() < .6:
            chorreton(m, c.f, h.a, h.w, h.b - .1, 1.3, "c_estuco_viejo", GRIS, .25)


def c790(pz):
    m = ligera(pz, "sg_790_california")
    for c in caras("0016854"):
        calle = c.lado in "SWE" and c.L > 3
        cols = {"S": [(q, 1.45) for q in np.arange(451.0, 466, 3.5)], "W": [(q, 1.3) for q in (16.8, 19.9, 23.0, 26.2)],
                "E": [(q, 1.2) for q in (17.5, 21.5, 25.5)]}.get(c.lado, [])
        H = [h for h, _ in huecos(c, cols, [(z, 2.15, "v") for z in (58.0, 61.2, 64.4, 67.4)], prof=.22)] if calle else []
        B = [h for h, _ in huecos(c, cols, [(53.0, 2.6, "b")], prof=.38)] if calle else []
        lienzo(m, c, 70.7, "c_estuco_viejo", GRIS, H + B)
        ventanas(m, c, H, recerco=c.lado != "E")
        for h in B:
            vent(m, c.f, h, "guillotina", color=MARCO)
            m.alfeizar(c.f, h, "c_estuco", GRIS2)
        if calle:
            base = max(min(c.suelos()) + .5, 49.5)
            if c.lado != "E":
                m.sillares(c.f, 0, c.L, base, 56.3, .46, 1.5, "c_estuco_viejo", GRIS2, saliente=.06, junta=.05, bisel=.018, huecos=B, traba=False)
            m.cornisa(c.f, 0, c.L, 56.3, CORNISA, .5, .7, "c_estuco", "#bab7ad")
            m.cornisa(c.f, 0, c.L, 69.65, CORNISA, .42, .6, "c_estuco", "#b3b0a6")
            zocalo(m, c, "c_granito", "#77726a", .45, .09)
            suciedad(m, c, 1.8, .35)
        m.caja(c.f, -.03, c.L + .03, 70.7, 70.82, -.28, .07, "c_estuco", GRIS2, sin=())
    azotea(m, huella("0016854"), 70.1, "#6d6860", casetas=((456, 24, 3.4, 3, 1.9), (463, 20, 1.5, 1.8, 1.2)))


def arco_ciego(m, f, a, z, w, h, color=GRIS):
    """Ventana estrecha en arco con su guardapolvo labrado (estilo español)."""
    hu = Hueco(a, z, w, h, flecha=w / 2, prof=.24)
    m.ventana(f, hu, "fija", color=MARCO, cortina=("visillo", .9))
    m.recercado(f, hu, .12, .06, ARQUITRABE, "c_estuco", "#b5b2a8")
    m.alfeizar(f, hu, "c_estuco", GRIS2, vuelo=.12)
    with m.en(0):
        m.barras(f.p([a, a - .14, a + .14], [z + h + .14, z + h + .2, z + h + .2], .07), f.p([a, a, a], [z + h + .52, z + h + .36, z + h + .36], .07), .07, "c_estuco", "#b5b2a8")
        m.verja(f, a - w / 2 + .04, a + w / 2 - .04, z + .05, .8, .11, .016, color="#24221f", c=-.06, puntas=False)
    return hu


def portada(m, c, q):
    """Portada labrada: arco de medio punto con arquivoltas, columnillas, imposta y tímpano con roleos."""
    f = c.f
    a = c.a(q)
    g = c.suelo_en(a)
    h = Hueco(a, g - .05, 2.3, 4.55, flecha=1.15, prof=.75)
    piedra = "#aaa595"
    with m.en(0, 1):
        for i, (dx, sal) in enumerate(((.62, .13), (.40, .09), (.20, .05))):
            ar = Hueco(a, g, 2.3 + 2 * dx, 4.5 + dx, flecha=1.15 + dx)
            m.recercado(f, ar, .2, sal, ARQUITRABE, "c_estuco", piedra if i % 2 == 0 else "#bbb6a6", hasta_abajo=True)
        for sg in (-1, 1):
            for dx in (.2, .62):
                x = a + sg * (1.15 + dx)
                base_ = f.p(x, g - .02, .13)
                m.torno(base_, [(.15, 0), (.15, .25), (.1, .3), (.09, 3.0), (.1, 3.05), (.11, 3.2), (.17, 3.4)], "c_estuco", "#bbb6a6", 8, marco=f)
                with m.en(0):                                          # fuste entorchado
                    t = np.linspace(0, 1, 22)
                    pts = f.p(x + .1 * np.cos(t * 17), g + .3 + 2.7 * t, .13 + .1 * np.sin(t * 17))
                    m.barras(pts[:-1], pts[1:], .045, "c_estuco", piedra, lados=3)
            m.caja(f, a + sg * 1.15 - .12 + (0 if sg > 0 else -.75), a + sg * 1.15 + .12 + (.75 if sg > 0 else 0), g + 3.38, g + 3.62, 0, .26, "c_estuco", "#bbb6a6", bisel=.03)
    with m.en(0):
        # dovelas labradas: cogollos a lo largo del arco exterior
        for k in np.linspace(.08, math.pi - .08, 15):
            x, y = a + 1.98 * math.cos(k), g + 3.4 + 1.98 * math.sin(k)
            m.torno(f.p(x, y - .09, .08), [(.01, 0), (.1, .03), (.08, .11), (.12, .13), (.01, .18)], "c_estuco", piedra, 7, marco=f)
        for x, y in ((-1.0, 5.45), (1.0, 5.45), (0, 5.75)):           # escudo y roleos sobre la clave
            t = np.linspace(0, 1.7 * math.pi, 16)
            r = .32 * (1 - t / 8)
            pts = f.p(a + x * .6 + r * np.cos(t), g + y + .2 + r * np.sin(t), .1)
            m.barras(pts[:-1], pts[1:], .08, "c_estuco", "#bbb6a6")
    # tímpano y puerta dentro del arco
    m.puerta(f, Hueco(a, g + .03, 1.9, 3.2, prof=.02), hojas=2, color="#33271e", c=-.66, montante=.0)
    q_ = Hueco(a, g + 3.25, 2.3, 1.2, flecha=1.15).arco(14)
    V = f.p(q_[:, 0], q_[:, 1], -.68)
    cen = f.p(a, g + 3.3, -.68)
    m.tri([[cen, V[i + 1], V[i]] for i in range(len(V) - 1)], "c_negro", "#1c1d1f", marco=f)
    with m.en(0):
        for k in np.linspace(.25, math.pi - .25, 7):
            m.barras([cen + f.n * .03], [f.p(a + 1.05 * math.cos(k), g + 3.3 + 1.05 * math.sin(k), -.65)], .045, "c_hierro", "#1b1a18")
        m.escalones(f, a - 1.15, a + 1.15, g - .4, g + .03, .3, "c_granito", "#8f8a80", c0=-.7, n=1)
    return h


def c770(pz):
    m = ligera(pz, "sg_770_california")
    for c in caras("0008252"):
        calle = c.lado == "S" and c.L > 3
        if calle:
            cols = [(473.15, 1.05), (474.75, 1.05), (478.0, 1.3), (481.2, 1.3)]
            H = [h for h, _ in huecos(c, cols, [(z, 2.05, "v") for z in (55.0, 58.3, 61.6, 64.9)], prof=.22)]
            g = c.suelo_en(c.a(473.4))
            baja = []
            a = c.a(473.5)
            baja.append(Hueco(a, g + 1.35, .85, 2.3, flecha=.42, prof=.24))
            arcos = [Hueco(c.a(x), c.suelo_en(c.a(x)) + 2.2, .55, 2.0, flecha=.27, prof=.24) for x in (479.0, 480.1)]
            a = c.a(481.75)
            gar = Hueco(a, c.suelo_en(a) - .05, 1.3, 2.75, prof=.4)
            ap = c.a(476.6)
            gp = c.suelo_en(ap)
            puerta_h = Hueco(ap, gp - .05, 2.3, 4.55, flecha=1.15, prof=.75)
            lienzo(m, c, 68.9, "c_estuco_viejo", GRIS, H + baja + arcos + [gar, puerta_h])
            ventanas(m, c, H, tipo="abatible")
            for h in baja + arcos:
                arco_ciego(m, c.f, h.a, h.b, h.w, h.h)
            m.puerta(c.f, gar, hojas=2, color="#6f6a60", slot="c_pintura", paneles=((.08, .45, 0), (.55, .92, 0)))
            portada(m, c, 476.6)
            # friso labrado sobre la planta baja
            m.cornisa(c.f, 0, c.L, 53.55, CORNISA, .3, .35, "c_estuco", "#b7b4aa", dentellon=.14)
            m.plano(c.f, 0, c.L, 53.9, 54.45, .03, "c_estuco", "#8f8c83")
            with m.en(0):
                for x in np.arange(.3, c.L - .2, .62):
                    m.torno(c.f.p(x, 53.95, .03), [(.02, 0), (.14, .08), (.07, .2), (.16, .34), (.02, .45)], "c_estuco", "#b7b4aa", 8, arco=(-90, 90), marco=c.f)
            m.moldura(c.f, 0, c.L, 54.45, IMPOSTA, .16, .2, "c_estuco", "#b7b4aa")
            m.cornisa(c.f, 0, c.L, 68.1, CORNISA, .34, .55, "c_estuco", "#b3b0a6")
            m.escalera_incendios(c.f, c.a(476.9), c.a(482.4), [55.0 - .15, 58.3 - .15, 61.6 - .15, 64.9 - .15], vuelo=.95, color="#d6d2c4", slot="c_pintura")
            zocalo(m, c, "c_granito", "#77726a", .4, .07)
            suciedad(m, c, 1.8, .35)
        else:
            H = []
            if c.lado in "WE" and c.L > 6:
                H = [h for h, _ in huecos(c, [(q, 1.0) for q in np.arange(17.5, 50, 4.2)], [(z, 1.9, "v") for z in (55.0, 58.3, 61.6, 64.9)], prof=.18)]
            lienzo(m, c, 68.9, "c_estuco_viejo", GRIS2, H)
            for h in H:
                vent(m, c.f, h, "guillotina", color=MARCO)
                m.alfeizar(c.f, h, "c_estuco", GRIS2)
        m.caja(c.f, -.03, c.L + .03, 68.9, 69.02, -.28, .07, "c_estuco", GRIS2, sin=())
    azotea(m, huella("0008252"), 68.4, "#6d6860", casetas=((477, 40, 3.5, 4, 2.6), (480, 28, 2, 2, 1.4)))


def menudo(pz):
    m = ligera(pz, "sg_menudo")
    # antepecho calado del jardín delantero sobre Stockton (dudoso)
    for t0, t1 in ((-13.0, -41.0), (-64.0, -90.0)):
        n = 4
        for i in range(n):
            a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
            g = max(suelo(447.0, a), suelo(447.0, b))
            f = Marco(P(447.0, a, 0), -NT)
            m.caja(f, 0, abs(b - a), min(suelo(447.0, a), suelo(447.0, b)) - .4, g + .15, -.24, .03, "c_estuco", "#d5d2c7")
            calado(m, f, 0, abs(b - a), g + .15, 0, 1.05)
    # césped del patio interior (apenas se ve)
    q = [(490, -38), (527, -38), (527, -70), (490, -70)]
    V = [P(s, t, suelo(s, t) + .05) for s, t in q]
    m.tri([[V[0], V[2], V[1]], [V[0], V[3], V[2]]], "c_estuco_viejo", "#4f6a34")


def construir(pz):
    c790(pz)
    c770(pz)
    menudo(pz)
