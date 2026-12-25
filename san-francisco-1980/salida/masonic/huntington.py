"""Huntington Hotel, 1075 California (Weeks and Day, 1922-24). Composición de referencia/sur_alto (2009 y 2015): ladrillo rojo, dos plantas
de basamento con hiedra, faja de terracota, ocho plantas de ladrillo, dos plantas altas de terracota entre torres con alero de teja."""
from comun import *  # noqa: F403
import cota

LAD, C_LAD = "c_ladrillo_rojo", "#8f4636"
PIE, C_PIE = "c_piedra", "#cfc7b5"
TER, C_TER = "c_terracota", "#c9c2b1"
OCRE = "#a96f47"
BLANCO = "#e9e5da"
Z0 = 88.1                                    # acera
BANDA = (95.7, 96.9)
PISOS = [97.45 + 3.15 * i for i in range(8)]
B2 = (PISOS[-1] + 2.45, PISOS[-1] + 3.55)    # faja bajo las plantas altas: 121,95 a 123,05
ALTOS = [123.45, 126.55]
ZC = 129.4                                   # arquitrabe
ZP = 131.0                                   # azotea (láser)
ZTO = 133.6                                  # alero de las torres


def sillar_esquina(m, f, a, b0, b1, lado):
    n = max(1, round((b1 - b0) / .42))
    L = [(*sorted((a - lado * .035, a + lado * (.55 if i % 2 == 0 else .34))), b0 + (b1 - b0) * i / n + .006, b0 + (b1 - b0) * (i + 1) / n - .006, 0, .035) for i in range(n)]
    with m.en(0, 1):
        m.cajas(f, L, PIE, C_PIE)


def ejes_centro(a0, a1):
    """Nueve ejes: estrecho, ancho, estrecho, ancho, medio, ancho, estrecho, ancho, estrecho."""
    k = [.055, .17, .28, .39, .50, .61, .72, .83, .945]
    return [(a0 + (a1 - a0) * x, t) for x, t in zip(k, "nWnWmWnWn")]


def cara(m, f, L, centro, torres, base, rico=True, hiedra_=False, portal=None, bajos=()):
    """Una fachada entera de L metros. torres = [(a0, a1), ...]; centro = (a0, a1); base = cota a la que baja el muro."""
    H, HB, HA = [], [], []
    ejes = ejes_centro(*centro)
    for b in PISOS:
        for a, t in ejes:
            if t == "W":
                H.append((Hueco(a, b, 1.2, 1.8, prof=.2), "v"))
                H += [(Hueco(a + d, b, .24, 1.8, prof=.16), "r") for d in (-.98, .98)]
            elif t == "m":
                H.append((Hueco(a, b, .95, 1.8, prof=.2), "v"))
            else:
                H.append((Hueco(a, b + .55, .6, 1.1, prof=.18), "p"))
        for t0, t1 in torres:
            w = t1 - t0
            H.append((Hueco(t0 + w * .5, b, 1.3, 1.85, prof=.22), "v"))
            if w > 6.5:
                H.append((Hueco(t0 + w * .15, b + .5, .55, 1.1, prof=.18), "p"))
    bajas = []
    for b, h_ in ((Z0 + .9, 2.2), (Z0 + 4.9, 2.0)):
        for a in np.arange(centro[0] + 1.3, centro[1] - 1.0, 3.0):
            bajas.append(Hueco(float(a), b, 1.25, h_, prof=.22))
        for t0, t1 in torres:
            bajas.append(Hueco((t0 + t1) / 2, b, 1.3, h_, prof=.22))
    if portal:
        quita = [(portal - 3.4, portal + 3.4)] + [(p - 1.5, p + 1.5) for p, _ in bajos]
        bajas = [h for h in bajas if not any(x0 < h.a < x1 for x0, x1 in quita) or h.b > Z0 + 6]
        bajas = [h for h in bajas if not (abs(h.a - portal) < 2.6)]
    arcos = []
    if portal:
        arcos.append(Hueco(portal, Z0 - .15, 3.0, 6.3, flecha=1.5, prof=1.3))
        for p, w in bajos:
            arcos.append(Hueco(p, suelo_a(f, p) - .02, w, 3.1, flecha=w / 2, prof=.45))
    # muros: basamento, ocho plantas y plantas altas
    zsot = []
    if base < Z0 - 3:
        for a in np.arange(1.6, L - 1.2, 2.9):
            g = suelo_a(f, a)
            if g < Z0 - 2.6:
                zsot.append(Hueco(float(a), g + .8, 1.1, 1.5, prof=.2))
        m.muro(f, 0, L, base, Z0 - .6, zsot, "c_estuco", "#c6bca6", orla=0)
        m.caja(f, 0, L, Z0 - .72, Z0 - .5, 0, .12, PIE, C_PIE)
        for h in zsot:
            luna(m, f, h, BLANCO, None, 0)
    else:
        m.muro(f, 0, L, base, Z0 - .6, (), LAD, C_LAD, orla=0)
    m.muro(f, 0, L, Z0 - .6, BANDA[0], bajas + arcos, LAD, C_LAD, orla=0)
    for h in bajas:
        luna(m, f, h, BLANCO, "#cfc7b5", 3 if rico else 0)
        with m.en(0, 1):
            m.caja(f, h.a - h.w / 2 - .12, h.a + h.w / 2 + .12, h.b + h.h, h.b + h.h + .3, 0, .03, PIE, C_PIE)
    for i, b in enumerate(PISOS + [B2[0]]):
        zb = BANDA[1] if i == 0 else PISOS[i - 1] + 2.45
        zt = B2[0] if i == 8 else b + 2.45
        fila = [h for h, _ in H if zb - .2 < h.b < zt] if i < 8 else []
        m.muro(f, 0, L, zb, zt, fila, LAD, C_LAD, orla=.1)
    for h, t in H:
        if t == "r":
            luna(m, f, h, BLANCO, None, 0, .05, False)
        elif rico and h.b < PISOS[1] + 1:
            m.ventana(f, h, "guillotina", BLANCO, paneles=(3, 2), paneles_abajo=(1, 1))
            m.caja(f, h.a - h.w / 2 - .08, h.a + h.w / 2 + .08, h.b - .1, h.b, -.02, .07, PIE, C_PIE)
        else:
            luna(m, f, h, BLANCO, "#c4bcab" if t == "v" else None, 3 if (rico and t == "v") else 0)
        if t != "r":
            with m.en(0):                                      # sardinel de ladrillo sobre el hueco
                m.plano(f, h.a - h.w / 2 - .05, h.a + h.w / 2 + .05, h.b + h.h, h.b + h.h + .24, .006, LAD, "#7a3a2e")
    # faja de terracota con sus paneles tallados
    for bz, bz1 in (BANDA, B2):
        m.muro(f, 0, L, bz, bz1, (), TER, C_TER, orla=0)
        m.moldura(f, 0, L, bz - .08, IMPOSTA, .2, .22, TER, C_TER)
        m.moldura(f, 0, L, bz1 - .12, CORNISA, .32, .3, TER, C_TER)
        with m.en(0, 1):
            for a, t in ejes:
                if t in "Wm":
                    m.caja(f, a - .75, a + .75, bz + .28, bz1 - .3, 0, .045, TER, "#bdb5a2", bisel=.012)
                    with m.en(0):
                        for d in np.linspace(-.5, .5, 5):
                            disco(m, f, a + d, (bz + bz1) / 2 - .02, .11, .04, .075, TER, C_TER, 6)
    # plantas altas: paño de terracota con pilastras y entrepaños ocres
    huecos_a, lunas_a = [], []
    for a, t in ejes:
        if t in "Wm":
            w = 2.15 if t == "W" else 1.35
            huecos_a.append(Hueco(a, ALTOS[0] - .3, w, ZC - ALTOS[0] - .05, prof=.14, jamba=TER, color_jamba=C_TER))
        else:
            lunas_a += [Hueco(a, ALTOS[0] + .5, .55, 1.0, prof=.2), Hueco(a, ALTOS[1] + .4, .55, 1.0, prof=.2)]
    m.muro(f, centro[0], centro[1], B2[1], ZC, huecos_a + lunas_a, TER, C_TER, orla=0)
    for h in lunas_a:
        luna(m, f, h, BLANCO, "#c9c2b1", 0)
    for h in huecos_a:
        c = -h.prof
        ancho = h.w > 1.6
        vs = []
        for b in ALTOS:
            vs.append(Hueco(h.a, b + .1, 1.15 if ancho else .9, 1.85, prof=.14))
            if ancho:
                vs += [Hueco(h.a + d, b + .1, .24, 1.85, prof=.12) for d in (-.86, .86)]
        m.muro(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, vs, TER, OCRE, c=c, orla=0)
        for v in vs:
            v2 = Hueco(v.a, v.b, v.w, v.h, prof=-c + v.prof)
            luna(m, f, v2, BLANCO, None, 3 if v.w > 1 else 0, .06, v.w > .5)
        with m.en(0):
            for d in (-.24, .24):
                disco(m, f, h.a + d, ALTOS[0] + 2.55, .2, c, c + .06, TER, "#d5cfbd", 8)
        with m.en(0, 1):
            for d in ((-.68, .68) if ancho else ()):
                m.caja(f, h.a + d - .06, h.a + d + .06, h.b, h.b + h.h, c, c + .09, TER, OCRE, bisel=.012)
    bordes = sorted({x for h in huecos_a for x in (h.a - h.w / 2 - .24, h.a + h.w / 2 + .24)} | {centro[0] + .3, centro[1] - .3})
    for x in bordes:
        m.pilastra(f, x - .17, x + .17, B2[1] + .2, ZC, .1, TER, "#cec8b8", .3, .4)
    # entablamento, antepecho calado y jarrones
    m.muro(f, centro[0], centro[1], ZC, ZP, (), TER, C_TER, orla=0)
    with m.en(0):
        for x in np.arange(centro[0] + .7, centro[1] - .5, 1.45):
            disco(m, f, float(x), ZC + .4, .14, 0, .06, TER, "#d5cfbd", 7)
    m.cornisa(f, centro[0], centro[1], ZC + .7, CORNISA, .55, .6, TER, C_TER, dentellon=.12 if rico else 0)
    m.caja(f, centro[0], centro[1], ZP + .1, ZP + 1.05, -.4, -.05, TER, "#c2bba9", sin=("abajo",))
    m.caja(f, centro[0], centro[1], ZP + 1.05, ZP + 1.2, -.45, .02, TER, C_TER, sin=())
    with m.en(0):
        for x in np.arange(centro[0] + .5, centro[1] - .4, .55):
            m.cajas(f, [(x - .09, x + .09, ZP + .32, ZP + .85, -.05, -.035)], TER, "#6f695c")
    with m.en(0, 1):
        for x in bordes[::2]:
            m.torno(f.p(x, ZP + 1.2, -.22), [(.13, 0), (.13, .08), (.07, .14), (.2, .34), (.22, .46), (.09, .56), (.12, .62), (.04, .72), (0, .76)], TER, C_TER, 9)
    chorreon(m, f, centro[0], centro[1], B2[0] - 1.6, B2[0], .2)
    chorreon(m, f, centro[0], centro[1], ZC - .2, ZC + .7, .18)
    # torres
    for t0, t1 in torres:
        xm = (t0 + t1) / 2
        arco = Hueco(xm, ALTOS[0] - .2, 1.85, 6.3, flecha=.92, prof=.24, jamba=TER, color_jamba=C_TER)
        chicas = [Hueco(xm + d, b + .5, .45, 1.1, prof=.18) for d in (-(t1 - t0) * .33,) for b in ALTOS] if (t1 - t0) > 6.5 else []
        m.muro(f, t0, t1, B2[1], ZTO - .5, [arco] + chicas, LAD, C_LAD, orla=0)
        for h in chicas:
            luna(m, f, h, BLANCO, "#cfc7b5", 0)
        vs = [Hueco(xm, ALTOS[0] + .1, 1.2, 1.9, prof=.14), Hueco(xm, ALTOS[1] + .1, 1.2, 1.75, prof=.14)]
        m.muro(f, xm - .93, xm + .93, arco.b, arco.b + arco.h, vs, TER, C_TER, c=-.24, orla=0)
        for v in vs:
            luna(m, f, Hueco(v.a, v.b, v.w, v.h, prof=.38), BLANCO, None, 3)
        with m.en(0):
            disco(m, f, xm, ALTOS[0] + 2.55, .42, -.24, -.16, TER, "#d5cfbd", 16)
            disco(m, f, xm, ALTOS[1] + 2.35, .25, -.24, -.16, TER, "#d5cfbd", 8)
        m.recercado(f, arco, .24, .1, slot=TER, color=C_TER)
        # balconcillo
        by = B2[1] - .05
        m.caja(f, xm - 1.5, xm + 1.5, by - .22, by, 0, .75, TER, C_TER, sin=("atras",), bisel=.02)
        m.balaustrada(f, xm - 1.42, xm + 1.42, by, .9, .24, TER, C_TER, c=.62, grueso=.16)
        for d in (-1.1, 1.1):
            mensula(m, f, xm + d, by - .22, .65, .6, .22, C_TER, TER)
        # arquillos y alero de teja
        with m.en(0):
            for x in np.arange(t0 + .35, t1 - .25, .55):
                arq = Hueco(float(x), ZTO - 1.0, .4, .45, flecha=.2)
                m.recercado(f, arq, .09, .09, slot=TER, color=C_TER, hasta_abajo=False)
                mensula(m, f, float(x) + .27, ZTO - .55, .2, .34, .11, C_TER, TER)
        m.muro(f, t0, t1, ZTO - .5, ZTO, (), TER, C_TER, orla=0)
        m.cornisa(f, t0, t1, ZTO - .25, CORNISA, .55, .45, TER, C_TER, vueltas=(1.5, 1.5))
        m.cuad([f.p([t0 - .75, t1 + .75, t1 - .1, t0 + .1], [ZTO + .22, ZTO + .22, ZTO + 1.2, ZTO + 1.2], [.72, .72, -1.3, -1.3])], "c_teja", "#4c362d", marco=f)
        m.cuad([f.p([t0 - .75, t1 + .75, t1 + .75, t0 - .75], [ZTO + .1, ZTO + .1, ZTO + .22, ZTO + .22], .72)], "c_teja", "#3c2b24", marco=f)
        with m.en(0):
            for x in np.arange(t0 - .6, t1 + .65, .27):
                p = f.p(x, [ZTO + .24, ZTO + 1.2], [.74, -1.25])
                m.barras(p[:1], p[1:], .13, "c_teja", "#4f382e", 6)
        for x, l in ((t0, 1), (t1, -1)):
            sillar_esquina(m, f, x, BANDA[1] + .1, B2[0] - .1, l)
            sillar_esquina(m, f, x, B2[1] + .1, ZTO - .6, l)
        chorreon(m, f, t0, t1, ZTO - 2.4, ZTO - .7, .2)
    # hiladas verticales de piedra entre torres y centro
    for x in (centro[0], centro[1]):
        with m.en(0, 1):
            for b in np.arange(BANDA[1] + .1, B2[0] - .4, .84):
                m.cajas(f, [(x - .11, x + .11, b, b + .40, 0, .025), (x - .07, x + .07, b + .42, b + .82, 0, .02)], PIE, C_PIE)
    for x, l in ((0.0, 1), (L, -1)):
        sillar_esquina(m, f, x, Z0 - .5, BANDA[0] - .1, l)
    chorreon(m, f, 0, L, Z0 - 2, Z0 + 1.0, .28)
    if portal:
        portada(m, f, portal, bajos, arcos)
    if hiedra_:
        hiedra(m, f, L, bajas + arcos, portal)


def suelo_a(f, a):
    p = f.p(a, 0, .9)
    return float(cota.cota(p[0], p[1]))


def portada(m, f, x, bajos, arcos):
    arco = arcos[0]
    # dovelas almohadilladas
    cy = arco.b + arco.h - arco.flecha
    n = 13
    for i in range(n):
        g0, g1 = math.pi * i / n + .012, math.pi * (i + 1) / n - .012
        r0, r1 = 1.5, 2.35 if i != n // 2 else 2.55
        g = np.linspace(g0, g1, 3)
        poli = [(x + r0 * math.cos(k), cy + r0 * math.sin(k)) for k in g] + [(x + r1 * math.cos(k), cy + r1 * math.sin(k)) for k in g[::-1]]
        placa(m, f, poli, 0, .16 if i % 2 else .12, PIE, "#c8bfad")
    for l in (-1, 1):
        for j, b in enumerate(np.arange(Z0 - .1, cy - .05, (cy - Z0 + .1) / 9)):
            w = .95 if j % 2 else .75
            m.caja(f, *sorted((x + l * 1.5, x + l * (1.5 + w))), float(b) + .015, float(b) + (cy - Z0 + .1) / 9 - .015, 0, .13, PIE, "#c8bfad", bisel=.03)
    with m.en(0, 1):
        loft(m, f, [(x, cy + 1.55, .2, .14, .08), (x, cy + 1.95, .24, .3, .14), (x, cy + 2.35, .22, .36, .12), (x, cy + 2.6, .15, .2, .06)], PIE, "#c2b9a6", 9)
    # fondo del zaguán: puertas de madera y cristal
    z = -1.25
    m.caja(f, x - 1.5, x + 1.5, Z0 - .5, Z0 + .05, -1.3, .02, "c_granito", "#77706a", sin=("abajo",))
    for d in (-.72, .72):
        h = Hueco(x + d, Z0 + .05, 1.35, 2.9, prof=0)
        m.puerta(f, h, 1, "#2c211a", c=z, paneles=((.10, .34, 0), (.40, .93, 1)))
    m.plano(f, x - 1.45, x + 1.45, Z0 + 2.95, Z0 + 4.5, z, "c_escaparate", "#1c1f20")
    for d in np.linspace(-1.4, 1.4, 7):
        m.caja(f, x + d - .025, x + d + .025, Z0 + 2.95, Z0 + 4.6, z, z + .06, "c_madera", "#2c211a")
    m.plano(f, x - 1.5, x + 1.5, Z0 - .1, Z0 + 6.2, -1.3, "c_madera", "#1d1712")
    for d in (-2.55, 2.55):                                   # faroles
        with m.en(0, 1):
            p = f.p(x + d, Z0 + 2.65, .45)
            m.barras(f.p(x + d, Z0 + 2.5, .1), p, .04, "c_hierro", "#1c1b18")
            m.torno(p, [(0, -.06), (.10, 0), (.17, .42), (.2, .46), (.07, .62), (0, .72)], "c_hierro", "#20201c", 6)
    # balcón de balaustres sobre ménsulas y ventana con frontón y escudo
    by = BANDA[1] - .15
    m.caja(f, x - 4.7, x + 4.7, by - .3, by, 0, 1.0, TER, C_TER, sin=("atras",), bisel=.03)
    m.balaustrada(f, x - 4.6, x + 4.6, by, 1.0, .24, TER, C_TER, c=.84, grueso=.2, pedestales=3.0)
    for d in (-4.2, -2.4, 2.4, 4.2):
        mensula(m, f, x + d, by - .3, .9, 1.0, .34, C_TER, TER)
    h = Hueco(x, PISOS[0], 1.2, 1.8, prof=.2)
    for d in (-.95, .95):
        m.pilastra(f, x + d - .16, x + d + .16, PISOS[0] - .2, PISOS[0] + 2.35, .14, TER, C_TER, .25, .3)
    m.fronton(f, x - 1.3, x + 1.3, PISOS[0] + 2.55, .75, TER, C_TER, .22, .2)
    with m.en(0, 1):
        loft(m, f, [(x, PISOS[0] + 2.6, .2, .1, .05), (x, PISOS[0] + 2.9, .22, .3, .1), (x, PISOS[0] + 3.1, .2, .24, .08), (x, PISOS[0] + 3.22, .17, .09, .04)], TER, "#d3ccb9", 9)
    for p, w in bajos:
        g = suelo_a(f, p)
        h = Hueco(p, g - .02, w, 3.1, flecha=w / 2, prof=.45)
        m.recercado(f, h, .32, .09, slot=PIE, color="#d6cfbf")
        blanca = p < 5
        m.puerta(f, h, 2 if w > 1.5 else 1, "#e6e2d8" if blanca else "#24180f", slot="c_pintura" if blanca else "c_madera", paneles=((.08, .36, 0), (.42, .94, 1)))
    # placas de la carta junto a The Big Four
    with m.en(0, 1):
        p = bajos[-1][0] + 1.75
        g = suelo_a(f, p)
        m.caja(f, p - .42, p + .42, g + 1.25, g + 1.85, 0, .09, "c_bronce", None)
        for d in (-.24, .0, .24):
            m.plano(f, p + d - .09, p + d + .09, g + 1.35, g + 1.75, .095, "c_pintura", "#e4ded0")


def hiedra(m, f, L, huecos, portal):
    """Manto de hiedra sobre las dos plantas bajas: piel ondulada más hojas sueltas que rompen el borde."""
    r = np.random.default_rng(4)
    paso = .22
    xs, ys = np.arange(.75, L - .7, paso), np.arange(Z0 + .2, BANDA[0] - .05, paso)
    from scipy.ndimage import gaussian_filter
    ru = gaussian_filter(r.standard_normal((len(ys), len(xs))), 2.2)
    ru /= ru.std()
    fino = gaussian_filter(r.standard_normal((len(ys), len(xs))), .7)
    hay = np.ones((len(ys) - 1, len(xs) - 1), bool)
    cx, cy = (xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2
    X, Y = np.meshgrid(cx, cy)
    borde = ru[:-1, :-1]
    for h in huecos:
        mx = .16 + .10 * borde
        hay &= ~((np.abs(X - h.a) < h.w / 2 + mx) & (Y > h.b - .2) & (Y < h.b + h.h + .2 + .1 * borde))
    if portal:
        hay &= ~((np.abs(X - portal) < 2.65 + .15 * borde) & (Y < Z0 + 7.3))
        hay &= ~((np.abs(X - portal) < 4.9) & (Y > BANDA[0] - .7))
    hay &= ~((Y < Z0 + 1.0 + .5 * borde) | (Y > BANDA[0] - .35 + .35 * borde))
    C = np.clip(.05 + .045 * ru + .05 * fino, .02, .2)
    j, i = np.nonzero(hay)
    P = lambda jj, ii: f.p(xs[ii], ys[jj], C[jj, ii])
    Q = np.stack([P(j, i), P(j, i + 1), P(j + 1, i + 1), P(j + 1, i)], 1)
    tono = ["#2e4522", "#34502a", "#27391c", "#3c5229", "#4a5a2c"]
    zona = np.clip(((ru[j, i] + 2) * 1.1).astype(int), 0, 4)
    for k, col in enumerate(tono):
        if (zona == k).any():
            m.cuad(Q[zona == k], "masonic_hiedra", col, marco=f)
    with m.en(0):
        n = 2200
        k = r.integers(0, len(j), n)
        a = xs[i[k]] + r.uniform(-.1, .3, n)
        b = ys[j[k]] + r.uniform(-.1, .3, n)
        c = C[j[k], i[k]] + r.uniform(.03, .12, n)
        g = r.uniform(.055, .11, n)
        t = r.uniform(-.9, .9, n)
        sale = r.uniform(.2, .9, n) * g
        u, v = np.sin(t) * g, -np.cos(t) * g
        p0 = f.p(a, b, c)
        p1 = f.p(a + v * .7 + u * .6, b - u * .7 + v * .6, c + sale * .6)
        p2 = f.p(a + u * 1.5, b + v * 1.5, c + sale)
        p3 = f.p(a - v * .7 + u * .6, b + u * .7 + v * .6, c + sale * .6)
        Q = np.stack([p0, p1, p2, p3], 1)
        kk = r.integers(0, 5, n)
        for q, col in enumerate(tono):
            m.cuad(Q[kk == q], "masonic_hiedra", col, marco=f)


def construir(pz):
    m = pz.malla("huntington")
    # ---- California
    f = norte(48.1, -11.2)
    L = 38.7
    cara(m, f, L, (7.6, 31.3), [(0, 7.6), (31.3, L)], Z0 - 1.8, True, True, portal=15.4, bajos=[(2.0, 1.25), (32.6, 1.9)])
    # ---- Taylor (poniente), con su escalera de incendios
    W = 38.7
    g = Marco.calle(9.4, -11.2, 0.0, "oeste")
    base = base_de((9.4, -11.2), (9.4, -49.9))
    cara(m, g, W, (7.6, W - 7.6), [(0, 7.6), (W - 7.6, W)], base, True)
    pisos = [PISOS[0] - .25 + 3.15 * i for i in range(8)] + [ALTOS[0] - .2, ALTOS[1] - .2]
    m.escalera_incendios(g, 8.2, 11.4, pisos, vuelo=.95, color="#a9704c")
    for a in (7.9, 30.8):
        m.bajante(g, a, Z0 - 3, BANDA[0], "c_pintura", "#6c4034")
    # ---- levante
    e = Marco.calle(48.1, -49.8, 0.0, "este")
    cara(m, e, 38.6, (7.6, 31.0), [(0, 7.6), (31.0, 38.6)], base_de((48, -49), (48, -20)), False)
    # ---- sur: ladrillo con ventanas sencillas
    s = Marco.entre(XY(9.4, -49.9), XY(48.1, -49.8), 0.0)
    if s.n @ np.array([*np.subtract(XY(0, -1), XY(0, 0)), 0]) < 0:
        s = Marco.entre(XY(48.1, -49.8), XY(9.4, -49.9), 0.0)
    hs = [Hueco(float(a), b, 1.1, 1.75, prof=.16) for b in PISOS + ALTOS for a in np.arange(2.4, 37.0, 3.3)]
    m.muro(s, 0, 38.7, base_de((9, -50), (48, -50)), ZP, hs, LAD, C_LAD, orla=0)
    for h in hs:
        luna(m, s, h, BLANCO, None, 0)
    m.cornisa(s, 0, 38.7, ZC + .7, CORNISA, .5, .55, TER, C_TER)
    # ---- azotea, casetones y ático del centro
    prisma_st(m, [(9.6, -11.5), (47.9, -11.5), (47.9, -49.6), (9.6, -49.6)], ZP - .5, ZP, "c_cubierta", None)
    prisma_st(m, [(17.5, -20.0), (30.5, -20.0), (30.5, -28.0), (26.5, -28.0), (26.5, -33.0), (17.5, -33.0)], ZP, 136.0, LAD, C_LAD)
    prisma_st(m, [(20.0, -22.0), (27.0, -22.0), (27.0, -29.0), (20.0, -29.0)], 136.0, 143.0, "c_estuco", "#b7ad99")
    prisma_st(m, [(15.0, -34.0), (21.5, -34.0), (21.5, -42.0), (15.0, -42.0)], ZP, 135.0, "c_estuco", "#b0a692")
    with m.en(0, 1):
        for s_, t_ in ((13, -20), (13, -40), (36, -20), (43, -24), (34, -26)):
            m.torno((*XY(s_, t_), ZP), [(.3, 0), (.3, 1.1), (.42, 1.15), (.42, 1.4), (0, 1.55)], "c_acero", "#8d8f8b", 8)
        mastil(m, 31.0, -15.0, ZP, 12.0, .11)
    mobiliario_propio(m, f)


def mobiliario_propio(m, f):
    """Toldos de la entrada y de The Big Four (lona lisa y estructura; las letras son de carteles), mástiles de bandera y jardineras."""
    x = 15.4
    g = suelo_a(f, x)
    zt = g + 3.15
    for d in (-1.75, 1.75):
        for c in (1.55,):
            m.barras(f.p(x + d, g - .05, c), f.p(x + d, zt, c), .065, "c_dorado", None, 8)
            m.torno(f.p(x + d, g, c), [(.12, 0), (.09, .06), (.045, .12)], "c_dorado", None, 8)
    m.toldo(f, x - 1.85, x + 1.85, zt + .55, 1.75, .45, .34, "c_lona", "#1d1d1f", c=.05, tubo="c_dorado")
    # toldo abovedado de The Big Four
    a, w = 32.6, 2.9
    g = suelo_a(f, a)
    zb = g + 2.55
    n = 8
    for i in range(n):
        g0, g1 = math.pi / 2 * i / n, math.pi / 2 * (i + 1) / n
        c0, c1 = .05 + 1.35 * math.sin(g0), .05 + 1.35 * math.sin(g1)
        y0, y1 = zb + .85 * math.cos(g0), zb + .85 * math.cos(g1)
        q = f.p([a - w / 2, a + w / 2, a + w / 2, a - w / 2], [y1, y1, y0, y0], [c1, c1, c0, c0])
        m.cuad([q, q[::-1]], "c_lona", "#c9971f", marco=f)
        for l, s in ((a - w / 2, 0), (a + w / 2, 1)):
            t = np.array([f.p(l, zb, .05), f.p(l, y1, c1), f.p(l, y0, c0)])
            m.tri([t, t[::-1]], "c_lona", "#b98a1a")
    q = f.p([a - w / 2, a + w / 2, a + w / 2, a - w / 2], [zb - .28, zb - .28, zb, zb], 1.4)
    m.cuad([q, q[::-1]], "c_lona", "#c9971f", marco=f)
    with m.en(0):
        for l in (a - w / 2, a + w / 2):
            m.barras(f.p(l, zb + .02, .02), f.p(l, zb + .02, 1.4), .035, "c_dorado", None, 6)
            m.barras(f.p(l, zb + 1.5, .02), f.p(l, zb + .02, 1.38), .02, "c_hierro", "#8a8a86")
    # astas inclinadas del balcón (las banderas no están probadas en 1980: no se ponen)
    for d in (-3.0, 0.6):
        p0, p1 = f.p(x + d, BANDA[1] + .2, .9), f.p(x + d, BANDA[1] + 3.3, 3.2)
        m.barras(p0, p1, .075, "c_acero", "#d8d9d4", 8)
        m.torno(p1, [(0, -.05), (.09, .02), (.07, .12), (0, .15)], "c_dorado", None, 8)
    # jardineras de ladrillo con seto recortado
    r = np.random.default_rng(9)
    for s0, s1 in ((9.6, 14.4), (17.4, 22.4), (24.3, 29.2), (36.1, 41.0), (42.0, 46.6)):
        a0, a1 = 48.1 - s1, 48.1 - s0
        z0 = min(suelo_a(f, a0), suelo_a(f, a1))
        z1 = max(suelo_a(f, a0), suelo_a(f, a1))
        m.caja(f, a0, a1, z0 - .3, z1 + .55, .05, .62, "c_ladrillo_rojo", "#8a4436", sin=("abajo",))
        m.caja(f, a0 - .03, a1 + .03, z1 + .55, z1 + .65, .02, .67, PIE, "#b8ad9a", sin=("abajo",), bisel=.015)
        m.caja(f, a0 + .12, a1 - .12, z1 + .65, z1 + .98, .14, .52, "masonic_hiedra", "#2f4a26", sin=("abajo",), bisel=.08)
        with m.en(0):
            n = int((a1 - a0) * 70)
            a = r.uniform(a0 + .1, a1 - .1, n)
            b = z1 + .72 + r.uniform(0, .3, n)
            c = r.uniform(.14, .55, n)
            p0, p1 = f.p(a, b, c), f.p(a + .07, b + .03, c + .02)
            p2, p3 = f.p(a + .09, b + .09, c + .03), f.p(a + .01, b + .07, c)
            m.cuad(np.stack([p0, p1, p2, p3], 1), "masonic_hiedra", "#40602d", marco=f)
