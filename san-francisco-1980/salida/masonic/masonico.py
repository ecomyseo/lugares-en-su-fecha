"""California Masonic Memorial Temple, 1111 California (Albert Roller, 1958), como era antes de la reforma moderna.

Composición y medidas: ajuste conjunto de tres fotos (postal y prensa de 1958-1961 en sanfranciscotheatres.blogspot.com, diapositiva
SF Memory sfm005-00692) y la columnata de sfm005-00693 y de la postal de Tom Gray. La foto de 2012 solo sirve para el relieve: la entrada
de láminas de vidrio del extremo de levante que enseña no existía."""
from comun import *  # noqa: F403

MA, COL = "masonic_marmol", "#e6e7e4"
T = -18.0                                    # paño principal de mármol
ZR = 108.8                                   # coronación del paño largo
ZF = 112.4                                   # coronación del cuerpo del friso y del auditorio
ZT = 95.4                                    # terraza de los árboles
ZM = 96.1                                    # coronación del muro de la terraza
ZP = 94.2                                    # suelo del pórtico
# friso en las fotos: borde de levante, ancho y cotas del marco
FRISO = (-26.42, 19.33, 105.7, 5.14)


def _volumen(m, pts, z0, z1, peto=True):
    prisma_st(m, pts, z0, z1, MA, COL)
    if not peto:
        return
    horario = geo.area(np.array([XY(*q) for q in pts])) < 0
    with m.en(0, 1):
        for (s0, t0), (s1, t1) in zip(pts, pts[1:] + pts[:1]):
            l = math.hypot(s1 - s0, t1 - t0)
            if l > .5:
                a, b = np.array(XY(s0, t0)), np.array(XY(s1, t1))
                g = Marco.entre(b, a, 0.0) if horario else Marco.entre(a, b, 0.0)
                m.caja(g, -.04, l + .04, z1, z1 + .12, -.24, .06, "c_piedra", "#cbccc6", sin=())


def cuerpo(m):
    bajo = base_de((-16, -72), (-60, -77), (-94, -53), (-60, -18))
    # cuerpo del friso, más alto que el resto
    _volumen(m, [(-24.5, T), (-49.0, T), (-49.0, -32.0), (-24.5, -32.0)], 90.0, ZF)
    # paño largo hasta el pórtico
    _volumen(m, [(-49.0, T), (-70.0, T), (-70.0, -32.0), (-49.0, -32.0)], 90.0, ZR)
    # trasera entre el auditorio y el cuerpo de poniente
    _volumen(m, [(-54.0, -32.0), (-70.0, -32.0), (-70.0, -54.0), (-54.0, -54.0)], bajo, ZR - .3)
    _volumen(m, [(-49.0, -30.0), (-54.0, -32.0), (-54.0, -36.0), (-49.0, -36.0)], bajo, ZR - .3, peto=False)
    # fondo del pórtico y extremo de poniente
    _volumen(m, [(-70.0, -24.4), (-94.7, -24.4), (-94.7, -54.0), (-70.0, -54.0)], 88.0, ZR)
    _volumen(m, [(-92.4, T), (-94.7, T), (-94.7, -24.4), (-92.4, -24.4)], 88.0, ZR + .5)
    # auditorio: tambor curvo que vuelve hacia Taylor
    pts = [(-24.5, -19.4)]
    for k in range(1, 12):
        g = k / 11 * math.pi / 2
        pts.append((-24.5 + 11.5 * math.sin(g), -38 + 18.6 * math.cos(g)))
    pts.append((-13.0, -55.0))
    for k in range(1, 9):
        g = k / 9 * math.pi / 2
        pts.append((-27 + 14 * math.cos(g), -55 - 16 * math.sin(g)))
    pts += [(-27.0, -71.0), (-42.0, -71.0)]
    for k in range(1, 9):
        g = k / 9 * math.pi / 2
        pts.append((-42 - 12 * math.sin(g), -55 - 16 * math.cos(g)))
    pts += [(-54.0, -36.0), (-49.0, -30.0), (-49.0, -19.4)]
    _volumen(m, pts, 96.0, ZF - .1)
    _volumen(m, [(-16.0, -32.0), (-60.0, -32.0), (-60.0, -76.5), (-16.0, -72.5)], bajo, 100.0, peto=False)
    # ala baja de levante, hacia Taylor
    _volumen(m, [(-11.0, -18.0), (-24.5, -18.0), (-24.5, -72.5), (-11.0, -72.5)], base_de((-11, -20), (-11, -72)), 95.2)
    g = Marco.entre(XY(-11.0, -72.5), XY(-11.0, -18.0), 0.0)
    if g.n @ np.array([*np.subtract(XY(1, 0), XY(0, 0)), 0]) < 0:
        g = Marco.entre(XY(-11.0, -18.0), XY(-11.0, -72.5), 0.0)
    for i in range(10):
        a0, a1 = i * 5.45, (i + 1) * 5.45
        z = float(geo.terreno()(*g.p((a0 + a1) / 2, 0, .6)[:2]))
        m.caja(g, a0, a1, z - 1.5, z + .85, 0, .09, "c_granito", "#4a4d52")
    chorreon(m, g, 0, 54.5, 84, 95, .2)


def friso(m):
    """El relieve se modela en su caja de trabajo y se lleva al sitio y proporción medidos en las fotos."""
    antes, manchas = len(m.trozos), len(m._manchas)
    relieve(m)
    del m._manchas[manchas:]
    s0, ancho, zb, alto = FRISO
    f, g = norte(-20.5, T), norte(s0, T)
    kx, ky = ancho / 20.1, alto / 7.35

    def lleva(P):
        L = f.local(P)
        return g.p((L[..., 0] + .55) * kx, zb + (L[..., 1] - 100.5) * ky, L[..., 2])

    for i in range(antes, len(m.trozos)):
        niv, slot, P, N, UV, C = m.trozos[i]
        N = np.asarray(N, float)
        n = (np.stack([N @ f.u / kx, N @ f.k / ky, N @ f.n], -1))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        N2 = n[..., :1] * g.u + n[..., 1:2] * g.k + n[..., 2:] * g.n
        m.trozos[i] = (niv, slot, lleva(P), N2, UV, C)
    chorreon(m, g, 0, ancho, zb - 3.0, zb - .1, .14)


def hojas(m, centros, radio, tonos, cuantas=(135, 45, 12), medidas=((.21, .075), (.34, .15), (.7, .36)), semilla=1):
    r = np.random.default_rng(semilla)
    for nivel in (0, 1, 2):
        largo, ancho = medidas[nivel]
        with m.en(nivel):
            for tono in tonos:
                Q = []
                for p_ in centros:
                    for _ in range(max(1, cuantas[nivel] // len(tonos))):
                        u = r.normal(0, 1, 3)
                        c_ = p_ + u / np.linalg.norm(u) * r.uniform(0, radio) * (1, 1, .75)
                        a_ = r.normal(0, 1, 3)
                        a_ /= np.linalg.norm(a_)
                        b_ = np.cross(a_, r.normal(0, 1, 3))
                        b_ /= np.linalg.norm(b_) + 1e-9
                        Q.append([c_ - a_ * largo / 2, c_ + b_ * ancho / 2, c_ + a_ * largo / 2, c_ - b_ * ancho / 2])
                Q = np.array(Q)
                m.cuad(Q, "c_pintura", tono)
                if nivel == 0:
                    m.cuad(Q[:, ::-1], "c_pintura", tono)


def seto(m, s0, s1, t, z, semilla):
    pts = [np.array([*XY(float(s), t), z + .22]) for s in np.arange(s0, s1, -.35)]
    hojas(m, pts, .34, ("#3f5a31", "#547140"), (60, 20, 6), ((.14, .07), (.3, .16), (.6, .35)), semilla)


def arboles(m):
    """Cinco arbolillos de varios pies en la terraza, delante del paño (fotos de 1958-1961; sfm008-00270 en 1964)."""
    for n, s in enumerate((-30.3, -38.6, -46.2, -53.5, -60.1)):
        r = np.random.default_rng(80 + n)
        x, y = XY(s, -14.6)
        base = np.array([x, y, ZT])
        puntas = []
        for k in range(4):
            a = k * math.pi / 2 + r.uniform(-.5, .5)
            d = np.array([math.cos(a), math.sin(a), 0.0])
            codo = base + d * r.uniform(.3, .6) + (0, 0, r.uniform(2.4, 3.0))
            fin = codo + d * r.uniform(.6, 1.3) + (0, 0, r.uniform(1.6, 2.6))
            m.barras((base + d * .05)[None], codo[None], .13, "c_pintura", "#6e675a", 6)
            m.barras(codo[None], fin[None], .07, "c_pintura", "#726b5e", 5)
            puntas.append(fin)
            for _ in range(3):
                q = codo + (fin - codo) * r.uniform(.2, .9)
                e = q + r.uniform(-1.2, 1.2, 3) * (1, 1, .4) + (0, 0, .6)
                m.barras(q[None], e[None], .028, "c_pintura", "#6a6456", 4)
                puntas.append(e)
        hojas(m, puntas, .72, ("#6f8350", "#8b9a68", "#566a3e"), semilla=200 + n)


def portico(m):
    """Entrada principal, en el extremo de poniente: seis pilares de mármol bajo una losa, vidriera con puertas y escalinata de granito."""
    f = norte(-70.0, T)                      # a = -70 - s
    A = 22.4
    # losa de cubierta y su canto
    m.caja(f, 0, A + .4, ZR - .2, ZR + .5, -6.4, .5, MA, "#d8d9d6", sin=(), bisel=.04)
    # pilares: fila de delante y fila de dentro
    for i in range(1, 6):
        a = i * A / 5 - (.38 if i == 5 else 0)
        m.caja(f, a - .38, a + .38, ZP, ZR - .2, -1.1, .42, MA, "#e0e1de", sin=("abajo", "arriba"), bisel=.03)
        if i < 5:
            m.caja(f, a - .36, a + .36, ZP, ZR - .2, -4.2, -3.4, MA, "#cfd0cd", sin=("abajo", "arriba"), bisel=.02)
    m.caja(f, 0, .42, ZP, ZR - .2, -1.0, .42, MA, "#e0e1de", sin=("abajo", "arriba"), bisel=.03)
    # suelo del pórtico
    m.caja(f, 0, A, ZP - 4.5, ZP, -6.4, .4, "c_granito", "#3a3f48", sin=("abajo",))
    # vidriera alta del vestíbulo, con su cuadrícula
    a0, a1, c = 3.0, A - 3.0, -6.3
    zs = ZR - 1.4
    m.plano(f, a0, a1, ZP, zs, c, "c_escaparate", "#222c2e")
    for x in np.linspace(a0, a1, 13):
        m.caja(f, x - .035, x + .035, ZP, zs, c, c + .12, "c_acero", "#9a9e9b")
    with m.en(0, 1):
        for y in np.arange(ZP + 3.1, zs + .1, 1.55):
            m.caja(f, a0, a1, y - .03, y + .03, c, c + .09, "c_acero", "#9a9e9b")
        for x in np.arange(a0 + .2, a1 - 1.0, 1.36):
            m.aro(f, x, x + 1.2, ZP, ZP + 2.7, .07, c + .16, c + .06, "c_acero", "#b4b7b2")
    with m.en(0):
        for x in np.arange(a0 + .2, a1 - 1.0, 1.36):
            t = f.p([x + 1.02] * 2, [ZP + 1.0, ZP + 1.5], c + .22)
            m.barras(t[:1], t[1:], .035, "c_acero", "#d5d6d2", 8)
    # las dos columnas exentas con la bola
    for a in (1.7, A - 1.9):
        p = f.p(a, ZP, -2.2)
        with m.en(0, 1):
            m.torno(p, [(0, 0), (.62, 0), (.62, .25), (.46, .4), (.44, 3.7), (.55, 3.8), (.55, 4.9), (.36, 5.05), (0, 5.05)], "c_marmol", "#cfd1cc", 20)
        with m.en(0, 1, 2):
            m.torno(p + (0, 0, 5.05), [(.02, 0), (.4, .12), (.62, .45), (.66, .65), (.62, .85), (.4, 1.18), (.02, 1.3)], "c_marmol", "#e6e7e2", 18)
    # escalinata hasta la acera
    n = 13
    pie = float(suelo(-81.0, -12.0))
    alto = (ZP - pie) / n
    for i in range(n):
        y = ZP - (i + 1) * alto
        m.caja(f, 3.2, 19.2, y - 1.6, y, .4 + i * .42, .4 + (i + 1) * .42, "c_granito", "#3b414b", sin=("abajo",), bisel=.012)
    # jardineras blancas a los lados, con seto
    for b0, b1 in ((0.0, 3.2), (19.2, A + 2.3)):
        z = base_de((-70 - b0, -12.0), (-70 - b1, -12.0))
        m.caja(f, b0, b1, z, ZP + .55, .4, 6.0, MA, "#dadbd8", sin=("abajo",), bisel=.04)
    seto(m, -70.3, -73.0, -12.7, ZP + .5, 41)
    seto(m, -89.5, -94.3, -12.7, ZP + .5, 42)
    chorreon(m, f, 0, A, ZR - 4, ZR - .2, .12, -7, 1)


def terraza(m):
    """Muro blanco de la terraza con la boca del garaje, puertas y el bloque bajo de la esquina de levante."""
    f = norte(-18.0, -11.9)                  # a = -18 - s
    PI = "c_piedra"
    A = 52.0
    huecos = [(.9, 2.2, 91.2, "puerta"), (16.7, 22.1, 94.1, "coches"), (24.0, 28.6, 94.4, "vidrio"), (29.4, 33.6, 94.4, "vidrio"), (34.4, 38.5, 94.4, "coches")]
    bajo = lambda a0, a1: base_de((-18 - a0, -11.3), (-18 - a1, -11.3))
    x = 0.0
    for a0, a1, alto, que in huecos + [(A, A, ZM, "")]:
        for k in range(int(math.ceil((a0 - x) / 4.0))):
            b0 = x + k * 4.0
            b1 = min(b0 + 4.0, a0)
            m.caja(f, b0, b1, bajo(b0, b1), ZM, -.45, 0, MA, COL, sin=("abajo", "lados"))
        x = a1
        if not que:
            continue
        m.caja(f, a0, a1, alto, ZM, -.45, 0, MA, COL, sin=())
        z = float(suelo(-18 - (a0 + a1) / 2, -11.3))
        m.plano(f, a0, a1, z - 2.0, alto, -1.5, PI, "#2c2b29" if que == "coches" else "#4a4a46")
        m.cuad([f.p([a0, a1, a1, a0], [z + .02] * 4, [0, 0, -1.5, -1.5])], "c_hormigon", "#5d5b56", marco=f)
        for lado in (a0, a1):
            m.caja(f, lado - .02, lado + .02, z - 1.0, alto, -1.5, -.45, MA, "#b8b9b5", sin=())
        m.caja(f, a0, a1, alto, alto + .02, -1.5, -.45, PI, "#8d8d88", sin=())
        if que != "coches":
            paso = (a1 - a0) / max(1, round((a1 - a0) / 1.1))
            with m.en(0, 1):
                for u in np.arange(a0, a1 - .2, paso):
                    m.aro(f, u, u + paso, z, z + 2.35, .06, -1.36, -1.46, "c_acero", "#a4a6a2")
                    m.cristal(f, u + .06, u + paso - .06, z + .06, z + 2.29, -1.42, (u, u + paso, z, z + 2.35), "c_escaparate", ("nada", 0))
    m.caja(f, 0, A, ZM, ZM + .1, -.52, .05, PI, "#cbccc6", sin=())
    m.tapa(f, [(0, -6.1), (A, -6.1), (A, -.45), (0, -.45)][::-1], ZT, PI, "#a5a39a")
    # cartelera enmarcada
    za = float(suelo(-23.0, -11.3))
    with m.en(0, 1):
        m.aro(f, 4.3, 5.6, za + 1.2, za + 2.8, .08, .08, 0, "c_acero", "#8e918c")
        m.plano(f, 4.38, 5.52, za + 1.28, za + 2.72, .02, "c_escaparate", "#565a58")
    chorreon(m, f, 0, A, ZM - .9, ZM - .1, .14)
    # bloque de la esquina de levante, con su mata en lo alto
    g = norte(-11.0, -11.75)
    m.caja(g, 0, 7.0, base_de((-11, -11.3), (-18, -11.3)), 96.7, -6.2, 0, MA, "#dbdcd9", sin=("abajo",), bisel=.04)
    seto(m, -12.0, -16.6, -12.9, 96.65, 43)


def paramento(m):
    """Cinco ventanucos cuadrados del paño largo, chorreones y banderas sobre el ala de levante."""
    f = norte(-49.0, T)                      # a = -49 - s
    with m.en(0, 1):
        for s in (-54.0, -57.6, -61.2, -64.8, -68.0):
            a = -49 - s
            m.plano(f, a - .55, a + .55, 105.9, 107.0, .012, "c_escaparate", "#3c4448")
            m.aro(f, a - .6, a + .6, 105.85, 107.05, .07, .05, 0, "c_piedra", "#c4c5c0")
    chorreon(m, f, 0, 21, ZR - 2.2, ZR, .13)
    chorreon(m, norte(-24.5, T), 0, 24.5, ZF - 1.6, ZF, .12)
    chorreon(m, f, -31, 21, ZT, ZT + 1.6, .16)


def construir(pz):
    m = pz.malla("masonic_temple")
    cuerpo(m)
    paramento(m)
    friso(m)
    arboles(m)
    portico(m)
    terraza(m)
    for t in (-32.0, -36.0, -40.0):
        mastil(m, -12.0, t, 95.2, 10.0)


def relieve(m):
    """Emile Norman, 1958: cuatro combatientes de 3,7 m sobre mosaico, tira y afloja con el globo y banda de la dedicatoria (las letras, de carteles)."""
    f = norte(-20.5, T)                      # a = -20,5 - s
    A, z0, z1 = 19.0, 101.0, 107.3
    MO, PI = "masonic_mosaico", "c_piedra"
    m.plano(f, 0, A, z0, z1, .012, MO, "#a9a597")
    for r in ((-.55, A + .55, z1, z1 + .55, 0, .55), (-.55, A + .55, z0 - .5, z0, 0, .48), (-.55, 0, z0, z1, 0, .42), (A, A + .55, z0, z1, 0, .42)):
        m.caja(f, *r, MA, "#cdcfcc", bisel=.03)
    # cuatro paneles curvados por arriba, ocre y rojizo
    fondos = ("#a0624a", "#9d8a55", "#a8895a", "#8f5a44")
    for i, col in enumerate(fondos):
        a0 = 1.50 + i * 1.82
        a1 = a0 + 1.58
        arr = [(a0 + (a1 - a0) * k / 8, z1 - .28 + .14 * math.sin(k / 8 * math.pi * 1.6 + .4)) for k in range(9)]
        placa(m, f, [(a0, z0 + .35), (a1, z0 + .35)] + arr[::-1], .012, .06, MO, col)
        for x in (a0 - .06, a1):
            m.caja(f, x, x + .06, z0 + .35, z1 - .3, 0, .11, "c_bronce", None)
        figura(m, f, (a0 + a1) / 2, z0 + .62, 4.9, i)
        # medallón de cada arma: disco de bronce con el emblema claro
        am = a0 + (.27 if i < 2 else 1.31)
        disco(m, f, am, z1 - .78, .25, .06, .15, "c_bronce", None, 16, False)
        with m.en(0, 1):
            disco(m, f, am, z1 - .78, .13, .15, .17, "c_piedra", "#b9b7ac", 8, False)
            for k in range(8):
                g = k * math.pi / 4
                disco(m, f, am + .19 * math.cos(g), z1 - .78 + .19 * math.sin(g), .03, .15, .165, "c_piedra", "#b9b7ac", 6, False)
    for a, b in ((.55, z1 - 1.0), (8.85, z0 + 3.55)):
        disco(m, f, a, b, .38, .012, .18, PI, "#d8d8d2")
    with m.en(0):
        r = np.random.default_rng(7)
        L = []
        for a0 in (.05, 8.82):
            ancho_ = 1.3 if a0 < 1 else .42
            for i in range(14 if a0 < 1 else 11):
                x = a0
                b = z0 + .5 + i * .27
                if a0 > 1 and b < z0 + 1.2:          # ahí pasa la losa de la dedicatoria
                    continue
                while x < a0 + ancho_ - .12:
                    w = r.uniform(.14, .4)
                    w = min(w, a0 + ancho_ - x)
                    L.append((x, x + w, b, b + .2, .012, .012 + r.uniform(.02, .07)))
                    x += w + .06
        m.cajas(f, L, "c_bronce", "#77705c")
        # signos claros sobre los bloques y, abajo, el empedrado de cantos
        m.cajas(f, [(a + .03, min(a + .1 + r.uniform(0, .12), e - .02), b + .07, b + .07 + r.uniform(.03, .08), d, d + .008)
                    for a, e, b, _, _, d in L if b > z0 + 1.7 and r.random() < .75], PI, "#bab7a8")
        for a0, a1 in ((.05, 1.35), (8.82, 9.22)):
            for i in range(9) if a0 < 1 else range(5, 9):
                for x in np.arange(a0 + .08 + (i % 2) * .07, a1 - .06, .16):
                    disco(m, f, float(x), z0 + .62 + i * .12, r.uniform(.045, .068), .07, .1, PI, ("#b7b4a6", "#989488", "#c9c5b4")[r.integers(3)], 6, False)
    # tira y afloja: losa gris estrellada, globo, cuerda y siete figuras por bando
    g0, g1, y0, y1 = 9.35, 18.85, z0 + 2.0, z0 + 4.95
    m.caja(f, g0, g1, y0, y1, 0, .07, PI, "#8f9092", bisel=.02)
    cm, cy = 14.15, y0 + 1.3
    for i in range(14):
        for j in range(6):
            x, y = g0 + .3 + i * .66 + (j % 2) * .3, y0 + .22 + j * .5
            if x > g1 - .2 or math.hypot(x - cm, y - cy) < 1.0:
                continue
            with m.en(0):
                disco(m, f, x, y, .075 if (i + j) % 3 else .05, .07, .10, PI, "#5f6064" if (i * 3 + j) % 4 else "#c9cac6", 7, False)
    disco(m, f, cm, cy, .78, .07, .22, PI, "#d4d5d0", 24, False)
    with m.en(0, 1):
        for k, rr in enumerate((.74, .54, .26)):
            t = np.linspace(-math.pi / 2, math.pi / 2, 13)
            for lado in (-1, 1):
                P = f.p(cm + lado * rr * np.cos(t), cy + .76 * np.sin(t), .225)
                m.barras(P[:-1], P[1:], .022, PI, "#a9aaa6")
    for lado in (-1, 1):
        m.barras(f.p(cm + lado * .76, cy - .02, .22), f.p(cm + lado * 4.55, cy + .28, .22), .08, PI, "#e2e2dc", 6)
        for i in range(7):
            x = cm + lado * (1.62 + i * .42)
            tirador(m, f, x, y0 + .14, lado, .085 + .018 * ((i + 1) % 3) + (.05 if i == 0 else 0), 2.2, i)
    # losa blanca de la dedicatoria (las letras las pone carteles, a 101,8) sobre su banda de teselas oscuras
    m.caja(f, 11.9, 18.9, z0 + 1.12, z0 + 1.5, 0, .03, MO, "#66645c")
    xs, ys = np.linspace(7.6, 18.95, 25), (z0 + .48, z0 + .53, z0 + .66, z0 + .92, z0 + 1.05, z0 + 1.1)
    for x0_, x1_ in zip(xs[:-1], xs[1:]):              # troceada: la oclusión por vértice no la apaga entera
        for y0_, y1_ in zip(ys[:-1], ys[1:]):
            m.plano(f, x0_, x1_, y0_, y1_, .045, PI, "#f2f0e6")
    for b in (z0 + .42, z0 + 1.1):
        m.caja(f, 7.55, 19.0, b, b + .06, 0, .07, PI, "#c4c4be")
    chorreon(m, f, -.6, A + .6, z0 - 3.0, z0 - .4, .16)


def figura(m, f, x, b, H, i):
    """Combatiente de pie en mármol blanco: camisa de manga corta con cuello, cinturón, pantalón, manos, zapatos y cabeza girada."""
    S, C, C2 = "c_marmol", "#e9e8e2", "#d2d1ca"
    u = H / 3.7
    giro = (1.0, 1.0, .35, -1.0)[i]                # +1 mira hacia poniente (la derecha del que mira)
    abre = (.02, .06, .04, 0.0)[i]
    for l in (-1, 1):
        cad, rod, pie = x + l * .17 * u, x + l * (.22 + abre) * u, x + l * (.27 + abre * 1.6) * u
        loft(m, f, [(pie, b + .12, .19, .085 * u, .085), (pie - l * .02, b + .5 * u, .18, .11 * u, .11), (rod, b + .93 * u, .19, .115 * u, .12),
                    (rod - l * .02, b + 1.3 * u, .18, .15 * u, .13), (cad, b + 1.82 * u, .18, .19 * u, .15)], S, C, 10)
        # zapato, con la puntera hacia fuera
        loft(m, f, [(pie + l * .08, b - .02, .24, .17, .17), (pie + l * .06, b + .08, .23, .15, .15), (pie, b + .17, .2, .09, .1)], S, C2, 8)
        # manga corta, antebrazo desnudo y mano
        loft(m, f, [(x + l * .50 * u, b + 2.55 * u, .24, .10 * u, .10), (x + l * .45 * u, b + 2.82 * u, .22, .14 * u, .13),
                    (x + l * .34 * u, b + 2.98 * u, .2, .12 * u, .11)], S, C, 9)
        loft(m, f, [(x + l * .55 * u, b + 1.83 * u, .27, .050 * u, .05), (x + l * .55 * u, b + 2.2 * u, .26, .082 * u, .075),
                    (x + l * .51 * u, b + 2.57 * u, .24, .075 * u, .07)], S, C, 8)
        loft(m, f, [(x + l * .53 * u, b + 1.57 * u, .29, .035, .03), (x + l * .55 * u, b + 1.68 * u, .29, .085, .06), (x + l * .55 * u, b + 1.83 * u, .28, .055, .05)], S, C, 7)
        with m.en(0):
            loft(m, f, [(x + l * .48 * u, b + 1.72 * u, .31, .025, .025), (x + l * .53 * u, b + 1.82 * u, .30, .03, .03)], S, C, 5)
            # pliegue de la manga y del pantalón, y cuello de la camisa
            m.barras(f.p([x + l * .43 * u], b + 2.54 * u, .34), f.p([x + l * .58 * u], b + 2.55 * u, .33), .03, S, C2)
            m.barras(f.p([pie - l * .01], b + .16, .29), f.p([cad - l * .06], b + 1.72 * u, .34), .014, S, C2)
            placa(m, f, [(x, b + 2.92 * u), (x + l * .17 * u, b + 3.06 * u), (x + l * .07 * u, b + 3.1 * u)], .34, .39, S, "#f1f0ea")
    # cadera, cinturón y torso
    loft(m, f, [(x, b + 1.68 * u, .18, .27 * u, .15), (x, b + 1.95 * u, .19, .30 * u, .16), (x, b + 2.05 * u, .19, .285 * u, .155)], S, C, 14, suave=45)
    loft(m, f, [(x, b + 2.02 * u, .19, .30 * u, .17), (x, b + 2.10 * u, .19, .30 * u, .17)], S, "#b4b3ac", 14)
    loft(m, f, [(x, b + 2.09 * u, .19, .28 * u, .155), (x, b + 2.45 * u, .2, .34 * u, .17), (x, b + 2.78 * u, .21, .40 * u, .19), (x, b + 2.98 * u, .2, .40 * u, .16),
                (x, b + 3.06 * u, .19, .16 * u, .11)], S, C, 14, suave=45)
    with m.en(0):
        m.cajas(f, [(x - .012, x + .012, b + 2.1 * u, b + 2.95 * u, .36, .40)], S, C2)
        m.cajas(f, [(x + l * .2 * u - .09, x + l * .2 * u + .09, b + 2.62 * u, b + 2.64 * u, .36, .405) for l in (-1, 1)], S, C2)
    # cuello y cabeza, girada
    h = x + giro * .03
    loft(m, f, [(x, b + 3.0 * u, .2, .09, .09), (h, b + 3.18 * u, .22, .085, .09)], S, C, 9)
    loft(m, f, [(h + giro * .07, b + 3.14 * u, .27, .06, .07), (h + giro * .05, b + 3.21 * u, .26, .12, .13), (h + giro * .02, b + 3.34 * u, .25, .15, .17),
                (h, b + 3.46 * u, .23, .155, .18), (h - giro * .02, b + 3.57 * u, .22, .11, .13), (h - giro * .02, b + 3.61 * u, .21, .04, .05)], S, C, 14)
    loft(m, f, [(h - giro * .09, b + 3.26 * u, .2, .10, .14), (h - giro * .04, b + 3.45 * u, .2, .175, .19), (h - giro * .02, b + 3.60 * u, .2, .14, .15),
                (h - giro * .02, b + 3.64 * u, .2, .05, .06)], S, "#cfcec7", 12)
    with m.en(0, 1):
        loft(m, f, [(h + giro * .19, b + 3.30 * u, .38, .025, .03), (h + giro * .15, b + 3.34 * u, .40, .045, .04), (h + giro * .12, b + 3.47 * u, .39, .018, .02)], S, C, 6)
    with m.en(0):
        m.cajas(f, [(h + giro * .09 + d - .032, h + giro * .09 + d + .032, b + 3.445 * u, b + 3.47 * u, .385, .41) for d in (-.085, .075)], S, "#a5a49d")
        m.cajas(f, [(h + giro * .11 - .045, h + giro * .11 + .045, b + 3.245 * u, b + 3.262 * u, .37, .40)], S, "#a5a49d")


def tirador(m, f, x, b, lado, incl, alto, i=0):
    """Figura que tira de la cuerda, echada hacia atrás: dos piernas dobladas, tronco, brazos a la cuerda y cabeza."""
    k = alto / 2.05
    c = .10 + .025 * ((6 - i) % 3)

    def p(dx, dy):
        return (x + lado * (dx * k + dy * k * (incl * 3.2)), b + dy * k)
    color = "#e6e5df"
    for dx, z, col in ((.30, c - .025, "#cfcec8"), (0.0, c, color)):      # pierna de detrás y de delante
        placa(m, f, [p(-.52 + dx * .9, 0), p(-.30 + dx * .9, 0), p(-.22 + dx * .7, .10), p(-.12 + dx * .5, .50), p(-.05, .86), p(-.30, .90), p(-.30 + dx * .5, .52), p(-.40 + dx * .9, .13)],
              .07, z, "c_marmol", col)
    placa(m, f, [p(-.33, .80), p(-.04, .76), p(.14, 1.12), p(.24, 1.55), p(.08, 1.70), p(-.10, 1.62), p(-.20, 1.20)], .07, c + .035, "c_marmol", color)
    placa(m, f, [p(.04, 1.60), p(.12, 1.42), p(-.20, 1.18), p(-.58, 1.00), p(-.62, 1.12), p(-.26, 1.36)], .07, c + .055, "c_marmol", "#efeee8")
    disco(m, f, *p(.11, 1.78), .17 * k, .07, c + .05, "c_marmol", color, 11, False)
