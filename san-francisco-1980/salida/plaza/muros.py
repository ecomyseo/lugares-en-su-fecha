"""El garaje de 1953-54 por fuera: muro de California, Quincy, Pine y la cara del solar; antepechos y barandillas."""
from arriates import MURO_Q
from base import *  # noqa: F401,F403

CREMA, LADRILLO = "#d8cdb4", "#9c5a45"


def california(pz):
    m = pz.malla("muro_california")
    tope = 30.55
    f = Marco.calle(647.0, -11.0, 0.0, "norte")                            # a crece hacia el oeste; b es la altitud
    s_de = lambda a: 647.0 - a
    z_de = lambda a: acera(s_de(a), -10.6)
    curva = next(d for d in np.linspace(-.6, 8, 200) if eje_esc(d, EANCHO / 2 + .25)[1] <= -11.15)
    a_fin = 647.0 - float(eje_esc(curva, EANCHO / 2 + .25)[0]) - 1.6         # donde el pretil entra en curva a la escalera
    a_esc = 647.0 - 637.4
    boca = Hueco(a_esc, 22.6, 6.0, 3.15, prof=.5)
    # ventanas de cuadrícula metálica en los paños de ladrillo, solo donde quedan por encima de la acera
    ven = [Hueco(a, 26.75, 2.5, 1.55, prof=.20) for a in np.arange(2.3, a_fin - 2, 4.3) if z_de(a + 1.3) < 26.0]
    m.muro(f, 0, a_fin, 19.0, 26.2, [boca], "c_estuco", CREMA, cortes_a=np.arange(.6, a_fin, .9), cortes_b=np.arange(19.5, 26, .7))
    m.muro(f, 0, a_fin, 26.2, 28.9, [boca, *ven], "c_ladrillo_rojo", LADRILLO)
    m.muro(f, 0, a_fin, 28.9, tope, (), "c_estuco", CREMA, cortes_a=np.arange(.6, a_fin, .9), cortes_b=[29.3, 29.9])
    for h in ven:
        m.ventana(f, h, "fija", "#6d726c", "c_pintura", paneles=(5, 3), cortina=("nada", 0), marco=.05)
        m.alfeizar(f, h, "c_hormigon", "#b9b2a2", vuelo=.08, alto=.1)
    for a in np.arange(.15, a_fin, 4.3):                                    # pilastras de estuco entre paños
        a1 = min(a + .55, a_fin)
        zb = z_de(a + .3) - 1.5
        if not (a1 > a_esc - 3.1 and a < a_esc + 3.1):
            m.caja(f, a, a1, zb, 28.9, 0, .07, "c_estuco", CREMA, bisel=.012)
        else:
            m.caja(f, a, a1, 25.9, 28.9, 0, .07, "c_estuco", CREMA, bisel=.012)
    m.moldura(f, 0, a_fin, 28.9, IMPOSTA, .14, .22, "c_hormigon", "#c5bda8")
    m.moldura(f, 0, a_fin, tope - .05, ALBARDILLA, .14, .2, "c_hormigon", "#beb7a5")
    m.plano(f, 0, a_fin, LOSA - .1, tope + .14, -.28, "c_estuco", "#c3b9a2") if False else None
    faja(m, [(647.0 - a_fin, -11.28), (647.0, -11.28)], lambda s, t: LOSA - .05, lambda s, t: tope + .15, "c_estuco", "#c3b9a2")
    superficie(m, box(647.0 - a_fin, -11.3, 647.0, -11.0), tope + .15, "c_hormigon", "#beb7a5")
    # zócalo sucio siguiendo la cuesta
    for a in np.arange(0, a_fin, .8):
        a1 = min(a + .8, a_fin)
        if a1 < a_esc - 3.0 or a > a_esc + 3.0:
            m.cuad([f.p([a, a1, a1, a], [z_de(a) - .3, z_de(a1) - .3, z_de(a1) + .45, z_de(a) + .45], .035)], "c_hormigon", varia("#8a8478", .08))
            with m.en(0):
                m.cuad([f.p([a, a1, a1, a], [z_de(a) + .45, z_de(a1) + .45, z_de(a1) + .45, z_de(a) + .45], [.035, .035, 0, 0])], "c_hormigon", "#9a9488")
    # boca de coches: túnel oscuro, marquesina de hormigón, barras de gálibo y bordes pintados
    a0, a1, b1 = a_esc - 3.0, a_esc + 3.0, 25.75
    zs = min(z_de(a0), z_de(a1))
    m.cuad([f.p([a0, a1, a1, a0], [zs - .3, zs - .3, b1, b1], -7.0)], "c_negro", marco=f)
    m.cuad([f.p([a0, a0, a0, a0], [zs - .3, zs - .3, b1, b1], [-.5, -7, -7, -.5])], "c_hormigon", "#4a4844", marco=f)
    m.cuad([f.p([a1, a1, a1, a1], [zs - .3, zs - .3, b1, b1], [-7, -.5, -.5, -7])], "c_hormigon", "#4a4844", marco=f)
    m.cuad([f.p([a0, a1, a1, a0], [b1, b1, b1, b1], [-.5, -.5, -7, -7])[::-1]], "c_hormigon", "#35332f", marco=f)
    m.cuad([f.p([a0, a1, a1, a0], [z_de(a0) + .01, z_de(a1) + .01, z_de(a1) + .01, z_de(a0) + .01], [.0, .0, -7, -7])], "c_hormigon", "#55534e", marco=f)
    m.caja(f, a0 - .5, a1 + .5, 25.85, 26.12, 0, 1.0, "c_hormigon", "#d6d0c0", bisel=.02, sin=("atras",))
    for a in (a0 - .25, a1 + .05):
        for k in range(6):
            m.caja(f, a, a + .2, z_de(a) + k * .25, z_de(a) + (k + 1) * .25, -.02, .09, "c_pintura", "#d2a62a" if k % 2 else "#23211d")
    m.barras(f.p(a0, b1 - .35, -.15), f.p(a1, b1 - .35, -.15), .11, "c_pintura", "#c9a02c", 8)
    for a in (a0 + .5, a1 - .5):
        m.barras(f.p(a, b1 - .35, -.15), f.p(a, b1, -.15), .02, "c_hierro", "#2a2a28")
    with m.en(0, 1):
        for a in (1.2, 16.0, a_fin - 1.0):
            m.bajante(f, a, z_de(a) - .1, 28.9, color="#b5ac97")
        for a in (13.9, 27.0):                                             # rejillas de ventilación
            zz = z_de(a) + 1.3
            m.caja(f, a, a + .9, zz, zz + .55, 0, .03, "c_hierro", "#3b3a36")
            for k in range(6):
                m.caja(f, a + .04, a + .86, zz + .05 + k * .083, zz + .085 + k * .083, .03, .045, "c_pintura", "#77746b")
    for a in np.arange(1.0, a_fin, 1.9):
        m.manchas((f.p(a, 29.2, -.3).clip(None) - [.45, .45, 0], f.p(a, 29.2, .3) + [.45, .45, 0]), .0)
        p0, p1 = f.p(a - .2, 27.6, -.2), f.p(a + .2, 28.95, .25)
        m.manchas((np.minimum(p0, p1), np.maximum(p0, p1)), .3, "#4a4336", hacia_abajo=True)


def quincy(pz):
    """Canto oeste: paño hasta la acera del callejón, bordillo de coronación y la valla de PZ-106."""
    m = pz.malla("muro_quincy")
    zt = lambda s, t: H(s, t) + .02
    zb = lambda s, t: min(acera(609.2, t), H(s, t)) - 1.5
    t_ini = min(q[1] for q in (eje_esc(d, -EANCHO / 2 - .25) for d in np.linspace(0, ELARGO, 200)) if q[0] <= 610.0)
    pts = [(610.0, t) for t in np.linspace(t_ini, -91.0, 60)]
    faja(m, pts, zb, zt, "c_estuco", "#b0a48d")
    for a, b in zip(pts[:-1], pts[1:]):
        superficie(m, box(609.75, b[1], 610.05, a[1]), lambda s, t: H(610, t) + .16, "c_hormigon", varia("#aaa597", .06))
    faja(m, [(609.75, a[1]) for a in pts], lambda s, t: H(610, t) - .25, lambda s, t: H(610, t) + .16, "c_hormigon", "#a09b8e")
    faja(m, [(610.05, a[1]) for a in pts[::-1]], lambda s, t: H(610, t) - .02, lambda s, t: H(610, t) + .16, "c_hormigon", "#a09b8e")
    # donde está el muro bajo no hay valla: en las fotos de h. 1956 y de 1974 se ve la calle por encima del muro
    verja(m, [(609.9, t_ini), (609.9, MURO_Q["tramos"][0][0])], lambda s, t: H(610, t) + .16, alto=.95)
    verja(m, [(609.9, MURO_Q["tramos"][-1][1]), (609.9, -86.5)], lambda s, t: H(610, t) + .16, alto=.95)
    s0, s1 = MURO_Q["s"] - MURO_Q["ancho"] / 2, MURO_Q["s"] + MURO_Q["ancho"] / 2
    g = pz.malla("muro_estatua", colision="caja")
    for a, b in MURO_Q["tramos"]:
        cortes = np.linspace(a, b, int(round((a - b) / 2.4)) + 1)
        for u, v in zip(cortes[:-1], cortes[1:]):
            col = varia("#aea799", .05)
            pie, cor = (lambda s, t: H(s, t) - .25), (lambda s, t: H(MURO_Q["s"], t) + MURO_Q["alto"])
            faja(g, [(s1, u), (s1, v)][::-1], pie, cor, "c_hormigon", col)
            faja(g, [(s0, u), (s0, v)], pie, cor, "c_hormigon", col)
            superficie(g, box(s0, v, s1, u), lambda s, t: cor(s, t), "c_hormigon", col)
        for t, orden in ((a, 1), (b, -1)):
            faja(g, [(s0, t), (s1, t)][::orden], pie, cor, "c_hormigon", "#a59e90")
    superficie(m, box(610.05, MURO_Q["tramos"][-1][1], s0 + .02, MURO_Q["tramos"][0][0]), lambda s, t: H(s, t) + .05, "c_hormigon", "#4a3d2f", celda=1.5)      # la tierra de los chopos


def muro_de_pine(pz):
    m = pz.malla("muro_pine")
    f = Marco.calle(616.0, -95.0, 0.0, "sur")
    L = 671.7 - 616.0
    z_de = lambda a: pine(616 + a)
    boca = Hueco(657.4 - 616, 22.6, 6.0, 2.6, prof=.5)
    # el paño sigue la cuesta: se hace por tramos
    cortes = [0, *np.arange(4, L - 4, 4), L]
    cortes = sorted(set([c for c in cortes if not boca.a - 3.6 < c < boca.a + 3.6] + [boca.a - 3.6, boca.a + 3.6]))
    for a0, a1 in zip(cortes[:-1], cortes[1:]):
        m.muro(f, a0, a1, min(z_de(a1), z_de(a0)) - 1.5, H(616 + a0, -94) + .2 if a1 <= 26 else max(H(616 + a0, -94), H(616 + a1, -94)) + .2,
               [boca] if a0 < boca.a < a1 else (), "c_estuco", varia("#b5a58c", .025), cortes_a=np.arange(a0 + 1, a1, 1.0), cortes_b=np.arange(17, 31, 1.2))
        with m.en(0, 1):
            m.caja(f, a1 - .012, a1 + .012, z_de(a1) - .2, H(616 + a1, -94), 0, .006, "c_hormigon", "#8c8070")
        m.cuad([f.p([a0, a1, a1, a0], [z_de(a0) - .3, z_de(a1) - .3, z_de(a1) + .35, z_de(a0) + .35], .03)], "c_hormigon", varia("#8f8779", .06))
    for a0, a1 in ((0, L * .5), (L * .5, L)):
        for i in np.arange(a0, a1, 2.0):
            j = min(i + 2.0, a1)
            zz = max(H(616 + i, -94), H(616 + j, -94)) + .2
            m.caja(f, i, j, zz, zz + .14, -.3, .08, "c_hormigon", "#beb6a3", sin=(), bisel=.01)
    zz = 22.6 + 2.6
    m.cuad([f.p([boca.a - 3, boca.a + 3, boca.a + 3, boca.a - 3], [21.5, 21.5, zz, zz], -6.0)], "c_negro", marco=f)
    m.cuad([f.p([boca.a - 3, boca.a + 3, boca.a + 3, boca.a - 3], [zz, zz, zz, zz], [-.5, -.5, -6, -6])[::-1]], "c_hormigon", "#35332f", marco=f)
    m.caja(f, boca.a - 3.2, boca.a + 3.2, zz, zz + .3, 0, .12, "c_hormigon", "#cfc7b4", bisel=.015)
    m.barras(f.p(boca.a - 3, zz - .3, -.2), f.p(boca.a + 3, zz - .3, -.2), .1, "c_pintura", "#c9a02c", 8)
    for a in np.arange(3.0, L, 6.3):
        p0, p1 = f.p(a - .4, z_de(a) + .2, -.3), f.p(a + .4, H(616 + a, -94), .3)
        m.manchas((np.minimum(p0, p1), np.maximum(p0, p1)), .22, "#4a4336", hacia_abajo=True)
    verja(m, [(616.3, -94.85), (642.0, -94.85), (653.0, -94.85), (671.5, -94.85)], lambda s, t: H(s, -94) + .34, alto=1.05)
    # entrada de Pine con Quincy (PZ-103): rampa corta entre muretes curvos con pasamanos
    za = lambda s, t: acera(s, t) + .005
    a, b, c, d = (610.3, -95.3), (615.8, -95.3), (615.8, -90.5), (610.3, -90.5)
    n = 6
    for i in range(n):
        u, v = i / n, (i + 1) / n
        Q = []
        for s_, w in ((610.05, u), (616.0, u), (616.0, v), (610.05, v)):
            t_ = -95.2 + 5.0 * w
            Q.append(P(s_, t_, pine(s_) * (1 - w) + (H(s_, -90.2) + .012) * w))
        m.cuad([Q], "c_hormigon", varia("#a7a298", .04))
    for s_ in (610.15, 615.9):
        for i in range(n):
            u, v = i / n, (i + 1) / n
            t0, t1 = -95.0 + 4.8 * u, -95.0 + 4.8 * v
            z = H(s_, -90.2)
            superficie(m, box(s_ - .12, t0, s_ + .12, t1), z + .45, "c_hormigon", "#aba698")
            for lado, s2 in ((1, s_ - .12), (-1, s_ + .12)):
                pts = [(s2, t0), (s2, t1)] if lado < 0 else [(s2, t1), (s2, t0)]
                faja(m, pts, lambda x, y: z - 1.2, lambda x, y: z + .45, "c_hormigon", "#a29d90")
        verja(m, [(s_, -94.9), (s_, -90.3)], lambda x, y: H(s_, -90.2) + .45, alto=.45, barrotes=False)


def cara_solar(pz):
    """Cara este del garaje sobre el solar: hormigón liso con dos filas de huecos de ventilación."""
    m = pz.malla("muro_solar")
    f = Marco.calle(671.7, -95.0, 0.0, "este")                              # a crece hacia el norte
    L = 50.0
    tope = lambda a: H(671.6, -95 + a) + .95
    hs = [Hueco(a, b, 3.2, .85, prof=.3) for a in np.arange(3.5, L - 2, 5.0) for b in (22.0, 25.2, 28.1)]
    for a0 in np.arange(0, L, 5.0):
        a1 = a0 + 5.0
        m.muro(f, a0, a1, SOLAR - 1.5, max(tope(a0), tope(a1)), hs, "c_hormigon", varia("#b2a995", .03), fondo="c_negro",
               cortes_a=np.arange(a0 + 1, a1, 1.0), cortes_b=np.arange(21, 31, 1.0))
    for h in hs:
        with m.en(0):
            for x in np.arange(h.a - 1.5, h.a + 1.6, .25):
                m.barras(f.p(x, h.b, -.06), f.p(x, h.b + h.h, -.06), .022, "c_hierro", "#3c3a35")
        m.alfeizar(f, h, "c_hormigon", "#bcb4a0", vuelo=.05, alto=.08)
        p0, p1 = f.p(h.a - 1.0, h.b - 1.6, -.3), f.p(h.a + 1.0, h.b, .3)
        m.manchas((np.minimum(p0, p1), np.maximum(p0, p1)), .28, "#4a4336", hacia_abajo=True)
    for b in (23.6, 26.8):
        m.moldura(f, 0, L, b, IMPOSTA, .1, .2, "c_hormigon", "#bcb4a0")
    faja(m, [(671.45, -95.0), (671.45, -45.0)][::-1], lambda s, t: H(s, t) - .05, lambda s, t: H(671.6, t) + .95, "c_estuco", "#b8ae98")
    for t in np.arange(-95, -45, 2.5):
        superficie(m, box(671.4, t, 671.75, t + 2.5), lambda s, y: H(671.6, y) + .95, "c_hormigon", "#beb6a3")
    for a in (8.0, 27.0, 44.0):
        m.bajante(f, a, SOLAR, tope(a) - .3, color="#9d9685")


def construir(pz):
    california(pz)
    quincy(pz)
    muro_de_pine(pz)
    cara_solar(pz)
