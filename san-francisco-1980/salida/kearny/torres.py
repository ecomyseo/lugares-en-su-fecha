"""Las tres torres: Hartford (650), International Building (601) y Bank of America (555)."""
from comunk import *  # noqa: F403

# ================================================================ Hartford, 650 California
HS0, HS1, HT0, HT1 = 632.6, 671.6, 16.1, 55.3
H_ZOC, H_FILA, H_N = 34.6, 3.87, 32
H_REMATE = H_ZOC + H_N * H_FILA          # 158,4
H_AZOTEA = 163.3                          # láser: 162,7
H_BLANCO = "#e4e1d8"


def _rejilla_hartford(m, f, L, a0=.9):
    """12 huecos por cara y 32 plantas: pieza prefabricada con su abocinado y el vidrio hondo."""
    n = 12
    paso = (L - 2 * a0) / n
    b = H_ZOC + H_FILA * np.arange(H_N)
    a = a0 + paso * np.arange(n)
    A, B = [x.ravel() for x in np.meshgrid(a, b)]

    def rect_(x0, x1, y0, y1, c):
        return f.p(np.stack([x0, x1, x1, x0], 1), np.stack([y0, y0, y1, y1], 1), c)

    def anillo(e, ci, ce):
        """Cuatro trapecios entre el rectángulo de fuera (ci) y el de dentro (ce)."""
        x0, x1, y0, y1, u0, u1, v0, v1 = e
        F = rect_(x0, x1, y0, y1, ci)
        D = rect_(u0, u1, v0, v1, ce)
        return np.stack([np.stack([F[:, i], F[:, (i + 1) % 4], D[:, (i + 1) % 4], D[:, i]], 1) for i in range(4)], 1).reshape(-1, 4, 3)

    ex = (A + .24, A + paso - .24, B + .40, B + H_FILA - .40)          # boca del abocinado
    den = (A + .52, A + paso - .52, B + .86, B + H_FILA - .84)         # hueco del vidrio
    k = m.azar.uniform(.93, 1.04, len(A))                              # cada pieza, de un tono
    base = m.tinte("c_prefabricado", H_BLANCO)

    def col(rep, f_=1.0):
        return np.clip(np.repeat(k, rep)[:, None, None] * base[None, None] * f_ * np.ones((1, 4, 1)), 0, 1)
    with m.en(0):
        m.cuad(anillo((A, A + paso, B, B + H_FILA, *ex), 0, .035), "c_prefabricado", C=col(4), marco=f)     # el bocel de la pieza
        m.cuad(anillo((*ex, *den), .035, -.46), "c_prefabricado", C=col(4, .93), marco=f)
    with m.en(1):
        m.cuad(anillo((A, A + paso, B, B + H_FILA, *den), 0, -.3), "c_prefabricado", C=col(4), marco=f)
    with m.en(2):
        m.plano(f, a0, L - a0, H_ZOC, H_REMATE, 0, "c_prefabricado", H_BLANCO)
        for y in b:                                                  # de lejos: una faja de vidrio por planta y los doce montantes blancos
            m.plano(f, a0 + .4, L - a0 - .4, y + .86, y + H_FILA - .84, .015, "c_pintura", "#3b4046")
        for x in a0 + paso * np.arange(n + 1):
            m.plano(f, x - .5, x + .5, H_ZOC, H_REMATE, .03, "c_prefabricado", H_BLANCO)
    for i_, (x0, x1, y0, y1) in enumerate(zip(*den)):
        t = str(m.azar.choice(["nada", "cortinas", "lamas", "estor"], p=[.5, .2, .18, .12]))
        cort = (t, 0.0 if t == "nada" else float(m.azar.uniform(.3, .95)))
        with m.en(0):
            vidrio(m, f, x0, x1, y0, y1, -.46, cortina=cort)
        with m.en(1):
            vidrio(m, f, x0, x1, y0, y1, -.3, cortina=cort)
        with m.en(0):
            xm = (x0 + x1) / 2
            m.plano(f, xm - .03, xm + .03, y0, y1, -.44, "c_bronce", "#5a4d3e")


def hartford(pz):
    m = pz.malla("hartford")
    F = caras(HS0, HS1, HT0, HT1)
    for nombre, (f, L) in F.items():
        zmin, zmax = pie(f, 0, L)
        _rejilla_hartford(m, f, L)
        # machones de esquina y coronación
        for a0, a1 in ((0, .9), (L - .9, L)):
            m.plano(f, a0, a1, H_ZOC, H_REMATE, .035, "c_prefabricado", H_BLANCO)
        m.caja(f, -.06, L + .06, H_REMATE, H_AZOTEA + 1.1, -.3, .09, "c_prefabricado", "#dedbd2", bisel=.04)
        with m.en(0):
            n = 12
            paso = (L - 1.8) / n
            for i in range(n + 1):
                x = .9 + paso * i
                m.caja(f, x - .07, x + .07, H_ZOC, H_REMATE, 0, .10, "c_prefabricado", "#e9e6de", sin=("atras", "arriba", "abajo"))
        # base (foto del 3-08-1979 desde Kearny): pilares hondos cada dos huecos, huecos altos, faja maciza y una planta de ventanas
        paso2 = (L - 1.8) / 6
        for i in range(7):
            x = .9 + paso2 * i
            ancho = 1.5 if i in (0, 6) else .62
            x = max(ancho / 2, min(L - ancho / 2, x + (-.15 if i == 0 else .15 if i == 6 else 0)))
            m.caja(f, x - ancho / 2, x + ancho / 2, zmin - 1.5, 27.6, -1.3, .14, "c_prefabricado", "#d6d3ca", bisel=.05, sin=("atras", "abajo"))
        m.caja(f, 0, L, 27.6, 30.4, -1.35, .1, "c_prefabricado", "#dad7ce", bisel=.05, sin=("atras",))
        m.caja(f, 0, L, 33.9, H_ZOC, -.9, .06, "c_prefabricado", "#dcd9d0", bisel=.04, sin=("atras",))
        with m.en(0, 1):
            for i in range(25):                                       # nervios verticales de la planta alta
                x = .5 + (L - 1.0) / 24 * i
                m.caja(f, x - .09, x + .09, 30.4, 33.9, -.55, .1, "c_prefabricado", "#d9d6cd", sin=("atras", "abajo", "arriba"))
        m.plano(f, 0, L, H_ZOC - .02, H_ZOC, .06, "c_prefabricado", H_BLANCO)
        # basamento de granito donde la calle baja por debajo del piso de entrada
        piso = max(pie(f, 0, L)[1], 22.4) if nombre == "S" else 22.4
        if zmin < piso - .3:
            m.caja(f, 0, L, zmin - 1.5, piso, -1.6, -.2, "c_granito", "#8d8a84", sin=("atras", "abajo"))
        # vidrio de las dos plantas, tras los pilares
        for y0, y1, vs in ((piso, 27.6, "c_escaparate"), (30.4, 33.9, "c_ventana")):
            m.plano(f, 0, L, y0 - .4, y0, -1.25, "c_granito", "#54504a")
            marco_vidrio(m, f, .6, L - .6, y0, y1, -1.3, montantes=17, travesanos=(y0 + 3.0,) if y1 - y0 > 4 else (), g=.07, color="#4a433a", slot="c_bronce", vslot=vs, cortina=("nada", 0))
        # techo del retranqueo y suelo
        with m.en(0, 1):
            m.tapa(f, [(0, -1.35), (L, -1.35), (L, 0), (0, 0)], piso, "c_granito", "#6d6a64")
    # puertas de entrada a California, cuatro hojas de vidrio y bronce
    f, L = F["S"]
    for i in range(4):
        x = L / 2 - 3.6 + 1.8 * i
        z = suelo(HS0 + x, HT0 - .4)
        m.caja(f, x, x + 1.8, z - .5, max(z, 22.4) + .02, -1.6, -.2, "c_granito", "#77746e")
        marco_vidrio(m, f, x + .06, x + 1.74, max(z, 22.4), max(z, 22.4) + 3.0, -1.22, montantes=0, g=.11, color="#6a5636", slot="c_bronce", vslot="c_escaparate", cortina=("nada", 0))
        with m.en(0):
            ax = x + (1.55 if i % 2 == 0 else .25)
            m.barras(f.p(ax, max(z, 22.4) + .8, -1.12), f.p(ax, max(z, 22.4) + 1.6, -1.12), .04, "c_dorado", None, 8)
    m.cubierta_laser(rect(HS0 + .4, HS1 - .4, HT0 + .4, HT1 - .4), color="#8e8a82", slot_casetas="c_prefabricado", color_casetas="#cfccc4", z_fija=H_AZOTEA)


# ================================================================ International Building, 601 California
IS0, IS1, IT0, IT1 = 665.9, 704.7, -45.3, -10.9
I_PISO = 3.85
I_ATICO = 109.6
I_LOSA = 113.1
I_PANEL, I_OSCURO, I_VIDRIO = "#d8d3c8", "#474c5b", "#cfe0dd"


def international(pz):
    # lunas verde agua claro, como en Tim Welsh, mayo de 1983 (acera norte)
    VERDE_601 = pz.material("kearny_vidrio_601", tipo="cristalera", color=[0.09, 0.23, 0.22], rugosidad=0.06, color_vertice=True, lado_m=1, media=[1, 1, 1])
    m = pz.malla("international")
    F = caras(IS0, IS1, IT0, IT1)
    for nombre, (f, L) in F.items():
        zmin, zmax = pie(f, 0, L)
        base = 24.6 if nombre != "O" else 33.9
        nf = int((I_ATICO - base) / I_PISO)
        base = I_ATICO - nf * I_PISO
        bahia = (L - 2 * (2.4 + 1.7) - 5.6) / 2
        x = np.cumsum([0, 2.4, 1.7, bahia, 5.6, bahia, 1.7, 2.4])
        # machones oscuros
        for i in (1, 5):
            m.caja(f, x[i], x[i + 1], zmin - 1.5, I_ATICO, -.6, .36, "c_pintura", I_OSCURO, bisel=.05, sin=("atras", "abajo"))
        for k in range(nf):
            y0 = base + I_PISO * k
            ya, y1 = y0 + 2.12, y0 + I_PISO                          # ventanas de y0 a ya; antepecho encima
            for i in (2, 4):                                          # los dos paños anchos
                a0, a1 = x[i], x[i + 1]
                w = (a1 - a0) / 3
                for j in range(3):
                    with m.en(0):
                        m.caja(f, a0 + w * j + .015, a0 + w * (j + 1) - .015, ya, y1, -.12, .24, "c_prefabricado", varia(I_PANEL, .025, m.azar), sin=("atras", "lados"))
                with m.en(1, 2):
                    m.plano(f, a0, a1, ya, y1, .2, "c_prefabricado", I_PANEL)
                marco_vidrio(m, f, a0, a1, y0, ya, -.08, montantes=8, g=.055, color="#9aa3a4", vslot=VERDE_601)
            for i, c in ((0, -.55), (6, -.55)):                       # esquinas en diente de sierra
                a0, a1 = x[i], x[i + 1]
                am = a0 + .85 if i == 0 else a1 - .85
                for p, q in ((a0, am), (am, a1)):
                    cc = -.85 if (p == a0) == (i == 0) else -.35
                    with m.en(0):
                        m.caja(f, p + .02, q - .02, ya, y1, -1.3, cc + .3, "c_prefabricado", varia(I_PANEL, .03, m.azar), sin=("atras",))
                    with m.en(1):
                        m.plano(f, p, q, ya, y1, cc + .3, "c_prefabricado", I_PANEL)
                    with m.en(0, 1):
                        marco_vidrio(m, f, p + .04, q - .04, y0, ya, cc, montantes=1 if q - p > 1.2 else 0, color="#9aa3a4", vslot=VERDE_601)
                    with m.en(0):
                        jambas_rect(m, f, p, q, y0, ya, cc + .3, cc, "c_pintura", I_OSCURO)
                with m.en(2):                                            # de lejos, la esquina en un solo paño por planta
                    m.plano(f, a0, a1, ya, y1, -.3, "c_prefabricado", I_PANEL)
                    vidrio(m, f, a0, a1, y0, ya, -.35, VERDE_601)
            # los balcones angulares del eje
            a0, a1 = x[3], x[4]
            u_ = np.linspace(0, 1, 7)
            planta = [(float(a0 + (a1 - a0) * u), float(-.5 + .95 * np.sin(np.pi * u) ** .6)) for u in u_]
            with m.en(0, 1):
                for (p, cp), (q, cq) in zip(planta[:-1], planta[1:]):
                    g = Marco(f.p(p, 0, cp), f.p(q, 0, cq) - f.p(p, 0, cp))
                    lg = float(np.hypot(q - p, cq - cp))
                    m.plano(g, 0, lg, ya - .15, y1 - .02, 0, "c_pintura", I_OSCURO)
            with m.en(2):
                m.plano(f, a0, a1, ya - .15, y1 - .02, .2, "c_pintura", I_OSCURO)
            with m.en(0):
                m.tapa(f, planta, y1 - .02, "c_pintura", "#555a68")
                m.tapa(f, planta, ya - .15, "c_pintura", "#33363f", abajo=True)
            marco_vidrio(m, f, a0, a1, y0, ya - .15, -.95, montantes=3, g=.06, color="#3c414c")
            with m.en(0):
                jambas_rect(m, f, a0, a1, y0, ya, 0, -.95, "c_pintura", "#30333d")
        # planta baja: vestíbulo retranqueado y pilares
        if nombre != "O":
            m.plano(f, 0, L, zmin - 1.5, zmin, -1.5, "c_granito", "#4c4844")
            ini, fin = .3, (L - 17.0 if nombre == "E" else L - .3)
            if nombre == "E":
                _banco(m, f, L - 17.0, L)
            marco_vidrio(m, f, ini, fin, zmin, base - .7, -1.55, montantes=int((fin - ini) / 1.7), travesanos=(zmin + 3.4,), g=.08, color="#3a3834", vslot="c_escaparate", cortina=("nada", 0))
            m.caja(f, 0, fin if nombre == "E" else L, base - .7, base, -1.6, .2, "c_prefabricado", I_PANEL, bisel=.04, sin=("atras",))
            for a in [v for v in np.linspace(x[2], x[5], 5) if v < fin]:
                m.caja(f, a - .3, a + .3, zmin - 1.5, base - .7, -.5, .1, "c_granito", "#3f3d40", bisel=.04, sin=("atras", "abajo"))
            for a0, a1 in (((0, x[1]),) if nombre == "E" else ((0, x[1]), (x[6], L))):
                m.caja(f, a0, a1, zmin - 1.5, base - .7, -1.6, -.3, "c_granito", "#4a4648", sin=("atras", "abajo"))
        else:
            m.plano(f, 0, L, zmin - 1.5, base, -.1, "c_pintura", "#3f3a3d")
        # ático retranqueado: columnas, vidrio y la losa volada con sus puntas
        marco_vidrio(m, f, 1.6, L - 1.6, I_ATICO, I_LOSA, -1.7, montantes=int(L / 1.9), color="#4a5058", cortina=("nada", 0))
        for a in np.linspace(1.6, L - 1.6, 6):
            m.caja(f, a - .22, a + .22, I_ATICO, I_LOSA, -.9, -.45, "c_pintura", "#c9c6bd", bisel=.03)
        m.caja(f, 0, L, I_ATICO - .12, I_ATICO, -1.8, .05, "c_pintura", "#70737c", sin=("atras",))
        m.caja(f, -2.1, L + 2.1, I_LOSA + .45, I_LOSA + 1.05, -1.0, 2.1, "c_prefabricado", "#e4e2da", bisel=.1, sin=("atras",))
        with m.en(0, 1):
            m.tapa(f, [(-2.1, 2.1), (-.05, .0), (L + .05, .0), (L + 2.1, 2.1)], I_LOSA + .45, "c_pintura", "#8c8f98", abajo=True)
            m.tapa(f, [(-.05, .0), (.0, -1.7), (L, -1.7), (L + .05, .0)], I_LOSA + .46, "c_pintura", "#8c8f98", abajo=True)
        with m.en(0):
            for a in np.arange(-1.7, L + 1.8, 2.25):                  # las puntas blancas del canto (la «corona de luces»)
                c = f.p(a, I_LOSA + .5, 2.14)
                m.torno(c, [(0, -.3), (.19, .02), (.19, .3), (0, .55)], "c_pintura", "#f0eee6", n=4, marco=f, suave=5)
    m.tapa(F["S"][0], [(-.1, .1), (F["S"][1] + .1, .1), (F["S"][1] + .1, -34.5), (-.1, -34.5)], I_LOSA + 1.04, "c_cubierta_clara", "#8d8981")
    # casetón de celosía blanca, visto desde Chinatown: 8 calles y 5 filas de ojos
    s0, s1, t0, t1 = IS0 + 8, IS1 - 14, IT1 - 25.3, IT1 - 8.1
    for nombre, (f, L) in caras(s0, s1, t0, t1).items():
        nx = 8 if L > 15 else 7
        p = L / nx
        h = [Hueco(p * (i + .5), I_LOSA + 1.5 + 1.28 * j, p * .72, .92, flecha=.3, prof=.3) for i in range(nx) for j in range(5)]
        with m.en(0, 1):
            m.muro(f, 0, L, I_LOSA + 1.0, 121.5, h, "c_prefabricado", "#e9e7df", orla=0, fondo="c_negro")
        with m.en(2):
            m.plano(f, 0, L, I_LOSA + 1.0, 121.5, 0, "c_prefabricado", "#d0cec8")
    m.prisma(rect(s0, s1, t0, t1), 121.3, 121.5, "c_cubierta")
    m.barras(W(s0 + 3, t1 - 5, 121.5), W(s0 + 3, t1 - 5, 131), .16, "c_acero", "#9a9da0", 6)


def _banco(m, f, a0, a1):
    """Foto del 3-08-1979 desde Kearny: paño de placas beis con el rótulo de un banco (letras: «carteles»), gran faja de granito moteado volada y dos pies verde negro."""
    zmin, zmax = pie(f, a0, a1)
    y = zmax + 4.3
    m.plano(f, a0, a1, zmin - 1.5, y, -1.5, "c_travertino", "#cbbda4")
    with m.en(0):
        for a in np.arange(a0 + 1.25, a1, 1.25):
            m.plano(f, a - .008, a + .008, zmin, y, -1.493, "c_pintura", "#7f7567")
        for b in np.arange(zmin + 1.2, y, 1.25):
            m.plano(f, a0, a1, b - .008, b + .008, -1.492, "c_pintura", "#7f7567")
    m.caja(f, a0, a1 + 1.0, y, y + 2.9, -1.6, 1.0, "c_granito", "#857772", bisel=.06, sin=("atras",))
    with m.en(0, 1):
        m.tapa(f, [(a0, -1.5), (a1 + 1.0, -1.5), (a1 + 1.0, 1.0), (a0, 1.0)], y, "c_pintura", "#6a5e4e", abajo=True)
    marco_vidrio(m, f, a0 + .2, a1, y + 2.9, y + 6.2, -.9, montantes=9, g=.08, color="#3a3834", cortina=("nada", 0))
    for a in (a0 + 4.5, a1 - 3.0):
        m.caja(f, a - .17, a + .17, zmin - 1.5, y, .25, .6, "c_pintura", "#1f2b27", bisel=.05, sin=("abajo",))


# ================================================================ jardinera (z4-028), marquesina de bombillas (z4-030) y escalones (z4-024)
def calle_1979(pz):
    m = pz.malla("calle_1979")
    # jardinera de obra al pie del International (las matas las pone «vegetacion»)
    s0, s1, t0, t1 = 704.8, 705.6, -19.5, -15.5
    for f, L in caras(s0, s1, t0, t1).values():
        zl, zh = pie(f, 0, L, .05)
        m.plano(f, 0, L, zl - .3, zh + .5, 0, "c_hormigon", "#9b968b")
        m.caja(f, -.03, L + .03, zh + .5, zh + .58, -.1, .04, "c_hormigon", "#aba69b", bisel=.015, sin=("atras",))
    zj = suelo(705.2, -17.5)
    m.prisma(rect(s0 + .05, s1 - .05, t0 + .05, t1 - .05), zj + .2, zj + .46, "c_cubierta", "#2f261d")
    # marquesina negra de cubierta plana sobre dos pies, con bombillas en el canto
    s, t = 724.0, -12.0
    z = suelo(s, t)
    for d in (-1.05, 1.05):
        m.barras(W(s + d, t, z - .05), W(s + d, t, z + 2.3), .08, "c_hierro", "#141615", 8)
    m.prisma(rect(s - 1.25, s + 1.25, t - .6, t + .6), z + 2.3, z + 2.62, "c_pintura", "#17201c")
    for f, L in caras(s - 1.25, s + 1.25, t - .6, t + .6).values():
        with m.en(0):
            for a in np.arange(.12, L, .2):
                m.torno(f.p(a, z + 2.3, .02), [(0, -.075), (.038, -.04), (.02, 0), (0, 0)], "c_dorado", "#ffe2a0", n=6, marco=f)
    with m.en(0, 1):
        m.tapa(Marco.calle(s - 1.25, t - .6, 0, "sur"), [(0, 0), (2.5, 0), (2.5, -1.2), (0, -1.2)], z + 2.299, "c_pintura", "#1c1f1c", abajo=True)
    # murete de ladrillo con seto y escalones con barandilla de tubo entre la iglesia y el Hartford
    f = Marco.calle(622.5, 13.2, 0, "sur")
    zl, zh = pie(f, 0, 6.0, .1)
    for i in range(3):
        a0, a1 = 2.0 * i, 2.0 * i + 2.0
        z = pie(f, a0, a1, .1)[1]
        m.caja(f, a0, a1, zl - 1.0, z + .6, -.34, 0, "c_ladrillo_rojo", "#8a4636")
        m.caja(f, a0, a1, z + .6, z + .68, -.37, .03, "c_piedra", "#b4ab9a", bisel=.012, sin=())
        with m.en(0, 1):
            for x in np.arange(a0 + .2, a1, .34):
                m.torno(f.p(x, z + .62, -.55), [(.17, 0), (.26, .2), (.19, .42), (0, .52)], "c_estuco", varia("#35502a", .15, m.azar), n=7, marco=f)
    a0, a1 = 6.2, 9.8
    z0 = pie(f, a0, a1, .5)[1]
    n = 6
    for i in range(n):
        m.caja(f, a0, a1, zl - 1.0, z0 + .16 * (i + 1), -.3 * (i + 1) - .1, -.3 * i, "c_granito", "#9c9890", sin=("atras", "abajo"), bisel=.01)
    for a in (a0 + .1, (a0 + a1) / 2, a1 - .1):
        p0, p1 = f.p(a, z0 + 1.08, .05), f.p(a, z0 + .16 * n + .95, -.3 * n)
        m.barras(p0, p1, .055, "c_hierro", "#1a1c1b", 8)
        m.barras(f.p(a, z0, .05), p0, .045, "c_hierro", "#1a1c1b")
        m.barras(f.p(a, z0 + .16 * n, -.3 * n), p1, .045, "c_hierro", "#1a1c1b")


# ================================================================ cuerpo bajo del International, con la terraza de las sombrillas
def bajo(pz):
    m = pz.malla("international_bajo")
    s0, s1, t0, t1 = 646.9, IS0 + .2, -45.1, -12.1
    Z = 33.96
    MARRON = "#6d5c5c"
    F = caras(s0, s1, t0, t1)
    for nombre in ("O", "N", "S"):
        f, L = F[nombre]
        zmin, zmax = pie(f, 0, L) if nombre == "N" else (22.0, 30.0)
        if nombre == "O":
            zmin = 24.0
        a0, a1 = (6.0, 14.5) if nombre == "O" else (4.0, 11.5) if nombre == "N" else (0, 0)
        y0, y1 = 25.6 if nombre == "N" else 30.6, 32.3
        hue = [Hueco((a0 + a1) / 2, y0, a1 - a0, y1 - y0, prof=.6)] if a1 else []
        m.muro(f, 0, L, zmin - 1.5, Z - .5, hue, "c_hormigon", MARRON)
        for h in hue:
            marco_vidrio(m, f, a0, a1, y0, y1, -.6, montantes=2, travesanos=(y1 - 1.3,), g=.1, color="#2e2c2c")
        # canto volado de la terraza y juntas de los paños
        m.caja(f, -.5 if nombre != "O" else -.6, L + .1, Z - .6, Z + .12, -.3, .55, "c_hormigon", "#76676a", bisel=.06, sin=("atras",))
        with m.en(0, 1):
            for a in np.arange(2.4, L, 2.4):
                if not (a1 and a0 - .2 < a < a1 + .2):
                    m.caja(f, a - .015, a + .015, zmin - 1.5, Z - .6, 0, .012, "c_hormigon", "#2d2627", sin=("atras", "abajo"))
        # barandilla baja
        with m.en(0):
            a = np.arange(.1, L, .9)
            m.barras(f.p(a, Z + .12, .4), f.p(a, Z + 1.05, .4), .035, "c_hierro", "#3a3a3c")
        with m.en(0, 1):
            m.barras(f.p(-.4, Z + 1.05, .4), f.p(L, Z + 1.05, .4), .06, "c_hierro", "#3a3a3c")
    f, L = F["E"]                                                     # cierre contra la torre
    m.plano(f, 0, L, 20.0, Z - .1, 0, "c_hormigon", MARRON)
    # las dos rampas inclinadas que se ven al pie, desde Chinatown
    f, L = F["N"]
    for y0 in (27.4, 30.2):
        m.cuad([f.p([9.0, 18.8, 18.8, 9.0], [y0 + 1.8, y0 - 2.4, y0 - 1.3, y0 + 2.9], .7)], "c_hormigon", "#453a3d", marco=f)
        m.tapa(f, [(9, 0), (18.8, 0), (18.8, .7), (9, .7)], y0 - 2.4, "c_hormigon", "#332b2d", abajo=True)
        m.cuad([f.p([9, 18.8, 18.8, 9], [y0 + 2.9, y0 - 1.3, y0 - 1.3, y0 + 2.9], [.7, .7, 0, 0])], "c_hormigon", "#5a4f52", marco=f)
    # terraza: damero de rombos gris y blanco
    D = 1.3
    for i in range(-1, int((s1 - s0) / D) + 2):
        for j in range(-1, int((t1 - t0) / D) + 2):
            cs, ct = s0 + D * i + (D / 2 if j % 2 else 0), t0 + D / 2 * j * 2
            q = np.array([(cs - D / 2, ct), (cs, ct - D), (cs + D / 2, ct), (cs, ct + D)])
            # las losas del borde se cortan por la línea del canto (enteras o nada dejaba un borde de dientes)
            for eje, lim, signo in ((0, s0, 1), (0, s1, -1), (1, t0, 1), (1, t1, -1)):
                sale = []
                for A, B in zip(q, np.roll(q, -1, 0)):
                    da, db = (A[eje] - lim) * signo, (B[eje] - lim) * signo
                    if da >= 0:
                        sale.append(A)
                    if da * db < 0:
                        sale.append(A + (B - A) * da / (da - db))
                q = np.array(sale)
                if len(q) < 3:
                    break
            if len(q) < 3:
                continue
            with m.en(0):
                for k in range(1, len(q) - 1):
                    tri = [W(*q[0], Z + .012), W(*q[k], Z + .012), W(*q[k + 1], Z + .012)]
                    if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 1e-4:
                        m.tri([tri], "c_granito_claro", "#d7d3ca")
    m.prisma(rect(s0, s1, t0, t1), Z - .1, Z, "c_granito_claro", "#8f8c87")
    # el damero solo se pinta de cerca: de lejos la azotea tiene que seguir siendo clara, casi blanca (aéreas de 1956 a 1984 y cenital de 1987, z5-010)
    with m.en(1, 2):
        ss, tt = np.linspace(s0, s1, 10), np.linspace(t0, t1, 18)          # en retícula: con dos triángulos, la sombra de las esquinas teñía toda la azotea
        m.tri([[W(a, b, Z + .02) for a, b in q] for a0, a1 in zip(ss, ss[1:]) for b0, b1 in zip(tt, tt[1:])
               for q in (((a0, b0), (a1, b0), (a1, b1)), ((a0, b0), (a1, b1), (a0, b1)))], "c_granito_claro", "#e4dfd2")
    # las jardineras cuadradas sueltas que se ven sobre la azotea en las cenitales
    for cs, ct in ((662.0, -21.0), (660.5, -37.5)):
        m.prisma(rect(cs - .8, cs + .8, ct - .8, ct + .8), Z, Z + .55, "c_hormigon", "#a29d92")
        with m.en(0, 1):
            m.torno(W(cs, ct, Z + .5), [(.55, 0), (.7, .35), (.45, .75), (0, .9)], "c_estuco", "#3d5230", n=9)
    # el cuerpo alto bajo la tercera sombrilla (láser: 36,5)
    sx, st = [float(v) for v in geo.a_calle(365.98, 39.31)]
    for f, L in caras(sx - 3.0, sx + 3.0, st - 2.8, st + 2.8).values():
        m.plano(f, 0, L, Z, 36.3, 0, "c_hormigon", "#6b5e60")
        m.caja(f, -.15, L + .15, 36.3, 36.45, -.3, .15, "c_hormigon", "#7a6e70", sin=("atras",))
    m.prisma(rect(sx - 3.0, sx + 3.0, st - 2.8, st + 2.8), 36.3, 36.45, "c_granito_claro", "#a9a59d")
    # cinco mástiles blancos, sin paño, ante la fachada de poniente
    for k in range(5):
        t = -13.5 - 3.1 * k
        m.torno(W(648.3, t, Z), [(.16, 0), (.16, .25), (.075, .4), (.045, 9.3), (.0, 9.32)], "c_pintura", "#e8e8e4", n=8)
        m.torno(W(648.3, t, Z + 9.3), [(0, 0), (.09, .08), (0, .18)], "c_dorado", None, n=8)
    # jardineras con seto junto a la barandilla
    f, L = F["O"]
    for a in np.arange(1.0, L - 3, 4.6):
        m.caja(f, a, a + 2.8, Z, Z + .55, -1.5, -.7, "c_hormigon", "#a29d92", bisel=.04, sin=("abajo",))
        with m.en(0, 1):
            for x in np.arange(a + .35, a + 2.7, .5):
                m.torno(f.p(x, Z + .5, -1.1), [(.25, 0), (.34, .22), (.22, .45), (0, .52)], "c_estuco", varia("#3d5230", .12, m.azar), n=7)


# ================================================================ Bank of America, 555 California
B_PIE, B_BASE, B_PISO, B_N = 14.3, 25.0, 4.0, 51
B_ALTO = B_BASE + B_PISO * B_N          # 229
GRANITO = "#553b38"


def bank(pz):
    m = pz.malla("bank_of_america_555")
    pl = huella("000769")
    lados = marcos_de(pl, 0)
    cen = np.mean(np.asarray(pl)[:-1], 0)
    for f, L in lados:
        if L < .5:
            m.plano(f, 0, L, B_PIE - 2, B_ALTO, 0, "c_granito", GRANITO)
            continue
        g = .34 if L > 2 else .12
        nv = max(1, round(L / 3.6))
        w = L / nv
        # fuste: pilastras de todo el alto, antepechos y una franja de vidrio por planta
        for nivel, cada in ((0, 1), (1, 2), (2, 26)):
            with m.en(nivel):
                for i in range(nv + 1):
                    a0, a1 = max(0, w * i - g), min(L, w * i + g)
                    m.plano(f, a0, a1, B_BASE, B_ALTO, 0, "c_granito", GRANITO)
                    for x_, s in ((a0, 0), (a1, 1)):
                        if nivel == 0 and 1e-3 < x_ < L - 1e-3:
                            q = f.p([x_] * 4, [B_BASE, B_BASE, B_ALTO, B_ALTO], [-.3, 0, 0, -.3] if s == 0 else [0, -.3, -.3, 0])
                            m.cuad([q], "c_granito", "#3c2a29", marco=f)
                for i in range(nv):
                    a0, a1 = w * i + g, w * (i + 1) - g
                    for k in range(0, B_N, cada):
                        y = B_BASE + B_PISO * k
                        alto = B_PISO * min(cada, B_N - k)
                        antepecho = 1.35 * (alto / B_PISO)
                        m.plano(f, a0, a1, y, y + antepecho, -.02, "c_granito", GRANITO)
                        vidrio(m, f, a0, a1, y + antepecho, y + alto, -.3 if nivel == 0 else -.02, cortina=("lamas", float(m.azar.uniform(0, .5))))
        # coronación del fuste
        m.caja(f, -.02, L + .02, B_ALTO, B_ALTO + 2.2, -.5, .08, "c_granito", GRANITO, sin=("atras",))
        # planta baja alta: pilares de granito y vidrio retranqueado
        m.plano(f, 0, L, B_BASE - 2.4, B_BASE, 0, "c_granito", GRANITO)
        m.caja(f, 0, min(L, .55), B_PIE - 2, B_BASE - 2.4, -1.2, 0, "c_granito", GRANITO, sin=("atras", "abajo"))
        if L > .7:
            marco_vidrio(m, f, 0, L, B_PIE + .5, B_BASE - 2.4, -1.25, montantes=1, travesanos=(B_PIE + 4.2,), g=.1, color="#4a3a2c", slot="c_bronce", vslot="c_escaparate", cortina=("nada", 0))
            m.plano(f, 0, L, B_PIE - 2, B_PIE + .5, -1.2, "c_granito", "#46302e")
            with m.en(0):
                m.tapa(f, [(0, -1.3), (L, -1.3), (L, 0), (0, 0)], B_BASE - 2.4, "c_granito", "#4a3331", abajo=True)
    m.prisma(pl, B_ALTO + 1.6, B_ALTO + 1.8, "c_cubierta", "#5a5550", tapa=True)
    # remate escalonado, con las mismas fajas
    for s0, s1, t0, t1, z0, z1 in ((736, 794, -84, -51, B_ALTO + 1.8, B_ALTO + 12), (748, 786, -80, -55, B_ALTO + 12, B_ALTO + 21)):
        for f, L in caras(s0, s1, t0, t1).values():
            m.plano(f, 0, L, z0, z1, 0, "c_granito", GRANITO)
            n = int(L / 3)
            for i in range(n):
                a = (L / n) * i + .5
                with m.en(0, 1):
                    vidrio(m, f, a, a + L / n - 1.0, z0 + 1.5, z1 - 1.8, .03, cortina=("nada", 0))
                with m.en(2):
                    if i % 2 == 0:
                        vidrio(m, f, a, a + L / n - 1.0, z0 + 1.5, z1 - 1.8, .1, cortina=("nada", 0))
        m.prisma(rect(s0, s1, t0, t1), z1 - .2, z1, "c_cubierta", "#4c4844")
    del cen
    # podio de granito de la plaza, a ras de la calle, hasta la línea de fachada de California y Kearny
    for f, L in caras(728.0, 799.0, -46.0, -13.9).values():
        zmin, _ = pie(f, 0, L, .2)
        with m.en(0, 1, 2):
            m.plano(f, 0, L, zmin - 1.5, B_PIE + .35, 0, "c_granito", "#4f3735")
    m.prisma(rect(728.0, 799.0, -46.0, -13.9), B_PIE + .25, B_PIE + .35, "c_granito", "#7a6562")
