"""Hotel Mark Hopkins, 999 California. Medidas: huella oficial, láser (tejados.npz) y la foto corregida de perspectiva de 2009
(26,4 px por metro en el plano de la torre; z = 87 + (2290 - y) / 26,4 en la imagen reducida a 1535 px de ancho)."""
from comun import *  # noqa: F403

LAD, LADC = "c_ladrillo_crema", "#998f85"                 # pardo grisáceo de la diapositiva de 1974
TER, TERC = "c_terracota", "#e8e4d6"
TER2 = "#d5cebb"
MARCOV = "#a49c8c"                                     # carpintería parda clara (sfmemory 1292, ampliada)
SILL = "#a29a8c"
BLA, BLA2 = "#f4f2ec", "#e4e1d8"                       # terracota blanca del pórtico
PIEDRA_H = "#cfc8ba"                                    # terracota de las hornacinas y portadas
SUELO_PATIO = 87.35

# torre girada 45 grados (láser): frente B-A mira al noroeste
TA, TB, TC, TD = (165.7, -38.6), (183.6, -21.1), (196.1, -32.9), (178.9, -51.6)
ALA_Z = 139.0
FILAS = [99.25 + 3.25 * k for k in range(12)]          # antepechos del cuerpo (altos 1,75)


def ochavado(pts, ch):
    """Polígono con las esquinas cortadas."""
    out = []
    n = len(pts)
    for i in range(n):
        p, a, b = np.array(pts[i], float), np.array(pts[i - 1], float), np.array(pts[(i + 1) % n], float)
        out.append(tuple(p + (a - p) / np.linalg.norm(a - p) * ch))
        out.append(tuple(p + (b - p) / np.linalg.norm(b - p) * ch))
    return out


def de_ladrillo(m, f, H, palillos=2):
    """Ventanas 6 sobre 1 en el ladrillo, cada una con su dintel a sardinel."""
    ventanas(m, f, H, LAD, LADC, MARCOV, palillos, sill=SILL, seis=True)
    with m.en(0, 1):
        for h in H:
            if h.flecha < 1e-4:
                m.plano(f, h.a - h.w / 2 - .1, h.a + h.w / 2 + .1, h.b + h.h + .005, h.b + h.h + .29, .012, LAD, "#776e66")


def impostas(m, f, a0, a1, v=(0, 0)):
    """Las dos fajas bajas y la cornisa alta de las alas."""
    with m.en(0, 1):
        m.caja(f, a0, a1, 95.25, 96.05, 0.0, .06, TER, TER2, sin=("atras", "lados"))
    m.cornisa(f, a0, a1, 96.05, IMPOSTA, .28, .32, TER, TERC, vueltas=v)
    m.cornisa(f, a0, a1, 94.95, IMPOSTA, .14, .30, TER, TERC, vueltas=v)
    m.cornisa(f, a0, a1, 98.45, IMPOSTA, .22, .36, TER, TERC, vueltas=v)


def coronacion_ala(m, f, L, ejes, v=(0, 0)):
    """Las dos plantas de terracota bajo el antepecho: cornisa, pilastras, ventanas, crestería y pináculos."""
    m.cornisa(f, 0, L, 131.55, CORNISA, .55, .85, TER, TERC, vueltas=v, dentellon=.16)
    H = [Hueco(a + d, b, .92, 1.9, prof=.3) for a, n in ejes for d in ((-.72, .72) if n == 2 else (0,)) for b in (133.0, 135.85)]
    pano(m, f, 0, L, 132.4, 138.2, H, TER, TERC)
    ventanas(m, f, H, TER, TERC, MARCOV, 1)
    bordes = sorted({.28, L - .28, *[(ejes[i][0] + ejes[i + 1][0]) / 2 for i in range(len(ejes) - 1)]})
    for x in bordes:
        with m.en(0, 1):
            m.caja(f, x - .22, x + .22, 132.4, 138.5, 0.0, .20, TER, TERC, sin=("atras", "abajo"))
        with m.en(0):
            m.caja(f, x - .09, x + .09, 132.6, 137.9, .20, .30, TER, TERC, sin=("atras",))
        pinaculo(m, f.p(x, 138.5, .12), 1.9, .17, TER, TERC)
    with m.en(0):
        for a, n in ejes:
            for d in ((-.72, .72) if n == 2 else (0,)):
                m.caja(f, a + d - .5, a + d + .5, 135.0, 135.7, 0.0, .07, TER, TER2, sin=("atras",), bisel=.04)
                florón(m, f, a + d, 137.95, .27, TER, TERC, .0, 8)
    m.cornisa(f, 0, L, 138.2, IMPOSTA, .34, .34, TER, TERC, vueltas=v)
    with m.en(0):
        baranda(m, f, .5, L - .5, 138.5, alto=.8, paso=.52, slot=TER, color=TERC, grueso=.18, radio=.07)
    with m.en(1, 2):
        m.plano(f, 0, L, 138.5, 139.25, 0.0, TER, TERC)


def vano_noble(m, f, a, sue):
    """Gran ventanal en arco de la planta noble, con su arquivolta, columnillas y clave."""
    b0 = 88.3
    h = Hueco(a, b0, 2.5, 6.0, flecha=1.25, prof=.45)
    m.ventana(f, h, "fija", color="#2c2a26", paneles=(3, 4), montante=0.0, marco=.09)
    with m.en(2):
        m.cristal(f, a - 1.25, a + 1.25, b0, b0 + 5.4, .03, (a - 1.25, a + 1.25, b0, b0 + 6), "c_ventana", ("nada", 0))
    m.recercado(f, h, ancho=.34, vuelo=.14, slot=TER, color=TERC, hasta_abajo=False)
    with m.en(0):
        for s in (-1, 1):
            columnilla(m, f, a + s * 1.45, b0, h.h - h.flecha, .13, TER, TERC, c=.1)
        m.caja(f, a - .18, a + .18, b0 + h.h - .05, b0 + h.h + .55, 0.0, .2, TER, TERC, bisel=.05)
        m.barras(f.p([a - 1.25, a - 1.25], [b0 + 3.6, b0 + .1], -.4), f.p([a + 1.25, a + 1.25], [b0 + 3.6, b0 + .1], -.4), .09, "c_pintura", "#2c2a26")
    return h


def jardinera(m, f, a, b):
    """Jardinera de hierro negro bajo las ventanas pequeñas de la planta noble."""
    with m.en(0, 1):
        m.caja(f, a - .72, a + .72, b - .42, b - .04, 0.0, .36, "c_hierro", "#1b1a18", bisel=.02)
    with m.en(0):                                            # la forja: en 1974 no se ven flores
        x = a + np.arange(-6, 7) * .105
        m.barras(f.p(x, b - .04, .34), f.p(x, b + .08, .34), .02, "c_hierro", "#1b1a18")
        m.barras(f.p(a - .66, b + .08, .34), f.p(a + .66, b + .08, .34), .03, "c_hierro", "#1b1a18")


def fachada_ala(m, f, L, arcos, sueltas, v=(0, 0), noble=True, sotano=True):
    """Fachada larga de un ala. arcos: ejes de los ventanales (encima, ventanas en pareja); sueltas: ejes de una sola ventana."""
    ejes = sorted([(a, 2) for a in arcos] + [(a, 1) for a in sueltas])
    base = min(suelo_en(f, a) for a in (0, L / 2, L)) - 1.5
    H = [Hueco(a + d, b, 1.12, 1.75, prof=.24) for a, n in ejes for d in ((-.76, .76) if n == 2 else (0,)) for b in FILAS[:10]]
    pano(m, f, 0, L, 98.8, 131.6, H, LAD, LADC)
    de_ladrillo(m, f, H)
    # planta 2, entre las dos fajas
    H2 = [Hueco(a + d, 96.55, 1.05, 1.55, prof=.24) for a, n in ejes for d in ((-.72, .72) if n == 2 else (0,))]
    pano(m, f, 0, L, 96.3, 98.8, H2, LAD, LADC)
    de_ladrillo(m, f, H2)
    # planta noble
    A = [Hueco(a, 88.3, 2.5, 6.0, flecha=1.25, prof=.45) for a in arcos] if noble else []
    B = [Hueco(a, b, 1.0, h, prof=.26) for a in sueltas for b, h in ((88.6, 2.3), (92.3, 1.9))]
    if not noble:
        B += [Hueco(a + d, b, 1.05, h, prof=.26) for a in arcos for d in (-.76, .76) for b, h in ((88.6, 2.3), (92.3, 1.9))]
    S = []
    if sotano:
        for a, n in ejes:
            if suelo_en(f, a) < 84.6:
                S.append(Hueco(a, 85.2, 1.3, 1.7, prof=.3))
    pano(m, f, 0, L, base, 96.3, A + B + S, LAD, LADC, cortes_b=(87.3,))
    de_ladrillo(m, f, B + S)
    for h in A:
        jambas(m, f, h, TER, TER2)
        vano_noble(m, f, h.a, base)
    with m.en(0):
        for h in B:
            if h.b < 89:
                m.recercado(f, h, ancho=.16, vuelo=.06, slot=TER, color=TERC)
                m.caja(f, h.a - .6, h.a + .6, 91.1, 92.0, 0.0, .1, TER, TERC, bisel=.03)
                escudo(m, f, h.a, 91.55, .1)
    for a in sueltas:
        jardinera(m, f, a, 92.2)
    for x in [(ejes[i][0] + ejes[i + 1][0]) / 2 for i in range(len(ejes) - 1)]:
        florón(m, f, x, 95.65, .26, TER, TERC, .06)
    # zócalo de piedra
    m.cornisa(f, 0, L, 87.3, IMPOSTA, .14, .34, TER, TER2, vueltas=v)
    impostas(m, f, 0, L, v)
    coronacion_ala(m, f, L, ejes, v)


def fachada_sencilla(m, f, L, ejes, base, alto, filas, slot=LAD, color=LADC, alto_v=1.7, cornisa=True):
    H = [Hueco(a, b, 1.1, alto_v, prof=.22) for a in ejes for b in filas if b + alto_v < alto - .4 and b > suelo_en(f, a) + .5]
    pano(m, f, 0, L, base, alto, H, slot, color)
    for h in H:
        jambas(m, f, h, slot, color)
        hoja_guillotina(m, f, h, MARCOV, 0, "#c9c1ac")
    if cornisa:
        m.cornisa(f, 0, L, alto - .45, IMPOSTA, .24, .45, TER, TERC)


def alas(m):
    # ---- ala de California
    f, L = cara((211.6, -15.5), (181.6, -15.5))
    fachada_ala(m, f, L, [4.6, 11.4, 18.2, 25.0], [1.5, 8.0, 14.8, 21.6, 28.3], v=(.5, .5))
    f, L = cara((181.6, -15.5), (181.6, -22.4))          # testero de poniente, junto a la torre
    fachada_ala(m, f, L, [], [L * .5], v=(.4, 0), noble=False, sotano=False)
    f, L = cara((211.6, -35.3), (211.6, -15.5))          # testero de levante, visto al subir la calle
    fachada_ala(m, f, L, [5.2, 13.4], [1.6, 9.3, 17.6], v=(0, .5))
    f, L = cara((193.0, -35.3), (211.6, -35.3))          # espalda, sobre el cuerpo bajo
    fachada_sencilla(m, f, L, [2.2 + 3.6 * i for i in range(5)], 93.0, ALA_Z, FILAS[:10] + [133.0, 135.85])
    # ---- ala de Mason
    f, L = cara((160.4, -37.3), (160.4, -67.2))
    fachada_ala(m, f, L, [4.6, 11.4, 18.2, 25.0], [1.5, 8.0, 14.8, 21.6, 28.3], v=(.5, .5), sotano=False)
    f, L = cara((167.4, -37.3), (160.4, -37.3))          # testero norte, junto a la torre
    fachada_ala(m, f, L, [], [L * .55], v=(0, .4), noble=False, sotano=False)
    f, L = cara((160.4, -67.2), (179.7, -67.2))          # testero sur
    fachada_ala(m, f, L, [5.0, 13.6], [1.6, 9.3, 17.4], v=(.5, 0), noble=False, sotano=False)
    f, L = cara((179.7, -67.2), (179.7, -50.0))          # espalda
    fachada_sencilla(m, f, L, [2.2 + 3.6 * i for i in range(5)], 93.0, ALA_Z, FILAS[:10] + [133.0, 135.85])
    # azoteas y áticos acristalados de cubierta oscura junto a la torre
    for pl in ([(181.6, -15.7), (211.4, -15.7), (211.4, -35.1), (193, -35.1), (181.6, -22.4)], [(160.6, -37.5), (167.2, -37.5), (179.5, -50.2), (179.5, -67.0), (160.6, -67.0)]):
        p = np.array([XY(*q) for q in pl])
        if geo.area(p) < 0:
            p = p[::-1]
        m.tri(np.column_stack([p, np.full(len(p), 138.6)])[triangular(p)], "c_cubierta", "#77726a")
    for pts in ([(182.6, -16.6), (188.0, -16.6), (188.0, -22.0), (182.6, -22.0)], [(161.5, -38.4), (166.9, -38.4), (166.9, -43.8), (161.5, -43.8)]):
        cp = np.mean(pts, 0)
        for i in range(4):
            g, L = cara(pts[(i + 3) % 4] if False else pts[i], pts[(i + 1) % 4])
            if np.dot(st_de(g, L / 2, 1.0) - cp, st_de(g, L / 2, 0.0) - cp) < 0:
                continue
        q = np.array(pts, float)
        for i in range(4):
            a, b = q[i], q[(i + 1) % 4]
            medio = (a + b) / 2 - cp
            g, L = cara(tuple(a), tuple(b))
            if np.dot(np.array(st_de(g, L / 2, 1.0)) - cp, medio) < np.dot(medio, medio):
                g, L = cara(tuple(b), tuple(a))
            H = [Hueco(.9 + 1.75 * k, 139.2, 1.25, 1.7, prof=.12) for k in range(int((L - .4) / 1.75))]
            pano(m, g, 0, L, 138.6, 141.3, H, "c_pintura", "#d8d3c2")
            for h in H:
                hoja_guillotina(m, g, h, "#3a3c3a", 1)
            m.cornisa(g, 0, L, 141.25, IMPOSTA, .25, .25, "c_pintura", "#2d2c2a")
            ci = cp
            cima = PT(ci[0], ci[1], 143.0)
            m.tri([[g.p(0, 141.5, .25), g.p(L, 141.5, .25), cima]], "c_pizarra", "#3a3a3c")


def escudo(m, f, a, z, c):
    """Escudo en su corona, con dos pináculos a los lados (portadas de terracota de 1292 y 1294)."""
    with m.en(0):
        florón(m, f, a, z, .3, TER, PIEDRA_H, c, 10)
        florón(m, f, a, z, .17, TER, TERC, c + .08, 6)
        for s in (-1, 1):
            pinaculo(m, f.p(a + s * .66, z - .45, c + .04), 1.35, .07, TER, PIEDRA_H)


def hornacina(m, f, a):
    """Hornacina con jarrón a cada lado del pórtico: pedestal, pilastrillas, arco, escudo y jardinera de hierro encima."""
    z0 = SUELO_PATIO
    with m.en(0, 1):
        m.caja(f, a - .85, a + .85, z0 - .3, z0 + 1.15, 0.0, .24, TER, PIEDRA_H, sin=("atras", "abajo"), bisel=.04)
        for s in (-1, 1):
            m.caja(f, a + s * .62 - .15, a + s * .62 + .15, z0 + 1.15, 91.0, 0.0, .18, TER, PIEDRA_H, sin=("atras",), bisel=.03)
        m.plano(f, a - .47, a + .47, z0 + 1.15, 90.7, .025, "c_pintura", "#8f887c")
        q = Hueco(a, z0 + 1.15, .86, 90.55 - z0 - 1.15, flecha=.43).arco(10)
        m.barrido(f.p(q[::-1, 0], q[::-1, 1], 0.0), f.n, [(.14, 0), (.14, .12), (0, .12), (0, 0)], TER, TERC, marco=f)
        m.caja(f, a - .85, a + .85, 90.9, 91.1, 0.0, .28, TER, TERC, sin=("atras",))
        m.caja(f, a - .72, a + .72, 91.1, 92.05, 0.0, .1, TER, PIEDRA_H, sin=("atras",), bisel=.03)
        m.torno(f.p(a, z0 + 1.15, .2), [(.2, 0), (.1, .12), (.07, .22), (.2, .42), (.17, .66), (.08, .9), (.13, 1.0), (0, 1.12)], "c_pintura", "#3b3a34", 8, marco=f)
    with m.en(2):
        m.plano(f, a - .75, a + .75, z0, 92.05, .02, TER, PIEDRA_H)
    escudo(m, f, a, 91.55, .1)
    jardinera(m, f, a, 92.55)


def torre(m):
    # ---- frente diagonal B-A, de abajo arriba
    f, L = cara(TB, TA)
    ce = L / 2
    ch = 3.1
    base = 85.0
    pares = [-4.75, -3.35, -.7, .68, 3.33, 4.75]
    sol = [-7.65, 7.6]
    rendija = [-9.3, 9.3]
    H = [Hueco(ce + x, b, 1.12, 1.75, prof=.24) for x in pares + sol for b in FILAS]
    R = [Hueco(ce + x, b + .25, .5, 1.35, prof=.2) for x in rendija for b in FILAS[1:]]
    H2 = [Hueco(ce + x, b, 1.15, hh, prof=.26) for x in sol for b, hh in ((96.3, 1.8), (92.6, 1.7))]
    Hc = [Hueco(ce + x, 139.0, 1.12, 1.9, prof=.3) for x in pares] + [Hueco(ce + x, b, 1.12, 1.9, prof=.24) for x in sol for b in (139.0, 142.1, 145.7)]
    Hl = [Hueco(ce + g + d, 142.35, 1.16, 5.55, flecha=.58, prof=.38) for g in (-4.03, 0, 4.03) for d in (-.68, .68)]
    # paños: el centro, tras el pórtico, va sin huecos hasta la cornisa de este
    pano(m, f, ch, L - ch, base, 98.9, H2, LAD, LADC)
    de_ladrillo(m, f, H2)
    for x in sol:
        hornacina(m, f, ce + x)
    pano(m, f, ch, L - ch, 98.9, 138.2, H + R, LAD, LADC)
    de_ladrillo(m, f, H)
    ventanas(m, f, R, LAD, LADC, MARCOV, 0)
    pano(m, f, ch, L - ch, 138.2, 148.2, Hc + Hl, LAD, LADC)
    de_ladrillo(m, f, Hc)
    for h in Hl:
        jambas(m, f, h, TER, TER2)
        m.ventana(f, h, "guillotina", color=MARCOV, montante=0.0, paneles=(3, 1), reparto=.36)
        with m.en(0):
            m.caja(f, h.a - h.w / 2, h.a + h.w / 2, 144.5, 144.72, -.38, -.24, TER, TER2)
        with m.en(0):
            m.recercado(f, h, ancho=.2, vuelo=.1, slot=TER, color=TERC, hasta_abajo=False)
    # ranuras verticales que separan el paño central
    with m.en(0, 1):
        for x in (-6.45, 6.45):
            m.caja(f, ce + x - .07, ce + x + .07, 99.0, 138.0, 0.0, .07, LAD, "#877866", sin=("atras",))
        m.caja(f, ce - 6.1, ce + 6.1, 137.9, 138.55, 0.0, .28, TER, "#c7b08a", bisel=.05)
    # los tres grupos altos: antepechos labrados, jambas de terracota y columnillas
    for g in (-4.03, 0, 4.03):
        x = ce + g
        with m.en(0, 1):
            for s in (-1.48, 1.48):
                m.caja(f, x + s - .13, x + s + .13, 138.9, 147.4, 0.0, .14, TER, TERC, sin=("atras",))
            m.caja(f, x - 1.6, x + 1.6, 140.95, 142.25, 0.0, .09, TER, TER2, sin=("atras",))
        for y in (138.75, 140.9, 142.1):
            m.cornisa(f, x - 1.62, x + 1.62, y, IMPOSTA, .16, .2, TER, TERC)
        with m.en(0):
            columnilla(m, f, x, 142.35, 4.95, .11, TER, TERC, c=.08)
            m.caja(f, x - .09, x + .09, 139.0, 140.9, 0.0, .14, TER, TERC)
            for d in (-.68, .68):
                florón(m, f, x + d, 141.55, .38, TER, TERC, .09)
    # fajas bajas a los lados del pórtico
    for a0, a1 in ((ch, ce - 6.7), (ce + 6.7, L - ch)):
        impostas(m, f, a0, a1)
        florón(m, f, (a0 + a1) / 2, 95.65, .3, TER, TERC, .06)
    # ---- coronación: medallones, Top of the Mark, escudos, crestería y lucarnas
    cuerpo_alto(m, f, L, ch, principal=True)
    # ---- chaflanes y caras restantes de la torre
    pts = ochavado([TA, TD, TC, TB], ch)
    # pts: A(-B), A(+D), D(-A), D(+C), C(-D), C(+B), B(-C), B(+A)
    lados = [(pts[i], pts[(i + 1) % 8]) for i in range(8)]
    for i, (p, q) in enumerate(lados):
        if i == 7:                                        # el frente, ya hecho
            continue
        g, l = cara(p, q)
        chaflan = i % 2 == 0
        if chaflan:
            Hh = [Hueco(l / 2, b + .2, .55, 1.4, prof=.2) for b in FILAS[1:] + [139.0, 142.1, 145.7]]
        else:
            Hh = [Hueco(l / 2 + d, b, 1.12, 1.75, prof=.24) for d in (-3.6, -2.2, 2.2, 3.6) for b in FILAS + [139.0, 142.4, 145.7]]
        # solo lo que asoma por encima de las alas y del cuerpo bajo
        z0 = 93.0 if i in (2, 3, 4) else 137.0
        if i in (0, 6):
            z0 = 85.0 if i == 6 else 85.0
        Hh = [h for h in Hh if h.b > z0 + 1]
        pano(m, g, 0, l, z0, 148.2, Hh, LAD, LADC)
        if chaflan:
            ventanas(m, g, Hh, LAD, LADC, MARCOV, 0, sill=SILL)
        else:
            de_ladrillo(m, g, Hh)
        cuerpo_alto(m, g, l, 0, principal=False)
    # cubierta oscura en faldones hacia el centro y mástil
    c0 = np.mean([TA, TB, TC, TD], 0)
    pl = ochavado([TA, TD, TC, TB], ch)
    for i in range(8):
        a, b = np.array(pl[i]), np.array(pl[(i + 1) % 8])
        a1, b1 = c0 + (a - c0) * .93, c0 + (b - c0) * .93
        a2, b2 = c0 + (a - c0) * .22, c0 + (b - c0) * .22
        m.cuad([[PT(*a, 153.2), PT(*b, 153.2), PT(*b1, 155.4), PT(*a1, 155.4)]], "c_cubierta", "#5b5751")
        m.cuad([[PT(*a1, 155.4), PT(*b1, 155.4), PT(*b2, 159.5), PT(*a2, 159.5)]], "c_pizarra", "#3b3d40")
        m.tri([[PT(*a2, 159.5), PT(*b2, 159.5), PT(*c0, 160.8)]], "c_pizarra", "#3b3d40")
    p = PT(*c0, 160.6)
    m.torno(p, [(.9, 0), (.8, .9), (.45, 1.1), (.22, 1.6), (.17, 6.0), (.09, 14.0), (.06, 14.2), (.14, 14.35), (0, 14.55)], "c_pintura", "#e8e6de", 8)


def cuerpo_alto(m, f, L, ch, principal):
    """De la faja de medallones al antepecho, sobre una cara de la torre."""
    a0, a1 = ch, L - ch
    ce = L / 2
    w = a1 - a0
    m.cornisa(f, a0, a1, 147.95, IMPOSTA, .22, .3, TER, TERC)
    pano(m, f, a0, a1, 148.2, 149.55, (), TER, TERC)
    if w > 3:
        xs = [ce + x for x in (-5.15, -3.3, -.72, .72, 3.3, 5.15, -7.6, 7.6, -10.6, 10.6)] if principal else [ce + x for x in (-4.6, -1.6, 1.6, 4.6)]
    else:
        xs = [ce]
    for x in xs:
        if a0 + .5 < x < a1 - .5:
            florón(m, f, x, 148.9, .52, TER, TERC, 0.0, 10)
    m.cornisa(f, a0, a1, 149.5, IMPOSTA, .42, .32, TER, TERC)
    # mirador acristalado: banda de vidrio verde azulado entre pilastrillas
    if principal:
        vidrios = [(ce - 5.75, ce + 5.75, 8), (ce - 8.15, ce - 7.05, 1), (ce + 7.05, ce + 8.15, 1)]
    elif w > 3:
        vidrios = [(a0 + 1.2, a1 - 1.2, max(2, int((w - 2.4) / 1.45)))]
    else:
        vidrios = [(a0 + .2, a1 - .2, 2)]
    H = [Hueco((x0 + x1) / 2, 149.85, x1 - x0, 2.95, prof=.16) for x0, x1, _ in vidrios]
    pano(m, f, a0, a1, 149.55, 152.95, H, TER, TERC)
    for (x0, x1, n), h in zip(vidrios, H):
        jambas(m, f, h, TER, TER2)
        m.cristal(f, x0, x1, 149.85, 152.8, -.12, (x0, x1, 149.85, 152.8), "c_escaparate", ("nada", 0))
        with m.en(0, 1):
            e = np.linspace(x0, x1, n + 1)
            L_ = [(x - .05, x + .05, 149.85, 152.8, -.14, -.07) for x in e] + [(x0, x1, y - .05, y + .05, -.14, -.075) for y in (149.9, 151.95, 152.75)]
            m.cajas(f, L_, "c_pintura", "#9a8c6c", sin=("atras",))
    m.cornisa(f, a0, a1, 152.9, IMPOSTA, .3, .28, TER, TERC)
    pano(m, f, a0, a1, 152.95, 154.9, (), TER, TERC)
    m.cornisa(f, a0, a1, 154.7, IMPOSTA, .36, .36, TER, TERC)
    # pilastras, escudos y pináculos
    if principal:
        px = [ce + x for x in (-9.2, -6.4, -2.1, 2.1, 6.4, 9.2)]
        esc = [ce + x for x in (-5.0, -3.3, -.8, .8, 3.3, 5.0)]
    elif w > 3:
        px = list(np.linspace(a0 + .25, a1 - .25, 5))
        esc = [(px[i] + px[i + 1]) / 2 for i in range(4)]
    else:
        px = [a0 + .2, a1 - .2]
        esc = [ce]
    for x in px:
        grande = not principal or abs(x - ce) > 6
        with m.en(0, 1):
            m.caja(f, x - .22, x + .22, 153.1 if (principal and abs(x - ce) < 6) else 149.8, 155.1, 0.0, .24, TER, TERC, sin=("atras", "abajo"))
        with m.en(0):
            m.caja(f, x - .1, x + .1, 153.3, 154.6, .24, .34, TER, TERC, sin=("atras",))
        pinaculo(m, f.p(x, 155.1, .1), 2.0 if grande else 1.3, .19, TER, TERC)
    for x in esc:
        with m.en(0, 1):
            q = [(x - .48, 154.5), (x - .48, 153.9), (x, 153.25), (x + .48, 153.9), (x + .48, 154.5)]
            m.barrido(f.p([p[0] for p in q], [p[1] for p in q], 0.0), f.n, [(.07, 0), (.07, .14), (-.07, .14), (-.07, 0)], TER, TERC, cerrado=True, marco=f)
    with m.en(0):
        baranda(m, f, a0 + .2, a1 - .2, 155.05, alto=.6, paso=.42, slot=TER, color=TERC, grueso=.14, radio=.05)
    # tres lucarnas con su gablete
    if principal:
        for x in (ce - 4.1, ce, ce + 4.1):
            g = f.mueve(0, 0, -.55)
            h = Hueco(x, 155.7, .9, 1.6, flecha=.45, prof=.18)
            m.muro(g, x - .85, x + .85, 154.9, 157.7, [h], TER, TERC, orla=0)
            m.ventana(g, h, "fija", color="#6c6a62", paneles=(1, 2))
            m.fronton(g, x - .9, x + .9, 157.7, 1.1, TER, TERC, vuelo=.14, grueso=.14)
            for s in (-1, 1):
                pinaculo(m, g.p(x + s * .92, 156.6, .06), 2.1, .15, TER, TERC)
            pinaculo(m, g.p(x, 158.75, .0), 1.0, .12, TER, TERC)
            with m.en(0, 1):
                m.caja(g, x - .85, x + .85, 154.9, 157.7, -1.6, -.2, TER, TER2, sin=("atras", "delante", "abajo"))


MACETAS = (.75, 12.45)


def marco_portico():
    g, L = cara(TB, TA)
    return g.mueve(L / 2 - 6.6, 0, 1.1)                # a = 0..13,2


def portico(m):
    """Los tres arcos de terracota de la entrada y el cuerpo de dos plantas de encima, 1,1 m por delante del frente diagonal."""
    g, L = cara(TB, TA)
    f = marco_portico()
    W = 13.2
    piso = SUELO_PATIO
    ejes = [6.6 - 3.95, 6.6, 6.6 + 3.95]
    arcos = [Hueco(a, piso, 2.9, 94.45 - piso, flecha=1.45, prof=.9) for a in ejes]
    m.muro(f, 0, W, piso - 1.5, 94.75, arcos, TER, BLA, orla=.12)
    for a, b in ((0.0, 0.0), (W, -1.1)):                   # costados
        h_, l_ = (f.mueve(0, 0, -1.1, 90), 1.1) if a == 0 else (f.mueve(W, 0, 0, -90), 1.1)
        m.muro(h_, 0, l_, piso - 1.5, 99.0, (), TER, BLA, orla=0)
    for h in arcos:
        a = h.a
        m.recercado(f, h, ancho=.42, vuelo=.18, slot=TER, color=BLA, hasta_abajo=False)
        # fondo: vidriera oscura arriba y puertas giratorias con latón abajo
        z = -.9
        q = Hueco(a, piso, 2.9, 94.45 - piso, flecha=1.45).arco(16)
        luneta = np.vstack([[a - 1.45, piso + 3.6], [a + 1.45, piso + 3.6], q[::-1]])
        p2 = f.p(luneta[:, 0], luneta[:, 1], -.12)
        m.tri(p2[triangular(luneta)], TER, BLA, marco=f)
        with m.en(0):
            qi = Hueco(a, piso + 3.75, 2.55, 94.28 - piso - 3.75, flecha=1.27).arco(16)
            borde = np.vstack([[a - 1.27, piso + 3.75], qi, [a + 1.27, piso + 3.75]])
            m.barrido(f.p(borde[:, 0], borde[:, 1], -.12), f.n, [(.05, 0), (.05, .05), (-.05, .05), (-.05, 0)], TER, BLA, cerrado=True, marco=f)
        with m.en(0, 1):
            m.cajas(f, [(a - 1.45, a + 1.45, piso + 3.45, piso + 3.75, z - .02, -.1)], "c_hierro", "#1e1c18")
            m.cristal(f, a - 1.45, a + 1.45, piso, piso + 3.45, z - .03, (a - 1.45, a + 1.45, piso, piso + 3.45), "c_escaparate", ("nada", 0))
            m.cajas(f, [(a + x - .05, a + x + .05, piso, piso + 3.45, z - .03, z + .06) for x in (-1.4, -.55, .55, 1.4)] + [(a - 1.45, a + 1.45, piso + 2.55, piso + 2.65, z - .03, z + .06), (a - .55, a + .55, piso, piso + .22, z - .03, z + .07)], "c_dorado", "#a88a45")
        with m.en(0):
            for x0 in (-1.36, .62):                       # rejas de los paños laterales
                xs = a + x0 + np.arange(7) * .12
                m.barras(f.p(xs, piso + .1, z + .03), f.p(xs, piso + 2.5, z + .03), .02, "c_dorado", "#9a7d3c")
        with m.en(0):
            m.cajas(f, [(a + x - .02, a + x + .02, piso + .8, piso + 1.7, z + .07, z + .12) for x in (-.14, .14, -.7, .7)], "c_dorado", "#c9a64a")
    # dos peldaños oscuros ante las puertas (diapositiva de 1974)
    with m.en(0, 1):
        m.caja(f, .2, W - .2, piso - .1, piso + .13, 0.0, 1.7, "c_granito", "#4d4943", sin=("atras", "abajo"), bisel=.015)
        m.caja(f, .7, W - .7, piso + .13, piso + .21, 0.0, 1.0, "c_granito", "#56524b", sin=("atras", "abajo"), bisel=.015)
    # medias columnas y pilastras entre arcos
    for x in (.42, 4.63, 8.57, 12.78):
        with m.en(0, 1):
            m.caja(f, x - .48, x + .48, piso, piso + .9, 0.0, .26, TER, BLA, sin=("atras", "abajo"), bisel=.03)
            m.pilastra(f, x - .34, x + .34, piso + .9, 94.55, .2, TER, BLA, basa=.35, capitel=.7)
        with m.en(0):
            for s in (-1, 1):
                if 0 < x + s * .5 < W:
                    columnilla(m, f, x + s * .5, piso + .9, 93.0 - piso - .9, .11, TER, BLA, c=.1)
            m.caja(f, x - .2, x + .2, piso + 1.5, 92.9, .2, .24, TER, BLA, sin=("atras",), bisel=.03)
            florón(m, f, x, 93.55, .2, TER, BLA, .22, 8)
    for x in MACETAS:                                       # macetones blancos con escudo; el árbol lo pone vegetacion (plantas.json)
        m.torno(f.p(x, piso, .75), [(.26, 0), (.22, .1), (.2, .3), (.36, .55), (.42, .95), (.47, .98), (.47, 1.06), (.36, 1.06), (.36, .98)], TER, BLA, 12, marco=f)
        with m.en(0):
            m.plano(f, x - .34, x + .34, piso + .98, piso + 1.0, .75, "c_pintura", "#2a2119")
            q = [(x - .15, piso + .86), (x - .15, piso + .66), (x, piso + .5), (x + .15, piso + .66), (x + .15, piso + .86)]
            T = triangular(q)
            m.tri(f.p([p[0] for p in q], [p[1] for p in q], 1.18)[T], "c_pintura", "#54565a", marco=f)
    # entablamento con faja de medallones
    m.cornisa(f, -.05, W + .05, 94.7, IMPOSTA, .3, .34, TER, BLA, vueltas=(1.1, 1.1), dentellon=.12)
    m.muro(f, 0, W, 94.75, 96.1, (), TER, BLA, orla=0)
    m.cornisa(f, -.05, W + .05, 95.85, IMPOSTA, .22, .26, TER, BLA, vueltas=(1.1, 1.1))
    # planta de las seis ventanas
    H = [Hueco(6.6 + x, 96.2, 1.05, 1.75, prof=.3) for x in (-4.8, -3.4, -.69, .69, 3.4, 4.8)]
    m.muro(f, 0, W, 96.1, 98.4, H, TER, BLA, orla=0, jambas=False)
    ventanas(m, f, H, TER, BLA, "#b9b2a2", 2, seis=True)
    for h in H:
        with m.en(0):
            x = np.arange(h.a - .48, h.a + .49, .12)
            m.barras(f.p(x, 96.2, .09), f.p(x, 96.85, .09), .02, "c_hierro", "#1c1b19")
            for y in (96.25, 96.52, 96.85):
                m.barras(f.p(h.a - .52, y, .09), f.p(h.a + .52, y, .09), .05, "c_hierro", "#1c1b19")
            florón(m, f, h.a, 96.54, .2, "c_hierro", "#151412", .08, 8)
            m.plano(f, h.a - .52, h.a + .52, 96.2, 96.85, .05, "c_hierro", "#262522")
        with m.en(1):
            m.plano(f, h.a - .5, h.a + .5, 96.2, 96.85, .08, "c_hierro", "#2a2926")
        with m.en(0, 1):
            for s in (-.66, .66):
                columnilla(m, f, h.a + s, 96.1, 2.3, .09, TER, BLA, c=.08)
    m.cornisa(f, -.05, W + .05, 98.35, IMPOSTA, .26, .3, TER, BLA, vueltas=(1.1, 1.1), dentellon=.1)
    m.muro(f, 0, W, 98.4, 99.15, (), TER, BLA, orla=0)
    m.cornisa(f, -.05, W + .05, 99.15, IMPOSTA, .2, .22, TER, BLA, vueltas=(1.1, 1.1))
    with m.en(0):
        for x in np.arange(.9, W - .5, .76):
            florón(m, f, float(x), 98.76, .26, TER, TER2, 0.0, 8)
        for x in np.arange(.6, W, .5):
            pinaculo(m, f.p(float(x), 99.37, .0), .5, .07, TER, BLA)
    for x in (.42, 4.55, 8.65, 12.78):
        with m.en(0, 1):
            m.caja(f, x - .3, x + .3, 96.1, 99.4, 0.0, .3, TER, BLA, sin=("atras",), bisel=.04)
        with m.en(0):
            m.caja(f, x - .14, x + .14, 96.5, 98.0, .3, .42, TER, BLA, sin=("atras",), bisel=.04)
            florón(m, f, x, 95.35, .26, TER, BLA, .1, 10)
            # templete de cada machón: dos columnillas, gablete y aguja delante
            for s_ in (-1, 1):
                columnilla(m, f, x + s_ * .26, 96.1, 1.75, .065, TER, BLA, c=.34, n=6)
            m.fronton(f.mueve(0, 0, .42), x - .3, x + .3, 97.85, .45, TER, BLA, vuelo=.08, grueso=.08)
            pinaculo(m, f.p(x, 96.45, .5), 1.0, .085, TER, BLA)
        pinaculo(m, f.p(x, 99.4, .16), 1.35, .2, TER, BLA)
    with m.en(0):                                            # montantes del friso entre los cuatro machones
        for x in (1.1, 2.5, 3.9, 5.2, 6.6, 8.0, 9.3, 10.7, 12.1):
            columnilla(m, f, x, 98.4, .95, .06, TER, BLA, c=.06, n=6)
            pinaculo(m, f.p(x, 99.37, .08), .75, .1, TER, BLA)
    m.tapa(f, [(0, -1.1), (W, -1.1), (W, 0), (0, 0)], 99.3, "c_cubierta", "#8d867a")


def cuerpos_bajos(m):
    """Lo que queda detrás y a levante: el cuerpo de salones, la franja de Pine y el local de una planta junto al aparcamiento."""
    def caja_baja(pl, z, filas, ejes_cada=3.8):
        q = [XY(*p) for p in pl]
        if geo.area(np.array(q)) < 0:
            pl = pl[::-1]
        for i, p in enumerate(pl):
            g, l = cara(p, pl[(i + 1) % len(pl)])
            base = min(suelo_en(g, 0), suelo_en(g, l)) - 1.5
            n = int(l / ejes_cada)
            H = [Hueco(l * (k + .5) / n, b, 1.3, 1.9, prof=.22) for k in range(n) for b in filas if b > suelo_en(g, l * (k + .5) / n) + .6 and b + 2.3 < z]
            pano(m, g, 0, l, base, z + .5, H, LAD, LADC)
            for h in H:
                jambas(m, g, h, LAD, LADC)
                hoja_guillotina(m, g, h, MARCOV, 1, "#c9c1ac")
            m.cornisa(g, 0, l, z + .2, IMPOSTA, .28, .4, TER, TERC)
        P = np.array([XY(*p) for p in pl])
        if geo.area(P) < 0:
            P = P[::-1]
        m.tri(np.column_stack([P, np.full(len(P), z)])[triangular(P)], "c_cubierta", "#807a70")
    caja_baja([(179.9, -35.6), (219.3, -35.6), (219.3, -68.2), (179.9, -68.2)], 94.6, [76.5, 81.0, 86.0, 90.5])
    caja_baja([(161.5, -68.4), (219.3, -68.4), (219.3, -79.0), (161.5, -79.0)], 82.0, [71.0, 75.0, 78.6])
    # local de una planta con fachada a California, junto al paso
    g, l = cara((219.3, -16.0), (211.7, -16.0))
    base = min(suelo_en(g, 0), suelo_en(g, l)) - 1.5
    s0 = suelo_en(g, l / 2)
    h = Hueco(l * .62, s0 + .15, 3.4, 3.0, prof=.5)
    pano(m, g, 0, l, base, 87.2, [h], LAD, LADC)
    jambas(m, g, h, LAD, LADC)
    m.plano(g, h.a - 1.7, h.a + 1.7, h.b - .6, h.b + h.h, -.5, "c_negro", "#141312")
    with m.en(0, 1):
        m.recercado(g, h, ancho=.25, vuelo=.08, slot=TER, color=TERC)
    m.cornisa(g, 0, l, 86.9, IMPOSTA, .3, .4, TER, TERC)
    g2, l2 = cara((219.3, -35.3), (219.3, -16.0))
    base = min(suelo_en(g2, 0), suelo_en(g2, l2)) - 1.5
    pano(m, g2, 0, l2, base, 87.2, [], LAD, LADC)
    m.cornisa(g2, 0, l2, 86.9, IMPOSTA, .3, .4, TER, TERC)
    P = np.array([XY(*p) for p in [(211.7, -16.0), (219.3, -16.0), (219.3, -35.4), (211.7, -35.4)]])
    if geo.area(P) < 0:
        P = P[::-1]
    m.tri(np.column_stack([P, np.full(4, 87.0)])[triangular(P)], "c_cubierta", "#807a70")


def construir(pz):
    m = pz.malla("mark_hopkins")                        # una sola malla: la oclusión ve el edificio entero
    for fn in (alas, torre, portico, cuerpos_bajos):
        fn(m)
