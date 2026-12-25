"""Cathedral House (1051 Taylor, 1912, demolida en 1993; láminas y fotos HABS CA-2352-A), Diocesan House (1055 Taylor) y el colegio de 1965."""
import math

import numpy as np

from lib_cat import *  # noqa: F403

PIE_CH = 88.5                # acera de Taylor ante la casa: origen de las láminas
S_CH, S_CHO = -13.0, -24.9
T0, T1 = 33.6, 64.3
CAL, CAL2 = "#d9d6cc", "#cfccc0"
MADERA = "#6d6a62"
PIZ = "#4a4d52"
LAD = "#8a5a48"


def A(px):
    """Columna de la lámina HABS n.º 2 (px) -> metros desde la esquina sur."""
    return (px - 208) / 1155 * (T1 - T0)


def muro(m, f, a0, a1, b0, b1, huecos, slot, color, c=0.0, orla=0.0, cortes_a=(), cortes_b=(), o=.35):
    """m.muro con un reparto por nivel: de cerca la rejilla para ensuciar; en el 1 solo los cortes junto a los huecos
    (sin ellos la oclusión de los vértices tapados por el recerco mancha el paño); de lejos, sin subdividir."""
    ma = [x for h in huecos for x in (h.a - h.w / 2 - o, h.a + h.w / 2 + o)]
    mb = [y for h in huecos for y in (h.b - o, h.b + h.h + o)]
    n0 = len(m.trozos)
    with m.en(0):
        m.muro(f, a0, a1, b0, b1, huecos, slot, color, c=c, orla=orla, cortes_a=list(cortes_a) + ma, cortes_b=list(cortes_b) + mb)
    with m.en(1):
        m.muro(f, a0, a1, b0, b1, huecos, slot, color, c=c, orla=0, cortes_a=ma, cortes_b=mb)
    with m.en(2):
        m.muro(f, a0, a1, b0, b1, huecos, slot, color, c=c, orla=0)
    m.__dict__.setdefault("_muro", set()).update(id(t[2]) for t in m.trozos[n0:])


def vent(m, f, a, b, w, h, luces=2, c=0.0, color=CAL2, pie=True):
    """Ventana tudor: hueco recto recercado en piedra, maineles, luces de arco y carpintería de madera con cuadrícula."""
    fuera = Hueco(a, b, w, h, prof=.14)
    with m.en(0, 1):
        m.jambas(f, fuera, "c_sillar", color, c)
    wl = (w - .1 * (luces - 1)) / luces
    hs = [Hueco(a - w / 2 + wl / 2 + i * (wl + .1), b + .06, wl, h - .14, flecha=min(wl * .48, .42), prof=.13) for i in range(luces)]
    with m.en(0, 1):
        muro(m, f, a - w / 2, a + w / 2, b, b + h, hs, "c_sillar", color, c=c - .14, orla=0)
    for x in hs:
        m.ventana(f, x, "fija", MADERA, c=c - .14, paneles=(2, 2), marco=.045, cortina=None)
    with m.en(0, 1):
        m.plano(f, a - w / 2, a + w / 2, b, b + h, c - .36, "c_negro")
    with m.en(0, 1):                                     # el recerco también de lejos: tapa la franja oscura del dintel
        cinta(m, f, [(a - w / 2 - .07, b), (a - w / 2 - .07, b + h + .07), (a + w / 2 + .07, b + h + .07), (a + w / 2 + .07, b)], .14, c, c + .06, "c_piedra", CAL)
    perfil_a(m, f, a - w / 2 - .16, a + w / 2 + .16, [(c, b - .18), (c + .07, b - .14), (c + .09, b - .02), (c, b + .03)], "c_piedra", CAL)
    with m.en(0, 1):
        m.caja(f, a - w / 2 - .2, a + w / 2 + .2, b + h + .14, b + h + .25, c, c + .09, "c_piedra", CAL, bisel=.015)
        for x in (a - w / 2 - .2, a + w / 2 + .09):
            m.caja(f, x, x + .11, b + h - .12, b + h + .14, c, c + .08, "c_piedra", CAL)
    return fuera


def buhardilla(m, f, a, c=-.3):
    """Buhardilla de la mansarda: frente de madera, carrillos y tejadillo a dos aguas de pizarra."""
    b0, b1, ap = 13.3, 15.15, 16.25
    w = 1.55
    h = Hueco(a, b0 + .18, 1.02, 1.55, prof=.1)
    muro(m, f, a - w / 2, a + w / 2, b0, b1, [h], "c_pintura", "#bdb8ab", c=c)
    m.ventana(f, h, "abatible", "#d8d4c8", c=c, paneles=(2, 3))
    fondo = c - 1.35
    for x, n in ((a - w / 2, -f.u), (a + w / 2, f.u)):
        caras(m, [f.p(x, b0, c), f.p(x, b1, c), f.p(x, b1, fondo)], n, "c_pizarra", PIZ)
    cim = f.p(a, ap, c)
    caras(m, [f.p(a - w / 2, b1, c), f.p(a + w / 2, b1, c), cim], f.n, "c_pizarra", "#56595e")
    for x in (a - w / 2 - .14, a + w / 2 + .14):
        caras(m, [f.p(x, b1 - .02, c + .12), f.p(a, ap + .08, c + .12), f.p(a, ap + .08, fondo), f.p(x, b1 - .02, fondo)], Z3, "c_pizarra", PIZ)
    with m.en(0):
        cinta(m, f, [(a - w / 2 - .14, b1), (a, ap + .08), (a + w / 2 + .14, b1)], .09, c, c + .13, "c_pintura", "#d8d4c8")
        cinta(m, f, [(a - w / 2 - .14, b1), (a + w / 2 + .14, b1)], .09, c, c + .12, "c_pintura", "#d8d4c8")


def mansarda(m, f, L, a0=0.0):
    caras(m, [f.p(a0, 13.2, 0), f.p(L, 13.2, 0), f.p(L, 16.6, -1.35), f.p(a0, 16.6, -1.35)], f.n + Z3, "c_pizarra", PIZ)
    with m.en(0, 1):
        m.caja(f, a0, L, 16.55, 16.75, -1.5, -1.25, "c_pintura", "#c9c6bc", sin=())


def cornisa_ch(m, f, a0, a1, vuelta=(0, 0)):
    m.cornisa(f, a0, a1, 12.4, kit.IMPOSTA, .42, .8, "c_piedra", "#c4c1b4", vueltas=vuelta)
    with m.en(0):
        for x in np.arange(a0 + .35, a1 - .2, 1.15):
            m.caja(f, x, x + .24, 12.25, 12.55, 0, .26, "c_piedra", "#bebaad", bisel=.03)


def bajante(m, f, a, b0=.9, b1=12.2):
    m.bajante(f, a, b0, b1, color="#8d8f8c", d=.12)
    with m.en(0, 1):
        perfil_a(m, f, a - .2, a + .2, [(0, b1 - .1), (.14, b1 - .05), (.24, b1 + .3), (0, b1 + .3)], "c_acero", "#8d8f8c")


def fachada_taylor(m):
    f = E(S_CH, T0, PIE_CH)
    L = T1 - T0
    tur = (A(346), A(512))
    mir = (22.55, 25.6)
    bajas, p1, p2 = [], [], []
    for px, w in ((290, 1.25), (565, 1.45), (675, 1.6), (910, 1.2), (1016, 1.4), (1145, 1.2), (1195, .7), (1285, 1.2)):
        bajas.append((A(px), 2.4, w, 1.55, 2 if w > 1 else 1))
    for px, w, luces in ((290, 1.05, 1), (566, 1.05, 1), (700, 2.0, 2), (866, 2.0, 2), (1024, 1.05, 1), (1280, 1.05, 1)):
        p1.append((A(px), 5.35, w, 2.85, luces))
    for px, w, luces, b, h in ((290, 1.45, 2, 9.55, 2.35), (566, 1.0, 1, 9.55, 2.35), (670, 1.5, 2, 9.55, 2.35), (785, 1.5, 2, 9.55, 2.35), (898, 1.5, 2, 9.55, 2.35), (1010, 1.0, 1, 9.55, 2.35),
                              (1143, 1.35, 2, 9.2, 2.85), (1278, 1.5, 2, 9.55, 2.35)):
        p2.append((A(px), b, w, h, luces))
    puerta = Hueco(A(785), 1.1, 2.25, 3.35, flecha=.55, prof=.95)
    huecos = [Hueco(a, b, w, h) for a, b, w, h, _ in bajas + p1 + p2] + [puerta]
    fuera = [Hueco((tur[0] + tur[1]) / 2, 1.9, tur[1] - tur[0] - .2, 10.3), Hueco((mir[0] + mir[1]) / 2, 5.3, mir[1] - mir[0] - .2, 3.0)]   # detrás de la torrecilla y el mirador no hay muro visto
    muro(m, f, 0, L, -1.6, 13.2, huecos + fuera, "c_sillar", CAL,
           cortes_a=list(np.arange(2, L, 2.5)) + [x for h in huecos + fuera for x in (h.a - h.w / 2 - .35, h.a + h.w / 2 + .35)],
           cortes_b=[1.0, 3.0, 5.0, 7.0, 9.0, 11.0, 11.7, 12.3] + [y for h in huecos + fuera for y in (h.b - .35, h.b + h.h + .35)])
    for a, b, w, h, l in bajas + p1 + p2:
        vent(m, f, a, b, w, h, l)
    # zócalo de granito e imposta
    for x0, x1 in ((0, tur[0]), (tur[1], puerta.a - 1.5), (puerta.a + 1.5, L)):
        perfil_a(m, f, x0, x1, [(0, -1.5), (.12, -1.5), (.12, .98), (.06, 1.06), (0, 1.06)], "c_granito_claro", "#9f9b92")
    perfil_a(m, f, tur[1], L, [(0, 4.82), (.1, 4.9), (.16, 5.08), (.1, 5.16), (0, 5.2)], "c_piedra", "#c2beb0")
    cornisa_ch(m, f, -.05, tur[0], (1.0, 0))
    cornisa_ch(m, f, tur[1], L + .05, (0, 1.0))
    for px in (225, 622, 1345):
        bajante(m, f, A(px))
    bajante(m, f, A(1215), .9, 5.2)
    # puerta: derrame de arco carpanel, puerta de madera gris con montante y dos luces
    z = -puerta.prof
    m.recercado(f, puerta, .34, .1, slot="c_piedra", color=CAL, c=0)
    with m.en(0, 1):
        for i, (dw, c) in enumerate(((.14, -.14), (.3, -.32))):
            q = Hueco(puerta.a, puerta.b, puerta.w - dw, puerta.h - dw * .6, flecha=puerta.flecha, prof=.1)
            m.recercado(f, q, .09, .06, slot="c_piedra", color=CAL2, c=c)
    fp = f.mueve(0, 0, z)
    a = puerta.a
    with m.en(0, 1, 2):
        m.plano(fp, a - 1.12, a + 1.12, 1.1, 4.45, -.04, "c_madera", "#5d5a54")
    h = Hueco(a, 1.1, 1.3, 2.55, prof=.06)
    m.puerta(fp, h, 1, "#77736a", paneles=((.08, .60, 0), (.66, .94, 0)), c=.06)
    for d in (-.86, .86):
        x = Hueco(a + d, 1.6, .3, 2.0, prof=.05)
        m.ventana(fp, x, "fija", "#77736a", c=.02, paneles=(1, 1), cortina=("visillo", .8))
    mont = Hueco(a, 3.75, 1.3, .55, prof=.05)
    m.ventana(fp, mont, "fija", "#77736a", c=.02, cortina=("nada", 0))
    with m.en(0):
        cinta(m, fp, [(a - .72, 3.2), (a - .72, 3.55), (a - .55, 3.72), (a + .55, 3.72), (a + .72, 3.55), (a + .72, 3.2)], .07, 0, .08, "c_madera", "#6b675f")
        for d in (-.33, -.1, .1, .33):
            cinta(m, fp, ojiva(a + d, 3.05, .2, .9, 5)[0], .03, .0, .045, "c_madera", "#8a867c")
        for dx in (-.01, .01):
            pass
        fuste(m, *_st(fp, a, .45), PIE_CH + 4.22, PIE_CH + 4.34, .17, "c_hierro", "#3a3833", 8, tapa=True)          # plafón del zaguán
    caras(m, [f.p(a - 1.12, 1.1, 0), f.p(a + 1.12, 1.1, 0), f.p(a + 1.12, 1.1, z), f.p(a - 1.12, 1.1, z)], Z3, "c_granito_claro", "#aaa79d")
    with m.en(0, 1):                                                           # friso bajo la leyenda (el escudo y las letras, en «carteles»)
        m.caja(f, a - 2.3, a + 2.3, 5.16, 5.24, 0, .06, "c_piedra", "#c2beb0")
    # escalinata de granito entre muretes: 7 peldaños
    for i in range(7):
        z1 = PIE_CH + 1.1 - i * .1571
        caja_st(m, S_CH - .1, S_CH + .12 + i * .235, T0 + a - 1.45, T0 + a + 1.45, PIE_CH - 1.2, z1, "c_granito_claro", "#b2afa6", sin="b")
    # torrecilla poligonal
    _saliente(m, f, [(tur[0], 0), (tur[0] + .85, 1.0), (tur[1] - .85, 1.0), (tur[1], 0)], -1.6, 15.35,
              [(2.4, 1.55), (5.35, 2.85), (9.55, 2.35), (13.45, 1.6)], techo=16.9)
    # mirador de la primera planta
    _saliente(m, f, [(mir[0], 0), (mir[0] + .55, .6), (mir[1] - .55, .6), (mir[1], 0)], 4.85, 8.75, [(5.35, 2.85)], suelo_volado=True)
    for i in range(1, 8):
        if i != 2:
            pass
    for px in (290, 592, 725, 857, 990, 1123, 1255):
        buhardilla(m, f, A(px))
    mansarda(m, f, L)


def _st(f, a, c):
    p = f.p(a, 0, c)
    s, t = geo.a_calle(p[0], p[1])
    return float(s), float(t)


def _saliente(m, f, planta, b0, b1, pisos, techo=None, suelo_volado=False):
    pts = [f.p(a, 0, c) for a, c in planta]
    for p0, p1 in zip(pts[:-1], pts[1:]):
        g = Marco.entre((p0[0], p0[1]), (p1[0], p1[1]), PIE_CH)
        L = float(np.hypot(*(p1 - p0)[:2]))
        luces = 2 if L > 1.6 else 1
        w = min(L - .34, 1.9 if luces == 2 else .75)
        hs = [Hueco(L / 2, b, w, h) for b, h in pisos]
        muro(m, g, 0, L, b0, b1, hs, "c_sillar", CAL)
        for b, h in pisos:
            vent(m, g, L / 2, b, w, h, luces)
        for y in (b0 + (5.0 - b0 if b0 < 0 else 0), b1 - .12):
            perfil_a(m, g, -.04, L + .04, [(0, y - .12), (.09, y - .08), (.14, y + .1), (0, y + .14)], "c_piedra", "#c2beb0")
        if b0 < 0:
            perfil_a(m, g, -.04, L + .04, [(0, -1.5), (.12, -1.5), (.12, .98), (.06, 1.06), (0, 1.06)], "c_granito_claro", "#9f9b92")
            cornisa_ch(m, g, 0, L)
    st = [_st(f, a, c) for a, c in planta]
    if techo:
        cim = P(*_st(f, (planta[0][0] + planta[-1][0]) / 2, -.2), PIE_CH + techo)
        todos = st + [_st(f, planta[-1][0], -1.4), _st(f, planta[0][0], -1.4)]
        for p, q in zip(todos, todos[1:] + todos[:1]):
            caras(m, [P(*p, PIE_CH + b1), P(*q, PIE_CH + b1), cim], Z3, "c_pizarra", "#585b60")
    else:
        poligono_h(m, st, PIE_CH + b1, "c_cubierta", "#5d5f61")
    if suelo_volado:
        poligono_h(m, st, PIE_CH + b0, "c_piedra", "#b9b5a8", arriba=False)


def fachada_terraza(m):
    f = O(S_CHO, T1, PIE_CH)
    L = T1 - T0
    a_de = lambda px: (px - 340) / 1245 * L
    bajas = [(565, 2.0, 2), (650, 2.0, 2), (738, 2.0, 2), (1122, 1.6, 2), (1255, 1.6, 2), (975, .8, 1)]
    altas = [440, 580, 720, 862, 1145, 1285, 1480]
    hv = [(a_de(px), 5.65 if w > 1 else 6.2, w, 2.35 if w > 1 else 1.3, l) for px, w, l in bajas]
    hv += [(a_de(px), 9.55, 1.5, 2.2, 2) for px in altas] + [(a_de(1390), 10.3, .8, 1.2, 1)]
    pd = Hueco(a_de(866), 4.7, 1.7, 2.7, prof=.3)
    ps = Hueco(a_de(1412), 4.7, 1.0, 2.5, prof=.3)
    tur = Hueco(a_de(990), 11.0, 3.6, 2.2)
    muro(m, f, 0, L, -1.6, 13.2, [Hueco(a, b, w, h) for a, b, w, h, _ in hv] + [pd, ps, tur], "c_sillar", "#cbc8bc",
           cortes_a=list(np.arange(2, L, 2.5)), cortes_b=[4.7, 7.0, 9.0, 11.0])
    for a, b, w, h, l in hv:
        vent(m, f, a, b, w, h, l, color="#c4c0b4")
    m.puerta(f, pd, 2, "#5b5850", paneles=((.08, .42, 0), (.5, .92, 1)), montante=.45)
    m.puerta(f, ps, 1, "#5b5850", paneles=((.08, .42, 0), (.5, .92, 1)))
    for h in (pd, ps):
        with m.en(0, 1):
            m.dintel(f, h, .34, "c_piedra", "#bdb9ac", vuelo=.06)
    # hiladas de ladrillo entre las dos plantas
    for x0, x1 in ((0, tur.a - 1.9), (tur.a + 1.9, L)):
        m.caja(f, x0, x1, 8.45, 9.0, 0, .025, "c_ladrillo_pardo", LAD)
    perfil_a(m, f, 0, L, [(0, 4.55), (.08, 4.6), (.08, 5.1), (0, 5.18)], "c_granito_claro", "#a8a49a")
    cornisa_ch(m, f, -.05, tur.a - 1.9, (1.0, 0))
    cornisa_ch(m, f, tur.a + 1.9, L + .05, (0, 1.0))
    _saliente(m, f, [(tur.a - 1.9, 0), (tur.a - 1.1, .55), (tur.a + 1.1, .55), (tur.a + 1.9, 0)], 11.0, 15.35, [(11.7, 2.5)], techo=17.2, suelo_volado=True)
    for px in (400, 535, 668, 798, 1195, 1350, 1525):
        buhardilla(m, f, a_de(px))
    mansarda(m, f, L)
    for px in (795, 1185, 1310):
        bajante(m, f, a_de(px), 4.8, 12.3)
    with m.en(0):                                                          # focos y cajas de la azotea y el alero
        for px in (850, 1390, 1500):
            m.caja(f, a_de(px), a_de(px) + .45, 13.2, 13.55, -.1, .25, "c_acero", "#77797a", sin=())


def hastiales(m):
    """Los dos testeros de ladrillo con el perfil de la mansarda, y la cubierta plana."""
    F = S_CH - S_CHO
    for f, sur in ((Su(S_CHO, T0, PIE_CH), True), (No(S_CH, T1, PIE_CH), False)):
        vs = [Hueco(F * .45, 9.8, .95, 1.6, flecha=.18, prof=.16), Hueco(F * .45, 5.3, .95, 1.9, flecha=.18, prof=.16)]
        muro(m, f, 0, F, -1.6, 13.4, vs, "c_ladrillo_pardo", LAD, cortes_a=list(np.arange(2, F, 2)), cortes_b=[3, 6, 9, 11])
        for h in vs:
            m.ventana(f, h, "guillotina", "#d5d0c4", paneles=(2, 2))
            m.alfeizar(f, h, "c_piedra", "#bdb9ac")
        prof = [(0, 13.4), (F, 13.4), (F - 1.4, 17.15), (1.4, 17.15)]
        bloque(m, f, prof, -.45, 0, "c_ladrillo_pardo", LAD)
        with m.en(0, 1):
            cinta(m, f, [(0, 13.4), (1.4, 17.15), (F - 1.4, 17.15), (F, 13.4)], .16, -.45, .07, "c_granito_claro", "#8f8b84")
        with m.en(0):                                                      # esquinas de caliza que doblan desde las fachadas
            for i in range(30):
                largo = .55 if i % 2 else .32
                for x0, x1 in ((0, largo), (F - largo, F)):
                    m.caja(f, x0, x1, .1 + i * .41, .1 + i * .41 + .39, 0, .03, "c_sillar", "#cfccc0", bisel=.008)
    poligono_h(m, [(S_CHO + 1.35, T0), (S_CH - 1.35, T0), (S_CH - 1.35, T1), (S_CHO + 1.35, T1)], PIE_CH + 16.55, "c_cubierta", "#55575a")
    # claraboyas, ventiladores y las dos chimeneas metálicas del testero sur
    for s, t, ds, dt in ((-20.6, 35.8, 1.3, 2.0), (-17.3, 35.8, 1.3, 2.0), (-19.5, 47.5, .9, 2.4), (-19.0, 61.0, 1.6, 1.4)):
        caja_st(m, s, s + ds, t, t + dt, PIE_CH + 16.55, PIE_CH + 16.95, "c_acero", "#b9bcbc", sin="ab")
        for u, v in ((s, s + ds / 2), (s + ds, s + ds / 2)):
            caras(m, [P(u, t, PIE_CH + 16.95), P(u, t + dt, PIE_CH + 16.95), P(v, t + dt, PIE_CH + 17.35), P(v, t, PIE_CH + 17.35)], Z3, "c_pintura", "#8b969c")
    with m.en(0, 1):
        for s in (-19.6, -18.6):
            m.torno(P(s, T0 + .7, PIE_CH + 16.6), [(.2, 0), (.2, 1.9), (.26, 2.0), (.26, 2.35), (.05, 2.4)], "c_pintura", "#d6d5cf", n=10)
        for s, t in ((-18.0, 44.0), (-21.0, 56.0), (-16.5, 51.0)):
            m.torno(P(s, t, PIE_CH + 16.55), [(.28, 0), (.28, .35), (.42, .45), (.1, .62)], "c_acero", "#9a9c9c", n=10)


def cathedral_house(pz):
    m = pz.malla("catedral_cathedral_house")
    fachada_taylor(m)
    fachada_terraza(m)
    hastiales(m)
    ensuciar(m, cornisas=(PIE_CH + 12.4, PIE_CH + 4.85, PIE_CH + 9.4), base=88.6, semilla=51, fuerza=.95)


def _cortes(H, o=.35, extra_a=(), extra_b=()):
    """Vértices limpios alrededor de cada hueco: los que quedan bajo el recerco se hornean negros."""
    return {"cortes_a": [x for h in H for x in (h.a - h.w / 2 - o, h.a + h.w / 2 + o)] + list(extra_a),
            "cortes_b": [y for h in H for y in (h.b - o, h.b + h.h + o)] + list(extra_b)}


def diocesan(pz):
    m = pz.malla("catedral_diocesan_house")
    z0, al, cu = 89.0, 97.4, 103.5
    s0, s1, t0, t1 = -23.6, -13.4, 78.0, 95.6
    PIE = "#c9c4b4"
    f = E(s1, t0, z0)
    L = t1 - t0
    hv = []
    for a in (2.4, 6.2, 11.6, 15.2):
        hv.append((a, 1.5, 1.9, 1.9, 2))
    for a in (2.4, 6.2, 9.0, 11.6, 15.2):
        hv.append((a, 5.0, 1.8 if a != 9.0 else .9, 2.0, 2 if a != 9.0 else 1))
    pd = Hueco(8.9, .5, 1.6, 2.9, flecha=.7, prof=.5)
    Hd = [Hueco(a, b, w, h) for a, b, w, h, _ in hv] + [pd]
    muro(m, f, 0, L, -1.6, al - z0, Hd, "c_sillar", PIE, **_cortes(Hd, extra_a=list(np.arange(2, L, 2.5)), extra_b=(1, 4, al - z0 - .9)))
    for a, b, w, h, l in hv:
        vent(m, f, a, b, w, h, l, color="#bdb8a8")
    m.puerta(f, pd, 2, "#4a3426", paneles=((.08, .45, 0), (.52, .94, 0)))
    m.recercado(f, pd, .24, .08, slot="c_piedra", color="#cdc8b8")
    perfil_a(m, f, 0, L, [(0, -1.5), (.1, -1.5), (.1, .9), (0, 1.0)], "c_granito_claro", "#9a968d")
    perfil_a(m, f, 0, L, [(0, 4.3), (.1, 4.4), (.12, 4.55), (0, 4.65)], "c_piedra", "#bdb9ac")
    m.cornisa(f, -.1, L + .1, al - z0 - .4, kit.IMPOSTA, .35, .5, "c_piedra", "#c4c1b4")
    for i in range(5):
        caja_st(m, s1 - .1, s1 + .2 + i * .25, t0 + pd.a - 1.2, t0 + pd.a + 1.2, z0 - 1.2, z0 + .5 - i * .12, "c_granito_claro", "#aeaba2", sin="b")
    for x in (.3, L - .3, 8.9 + 1.9):
        bajante(m, f, x, .9, al - z0 - .5)
    # costados y trasera
    paredes(m, [(s0, t0), (s1 - .02, t0), (s1 - .02, t1), (s0, t1)][3:] + [(s0, t0)], z0 - 1.5, al, "c_sillar", PIE) if False else None
    g = O(s0, t1, z0)
    hv2 = [(a, b, 1.6, 1.8) for a in (3.0, 8.8, 14.6) for b in (1.5, 5.0)]
    Hg = [Hueco(a, b, w, h) for a, b, w, h in hv2]
    muro(m, g, 0, L, -1.6, al - z0, Hg, "c_sillar", PIE, **_cortes(Hg))
    for a, b, w, h in hv2:
        vent(m, g, a, b, w, h, 2, color="#bdb8a8")
    sm = (s0 + s1) / 2
    F = s1 - s0
    for f2 in (Su(s0, t0, z0), No(s1, t1, z0)):
        vs = [Hueco(x, b, 1.4, 1.8) for x in (F * .28, F * .72) for b in (1.5, 5.0)]
        muro(m, f2, 0, F, -1.6, al - z0, vs, "c_sillar", PIE, **_cortes(vs))
        for h in vs:
            vent(m, f2, h.a, h.b, h.w, h.h, 2, color="#bdb8a8")
        bloque(m, f2, [(0, al - z0), (F, al - z0), (F / 2, cu - z0 + .35)], -.45, 0, "c_sillar", PIE)
        with m.en(0, 1):
            cinta(m, f2, [(-.1, al - z0), (F / 2, cu - z0 + .45), (F + .1, al - z0)], .22, -.45, .12, "c_piedra", "#c4c1b4")
            cinta(m, f2, circulo(F / 2, al - z0 + 2.4, .55, 14), .14, 0, .08, "c_piedra", "#c4c1b4", cerrado=True)
        placa(m, f2, circulo(F / 2, al - z0 + 2.4, .52, 14)[:-1], .02, "catedral_vidriera", None)
    for sb in (s0 - .35, s1 + .35):
        caras(m, [P(sb, t0 + .4, al - .1), P(sb, t1 - .4, al - .1), P(sm, t1 - .4, cu), P(sm, t0 + .4, cu)], Z3, "c_pizarra", "#45484c")
    with m.en(0, 1):
        m.barras([P(sm, t0 + .4, cu + .05)], [P(sm, t1 - .4, cu + .05)], .2, "c_pizarra", "#3a3d40")
    for t in (81.5, 85.5, 90.5, 93.0):                                        # buhardillas pequeñas
        sa = s1 - 1.3
        za = al - .1 + (s1 + .35 - sa) / (s1 + .35 - sm) * (cu - al)
        fb = E(sa + .75, t - .45, za - .5)
        h = Hueco(.45, .15, .6, .75, prof=.08)
        muro(m, fb, 0, .9, 0, 1.0, [h], "c_pizarra", "#45484c")
        m.ventana(fb, h, "fija", "#d5d0c4", paneles=(2, 1))
        for x in (-.1, 1.0):
            caras(m, [fb.p(x, .95, .15), fb.p(.45, 1.55, .15), fb.p(.45, 1.55, -1.2), fb.p(x, .95, -1.2)], Z3, "c_pizarra", "#45484c")
        caras(m, [fb.p(0, 1.0, 0), fb.p(.9, 1.0, 0), fb.p(.45, 1.5, 0)], fb.n, "c_pizarra", "#45484c")
    for t in (t0 + .6, t1 - 6.0):                                             # chimeneas
        caja_st(m, sm - 2.2, sm - 1.2, t, t + .8, 98.0, 105.4, "c_sillar", "#bcb7a8")
        caja_st(m, sm - 2.35, sm - 1.05, t - .12, t + .92, 105.4, 105.65, "c_piedra", "#c4c1b4")
    # cuerpo sur, más bajo
    ha = [Hueco(1.8, b, 1.6, 1.8) for b in (1.5, 4.6)] + [Hueco(5.0, b, 1.6, 1.8) for b in (1.5, 4.6)]
    fs = E(-14.2, 72.1, z0)
    muro(m, fs, 0, 5.9, -1.6, 7.2, ha, "c_sillar", PIE, **_cortes(ha, .25))
    for h in ha:
        vent(m, fs, h.a, h.b, h.w, h.h, 2, color="#bdb8a8")
    paredes(m, [(-21.6, 72.1), (-14.2, 72.1), (-14.2, 72.1001), (-21.6, 78.0)], z0 - 1.5, z0 + 7.2, "c_sillar", PIE) if False else None
    caja_st(m, -21.6, -14.65, 72.1, 77.98, z0 - 1.5, z0 + 7.2, "c_sillar", PIE, sin="ab")   # retrasada: a 2 cm tapaba las ventanas
    for tb, nb in ((72.1, -T3), (77.98, T3)):
        caras(m, [P(-14.65, tb, z0 - 1.5), P(-14.2, tb, z0 - 1.5), P(-14.2, tb, z0 + 7.2), P(-14.65, tb, z0 + 7.2)], nb, "c_sillar", PIE)
    for tb in (71.9, 78.2):
        caras(m, [P(-21.8, tb, z0 + 7.2), P(-14.0, tb, z0 + 7.2), P(-14.0, 75.05, z0 + 10.0), P(-21.8, 75.05, z0 + 10.0)], Z3, "c_pizarra", "#45484c")
    for sb, n in ((-21.6, -S3), (-14.25, S3)):
        caras(m, [P(sb, 72.1, z0 + 7.2), P(sb, 78.0, z0 + 7.2), P(sb, 75.05, z0 + 10.0)], n, "c_sillar", PIE)
    ensuciar(m, cornisas=(al - .4, z0 + 4.4), base=89.0, semilla=61, fuerza=.8)


def colegio(pz):
    """Cathedral School for Boys (1965): sin foto ninguna; volumen sobrio de hormigón con bandas de ventanas."""
    m = pz.malla("catedral_colegio")
    s0, s1, t0, t1 = -135.9, -90.8, 73.1, 96.0
    z1 = 113.0
    zb = 98.0
    for f, L in ((E(s1, t0, 0), t1 - t0), (Su(s0, t0, 0), s1 - s0), (No(s1, t1, 0), s1 - s0), (O(s0, t1, 0), t1 - t0)):
        n = int((L - 1) // 3.6)
        hs = [Hueco(.9 + 3.6 * i + 1.3, b, 2.4, 1.7, prof=.2) for i in range(n) for b in (102.2, 105.8, 109.4)]
        m.muro(f, 0, L, zb - 4, z1, hs, "c_hormigon", "#aaa699")
        for h in hs:
            m.cristal(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof, (h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h))
            m.jambas(f, h, "c_hormigon", "#aaa699")
        for y in (101.7, 105.3, 108.9, 112.5):
            m.caja(f, 0, L, y, y + .3, 0, .08, "c_hormigon", "#b6b2a5")
    poligono_h(m, [(s0, t0), (s1, t0), (s1, t1), (s0, t1)], z1 - .3, "c_cubierta", "#5d5f61")


def construir(pz):
    cathedral_house(pz)
    diocesan(pz)
    colegio(pz)
