"""Lo común de la pieza stockton_grant: paredes por caras de la huella, ventanas, suciedad y los tejados chinos.

Todas las paredes usan marcos con z = 0, así que la cota b es la altitud real (NAVD88)."""
import sys

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
from kit import *  # noqa: E402,F403
import cota  # noqa: E402

_, US, NT, _ = geo.eje_california()


def suelo(s, t):
    x, y = geo.de_calle(s, t)
    return float(cota.cota(x, y))


def P(s, t, z):
    x, y = geo.de_calle(s, t)
    return np.array([float(x), float(y), z])


def CAL(t, mira="sur"):
    """Marco sobre una línea t = cte; a = s (mira al sur) o -s (mira al norte)."""
    return Marco.calle(0.0, t, 0.0, mira)


class Cara:
    """Un lado de una huella: f, largo, lado (S, N, E, W = hacia dónde mira) y sus extremos en (s, t)."""

    def __init__(self, f, largo):
        self.f, self.L = f, largo
        ns, nt = float(f.n[:2] @ US), float(f.n[:2] @ NT)
        self.lado = ("E" if ns > 0 else "W") if abs(ns) > abs(nt) else ("N" if nt > 0 else "S")
        self.s0, self.t0 = (float(v) for v in geo.a_calle(*f.p(0, 0, 0)[:2]))
        self.s1, self.t1 = (float(v) for v in geo.a_calle(*f.p(largo, 0, 0)[:2]))
        self.s, self.t = (self.s0 + self.s1) / 2, (self.t0 + self.t1) / 2

    def a(self, q):
        """La coordenada de calle q (s en las caras S/N, t en las E/W) pasada a a del marco."""
        if self.lado in "SN":
            u = (q - self.s0) / (self.s1 - self.s0)
        else:
            u = (q - self.t0) / (self.t1 - self.t0)
        return float(u * self.L)

    def cabe(self, q, medio):
        a = self.a(q)
        return medio + .08 < a < self.L - medio - .08

    def suelos(self, n=5):
        return [suelo(self.s0 + (self.s1 - self.s0) * i / n, self.t0 + (self.t1 - self.t0) * i / n) for i in range(n + 1)]

    def suelo_en(self, a):
        u = a / self.L
        return suelo(self.s0 + (self.s1 - self.s0) * u, self.t0 + (self.t1 - self.t0) * u)


def caras(bid):
    return [Cara(f, l) for f, l in marcos_de(huella(bid), 0.0)]


def huecos(c, cols, filas, prof=.2, flecha=0.0):
    """cols: [(q, ancho)], filas: [(z0, alto, clave)]. Devuelve [(Hueco, clave)] de los que caben en la cara y quedan sobre la acera."""
    out = []
    for q, w in cols:
        if not c.cabe(q, w / 2):
            continue
        a = c.a(q)
        g = c.suelo_en(a)
        for z0, h, clave in filas:
            if z0 > g + .25:
                out.append((Hueco(a, z0, w, h, flecha=flecha, prof=prof), clave))
    return out


def chorreton(m, f, a, w, z, largo, slot, color, fuerza=.22, c=0.0):
    fuerza, z = fuerza * .45, z - .14
    """Mancha que escurre: un velo a ras del paño, oscuro arriba y del color del muro abajo."""
    with m.en(0):
        r = m.azar
        x = np.linspace(a - w / 2, a + w / 2, 5)
        l = np.minimum(largo * (.45 + .7 * r.random(5)), m.caida(f, a, w, z, 99.0))      # sin tapar el dintel de la ventana de abajo
        if l.max() < .05:
            return
        base = m.tinte(slot, color)
        osc = base * (1 - fuerza * (.5 + r.random(5)))[:, None]
        for i in range(4):
            q = f.p([x[i], x[i + 1], x[i + 1], x[i]], [z - l[i], z - l[i + 1], z, z], c + .004)
            m.cuad([q], slot, marco=f, C=np.array([[base, base, osc[i + 1], osc[i]]]))


def lienzo(m, c, z1, slot, color, H=(), z0=None, c0=0.0, fondo=None, orla=.22):
    """El paño de una cara desde 1,5 m bajo la acera hasta z1, con sus huecos."""
    base = min(c.suelos()) - 1.5 if z0 is None else z0
    if z1 - base < .05 or c.L < .05:
        return
    H = [h[0] if isinstance(h, tuple) else h for h in H]
    rectos = [h for h in H if h.flecha < 1e-4]
    if len(rectos) == len(H):
        pano(m, c.f, 0, c.L, base, z1, H, slot, color, c0, c.suelo_en)
    else:
        m.muro(c.f, 0, c.L, base, z1, H, slot, color, c=c0, fondo=fondo, orla=.3)


def calles(X, orla=.3):
    """Parte cada macizo entre huecos en una franja de 0,3 m a cada lado y el centro: la oclusión del alféizar se queda en la franja y no tiñe el macizo."""
    X = sorted(X)
    return sorted({*X, *[v for p, q in zip(X[:-1], X[1:]) if q - p > 2.6 * orla for v in (p + orla, q - orla)]})


def pano(m, f, a0, a1, b0, b1, H, slot, color, c=0.0, acera=None):
    """Muro con huecos rectos cortado por calles verticales (muchos menos triángulos que la retícula del kit)."""
    X = sorted({a0, a1, *[min(max(v, a0), a1) for h in H for v in (h.a - h.w / 2, h.a + h.w / 2)]})
    if acera:
        X = sorted(set(X) | {float(v) for p, q in zip(X[:-1], X[1:]) if q - p > 3 for v in np.arange(p + 2.5, q - 1, 2.5)})
    X = calles(X)
    Q = []
    for x0, x1 in zip(X[:-1], X[1:]):
        if x1 - x0 < .002:
            continue
        xm = (x0 + x1) / 2
        y = b0
        tramos = []
        for h in sorted((h for h in H if abs(h.a - xm) < h.w / 2), key=lambda h: h.b):
            if h.b > y + .002:
                tramos.append((y, min(h.b, b1)))
            y = max(y, h.b + h.h)
        if y < b1 - .002:
            tramos.append((y, b1))
        for y0, y1 in tramos:
            orlas = [v for h in H if abs(h.a - xm) < h.w / 2 for v in (h.b - .22, h.b + h.h + .38)]
            cortes = [y0]
            for v in sorted(orlas + [b0 + .6, b0 + 2.0, b1 - 1.6, b1 - .4, *np.arange(b0 + 5, b1 - 3, 3.0)] + ([acera(xm) + .7] if acera else [])):
                if cortes[-1] + .15 < v < y1 - .15:
                    cortes.append(v)
            cortes.append(y1)
            for p, q in zip(cortes[:-1], cortes[1:]):
                Q.append(f.p([x0, x1, x1, x0], [p, p, q, q], c))
    if Q:
        m.cuad(np.array(Q), slot, color, marco=f)
    with m.en(0, 1):
        for h in H:
            m.jambas(f, h, slot, color, c)


def zocalo(m, c, slot, color, alto=.5, vuelo=.05):
    """Zócalo sucio que sigue la cuesta."""
    n = max(1, round(c.L / 2.5))
    for i in range(n):
        a0, a1 = c.L * i / n, c.L * (i + 1) / n
        g0, g1 = c.suelo_en(a0), c.suelo_en(a1)
        Q = c.f.p([a0, a1, a1, a0], [g0 - .4, g1 - .4, g1 + alto, g0 + alto], vuelo)
        m.cuad([Q], slot, color, marco=c.f)
        with m.en(0, 1):
            m.cuad([c.f.p([a0, a1, a1, a0], [g0 + alto, g1 + alto, g1 + alto, g0 + alto], [vuelo, vuelo, 0, 0])], slot, color, marco=c.f)


def suciedad(m, c, alto=1.6, fuerza=.3):
    g = c.suelos(2)
    x = [c.f.p(a, 0, d)[:2] for a in (0, c.L) for d in (-.4, .5)]
    lo, hi = np.min(x, 0), np.max(x, 0)
    m.manchas(((lo[0], lo[1], min(g) - .2), (hi[0], hi[1], max(g) + alto)), fuerza, "#40382e", hacia_abajo=False)


def azotea(m, poli, z, color="#6d6860", peto=0.0, color_peto="#9a968c", casetas=()):
    p = np.asarray(poli, float)[:, :2]
    p = p[:-1] if np.allclose(p[0], p[-1]) else p
    T = triangular(p)
    m.tri(np.column_stack([p, np.full(len(p), z)])[T], "c_cubierta", color)
    if peto:
        m.peto(p, z, peto, "c_estuco", color_peto)
    for s, t, w, d, h in casetas:
        f = CAL(t)
        m.caja(f, s - w / 2, s + w / 2, z, z + h, -d, 0, "c_estuco_viejo", "#8f8a80", sin=("abajo",), bisel=.03)
        with m.en(0, 1):
            m.caja(f, s - w / 2 - .06, s + w / 2 + .06, z + h, z + h + .08, -d - .06, .06, "c_pintura", "#77736b", sin=("abajo",))
            m.barras([P(s + w, t + d, z), P(s + w + .5, t + d, z)], [P(s + w, t + d, z + .9), P(s + w + .5, t + d, z + .6)], .18, "c_acero", "#8a8c8a", lados=8)


# ------------------------------------------------------------------ tejados chinos

class Estilo:
    def __init__(self, teja="#b3a58c", canto="#8e2b33", sofito="#8a2f38", can="#6d8b88", lima=None, punta=None, bola=False):
        self.teja, self.canto, self.sofito, self.can = teja, canto, sofito, can
        self.lima, self.punta, self.bola = lima or canto, punta or canto, bola


def alero(m, f, a0, a1, z, vuelo, sube, est, dentro=0.0, ing=(True, True), alza=.55, c=0.0, canes=True, paso=.42):
    """Faldón chino sobre el lado a0..a1 de un muro (plano c del marco f). z = filo del alero. vuelo = lo que sale; sube = lo que
    levanta hasta arriba; dentro = lo que entra arriba hacia el interior del muro (tejados de torre). ing: extremos en lima (esquina)
    o cortados contra la pared; en ambos la punta se levanta."""
    e0, e1 = (vuelo if ing[0] else .25), (vuelo if ing[1] else .25)
    ancho = a1 - a0

    def punto(u, v, arriba=0.0):
        """u de 0 a 1 a lo largo del filo, v de 0 (filo) a 1 (arriba)."""
        x0 = a0 - e0 * (1 - v) + (dentro * v if ing[0] else 0)
        x1 = a1 + e1 * (1 - v) - (dentro * v if ing[1] else 0)
        a = x0 + (x1 - x0) * u
        l = x1 - x0
        k0 = max(0.0, 1 - (u * l) / 1.3) ** 2.2
        k1 = max(0.0, 1 - ((1 - u) * l) / 1.3) ** 2.2
        k = max(k0, k1)
        cc = c + vuelo * (1 - v) - dentro * v + .14 * k * (1 - v)
        b = z + sube * v ** 1.55 + alza * k * (1 - v) ** 2 + arriba
        a += (-.14 * k0 + .14 * k1) * (1 - v)
        return a, b, cc

    def rejilla_(us, vs, arriba=0.0):
        g = np.array([[punto(u, v, arriba) for v in vs] for u in us])
        return f.p(g[..., 0], g[..., 1], g[..., 2])

    def malla_(nu, nv, arriba, slot, color, reves=False):
        t = np.linspace(0, 1, nu + 1)
        t = .5 - .5 * np.cos(np.pi * t) if nu > 2 else t
        g = rejilla_(.35 * t + .65 * np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), arriba)
        Q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], 2).reshape(-1, 4, 3)
        if reves:
            Q = Q[:, ::-1]
        m.cuad(Q, slot, color, marco=f)

    n = int(max(6, min(10, ancho * 1.2)))
    for niv, nu, nv in ((0, n, 3), (1, 4, 2), (2, 2, 1)):
        with m.en(niv):
            malla_(nu, nv, 0.0, "c_teja_vidriada", est.teja)
            malla_(nu, nv, -.14, "c_pintura", est.sofito, reves=True)
    # canto del alero: banda del color del filo
    for niv, nu in ((0, n), (1, 4), (2, 2)):
        with m.en(niv):
            us = np.linspace(0, 1, nu + 1)
            A = rejilla_(us, [0.0], .06)[:, 0]
            B = rejilla_(us, [0.0], -.19)[:, 0]
            m.cuad(np.stack([B[:-1], B[1:], A[1:], A[:-1]], 1), "c_pintura", est.canto, marco=f)
    # tejas de canutillo y sus bocas
    largo = ancho + e0 + e1
    nt = max(3, int(largo / paso))
    vs = np.linspace(0, 1, 3)
    with m.en(0):
        for i in range(nt):
            u = (i + .5) / nt
            a_f = punto(u, 0)[0]
            pts = []
            for v in vs:
                x0 = a0 - e0 * (1 - v) + (dentro * v if ing[0] else 0)
                x1 = a1 + e1 * (1 - v) - (dentro * v if ing[1] else 0)
                if a_f < x0 + .05 or a_f > x1 - .05:
                    break
                pts.append(f.p(*punto((a_f - x0) / (x1 - x0), v, .02)))
            if len(pts) > 1:
                # canutillo: media caña de dos paños, sin tapas
                p = np.array(pts)
                lat, alto = f.u * .062, np.array([0, 0, .065])
                A, B, C = p - lat, p + alto, p + lat
                Q = np.concatenate([np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1), np.stack([B[:-1], C[:-1], C[1:], B[1:]], 1)])
                nq = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
                Q = np.where((nq[:, 2] < 0)[:, None, None], Q[:, ::-1], Q)
                m.cuad(Q, "c_teja_vidriada", varia(est.teja, .10, m.azar), marco=f)
            a_, b_, c_ = punto(u, 0, .035)
            g = np.linspace(0, 2 * math.pi, 7)[:-1]
            V = f.p(a_ + .062 * np.cos(g), b_ + .062 * np.sin(g), np.full(6, c_ + .05))
            m.tri([[V[0], V[k], V[k + 1]] for k in range(1, 5)], "c_teja_vidriada", varia("#d9cfb8", .06, m.azar), marco=f)
    with m.en(1):
        for i in range(0, nt, 2):
            u = (i + .5) / nt
            pts = [f.p(*punto(u, v, .03)) for v in (0, .5, 1)]
            m.barras(pts[:-1], pts[1:], .14, "c_teja_vidriada", est.teja)
    # caballete de arriba
    us = np.linspace(0, 1, 6)
    T = rejilla_(us, [1.0], .05)[:, 0]
    with m.en(0, 1):
        m.barras(T[:-1], T[1:], .15, "c_pintura", est.lima)
    # limas y puntas rizadas
    for lado, u, sg, esquina in ((0, 0.0, -1, ing[0]), (1, 1.0, 1, ing[1])):
        pts = [f.p(*punto(u, v, .08)) for v in np.linspace(1, 0, 5)]
        q = pts[-1]
        d = f.u * sg * (.8 if esquina else 1.0) + f.n * (.7 if esquina else .15)
        d /= np.linalg.norm(d)
        k = np.array([0, 0, 1.0])
        rizo = [q + d * x + k * y for x, y in ((0.0, 0.0), (.19, .09), (.3, .3), (.27, .45), (.14, .46))]
        with m.en(0, 1):
            m.barras(pts[:-1], pts[1:], .17, "c_pintura", est.lima)
            gr = [.17, .14, .11, .08]
            m.barras(rizo[:-1], rizo[1:], gr, "c_pintura", est.punta)
        if est.bola:
            with m.en(0, 1):
                m.torno(rizo[3] - k * .09, [(.01, -.02), (.11, .08), (.01, .2)], "c_pintura", est.punta, 5)
        with m.en(2):
            m.barras([pts[0], q], [q, rizo[2]], .18, "c_pintura", est.lima)
    # canes bajo el alero
    if canes:
        nk = max(1, round(ancho / 1.2))
        with m.en(0, 1):
            for a in np.linspace(a0 + .18, a1 - .18, nk + 1):
                L = [(a - .07, a + .07, z - .36, z - .15, c - .02, c + vuelo * .78)]
                m.cajas(f, L, "c_pintura", est.can, sin=("atras",))
                with m.en(0):
                    m.cajas(f, [] if ancho > 5 else [(a - .05, a + .05, z - .52, z - .36, c - .02, c + vuelo * .35)], "c_pintura", est.can, sin=("atras",))


# ------------------------------------------------------------------ versiones ligeras (presupuesto de triángulos)

def vent(m, f, h, tipo="guillotina", color="#e4ddcf", **k):
    """Ventana del kit solo de cerca; a media y larga distancia, bastidor y luna."""
    cort = k.pop("cortina", None) or m.cortina()
    with m.en(0):
        m.ventana(f, h, tipo, color=color, cortina=cort, **k)
    a0, a1 = h.a - h.w / 2, h.a + h.w / 2
    with m.en(1):
        m.aro(f, a0, a1, h.b, h.b + h.h, .09, -h.prof + .02, -h.prof, "c_pintura", color)
    with m.en(1, 2):
        m.cristal(f, a0, a1, h.b, h.b + h.h, -.08, (a0, a1, h.b, h.b + h.h), cortina=cort)


def lisa(m, f, h, color, barra=True, slot="c_pintura"):
    """Ventana alta y lejana: bastidor, travesaño y luna."""
    a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
    z = -h.prof
    cort = m.cortina()
    with m.en(0):
        m.aro(f, a0, a1, b0, b1, .07, z, z - .07, slot, color)
        if barra:
            y = b0 + h.h * .5
            m.plano(f, a0 + .06, a1 - .06, y - .035, y + .035, z - .02, slot, color)
        m.cristal(f, a0 + .07, a1 - .07, b0 + .07, b1 - .07, z - .05, (a0, a1, b0, b1), cortina=cort)
    with m.en(1):
        m.cristal(f, a0, a1, b0, b1, z, (a0, a1, b0, b1), cortina=cort)
    with m.en(2):
        m.cristal(f, a0, a1, b0, b1, -.06, (a0, a1, b0, b1), cortina=cort)


class Ligera(Malla):
    """La malla del kit con las molduras, recercados y alféizares recortados en los niveles 1 y 2."""

    def moldura(self, f, a0, a1, b, perfil, vuelo, alto, slot, color=None, vueltas=(0, 0), c=0.0, camino=None):
        with self.en(0):
            Malla.moldura(self, f, a0, a1, b, perfil, vuelo, alto, slot, color, vueltas, c, camino)
        with self.en(1):
            Malla.moldura(self, f, a0, a1, b, [(0, 0), (1, .5), (1, 1), (0, 1)], vuelo, alto, slot, color, vueltas, c, camino)

    def cornisa(self, f, a0, a1, b, perfil=CORNISA, vuelo=.8, alto=.7, slot="c_pintura", color=None, vueltas=(0, 0), c=0.0, camino=None, dentellon=0.0, mensula=0.0):
        self.moldura(f, a0, a1, b, perfil, vuelo, alto, slot, color, vueltas, c, camino)
        with self.en(2):
            Malla.moldura(self, f, a0, a1, b, [(0, 0), (1, .6), (0, 1)], vuelo, alto, slot, color, vueltas, c, camino)
        with self.en(0):
            if dentellon:
                self.dentellones(f, a0, a1, b + alto * .12, dentellon, alto * .18, vuelo * .30, slot, color, c)
            if mensula:
                self.mensulas(f, a0, a1, b + alto * .34, mensula, vuelo * .62, alto * .5, slot, color, c)

    def recercado(self, *a, **k):
        with self.en(0):
            Malla.recercado(self, *a, **k)

    def alfeizar(self, *a, **k):
        with self.en(0):
            Malla.alfeizar(self, *a, **k)

    def jambas(self, f, h, slot, color=None, c=0.0):
        with self.en(0):
            Malla.jambas(self, f, h, slot, color, c)

    def barras(self, P0, P1, grueso, slot, color=None, lados=4):
        """Los hierros finos: de tres caras y solo de cerca."""
        g = float(np.max(grueso))
        if g >= .1:
            Malla.barras(self, P0, P1, grueso, slot, color, lados)
            return
        with self.en(0):
            Malla.barras(self, P0, P1, grueso, slot, color, 3 if lados == 4 else lados)

    def cajas(self, f, L, slot, color=None, sin="atras", bisel=0.0, colores=None):
        """Las piezas menudas (dos lados de menos de 17 cm), solo de cerca."""
        A = np.asarray(L, float).reshape(-1, 6)
        if len(A) and (np.sort(np.abs(A[:, 1::2] - A[:, ::2]), 1)[:, 1] < .17).all():
            with self.en(0):
                Malla.cajas(self, f, L, slot, color, sin, bisel, colores)
            return
        Malla.cajas(self, f, L, slot, color, sin, bisel, colores)

    def escalera_incendios(self, f, a0, a1, pisos, vuelo=.95, slot="c_hierro", color="#1d1f1e", baranda=.92, lado=1, suelta=True, c=0.0):
        """Escalera de incendios más ligera que la del kit: pletinas, barandilla, tornapuntas y escalas."""
        for i, b in enumerate(pisos):
            with self.en(0, 1):
                self.cajas(f, [(a0, a1, b - .07, b, c + vuelo - .04, c + vuelo)], slot, color, sin=())
                for s in (a0, a1 - .04):
                    self.cajas(f, [(s, s + .04, b - .07, b, c, c + vuelo)], slot, color, sin=("atras", "delante"))
            with self.en(0):
                for y in np.arange(c + .12, c + vuelo - .08, .17):
                    self.plano(Marco(f.o, f.u), a0, a1, b - .012, b + .012, y, slot, color)
                    self.cuad([f.p([a0, a1, a1, a0], [b] * 4, [y + .09, y + .09, y, y])], slot, color, marco=f)
                x = np.linspace(a0, a1, max(2, round((a1 - a0) / .22)) + 1)
                self.barras(f.p(x, b, c + vuelo - .02), f.p(x, b + baranda, c + vuelo - .02), .016, slot, color)
                for s in (a0 + .02, a1 - .02):
                    z = np.arange(c + .2, c + vuelo - .1, .25)
                    self.barras(f.p(s, b, z), f.p(s, b + baranda, z), .016, slot, color)
                q = f.p([a0 + .02, a0 + .02, a1 - .02, a1 - .02], b + baranda, [c, c + vuelo - .02, c + vuelo - .02, c])
                self.barras(q[:-1], q[1:], .035, slot, color)
                self.barras(f.p([a0 + .05, a1 - .05], b - .6, c), f.p([a0 + .05, a1 - .05], b - .06, c + vuelo - .08), .04, slot, color)
            with self.en(1, 2):
                self.cuad([f.p([a0, a1, a1, a0], [b] * 4, [c + vuelo, c + vuelo, c, c]), f.p([a0, a1, a1, a0], [b - .03] * 4, [c, c, c + vuelo, c + vuelo])], slot, color, marco=f)
                self.caja(f, a0, a1, b + baranda - .05, b + baranda, c + vuelo - .05, c + vuelo, slot, color, sin=("atras", "lados", "abajo"))
            if i + 1 < len(pisos):
                y1 = pisos[i + 1]
                x0, x1 = (a0 + .35, a1 - .55) if lado > 0 else (a1 - .35, a0 + .55)
                for w in (c + .3, c + .72):
                    with self.en(0, 1):
                        Malla.barras(self, f.p(x0, b, w), f.p(x1, y1, w), .07, slot, color)
                with self.en(0):
                    t = np.linspace(.05, .97, max(3, round((y1 - b) / .3)))
                    self.barras(f.p(x0 + (x1 - x0) * t, b + (y1 - b) * t, c + .3), f.p(x0 + (x1 - x0) * t, b + (y1 - b) * t, c + .72), .05, slot, color)
                lado = -lado


def ligera(pz, nombre):
    m = pz.malla(nombre)
    m.__class__ = Ligera
    return m


def jonica(m, f, a, b, alto, r, c, slot="c_estuco", color="#dcd9ce", media=False):
    """Columna jónica estriada con sus volutas, sin gastar miles de triángulos."""
    ce = f.p(a, b, c)
    for niv, est, lados in ((0, 16, 32), (1, 0, 10), (2, 0, 5)):
        with m.en(niv):
            g = np.linspace(-90, 90, lados // 2 + 1) if media else np.linspace(0, 360, lados + 1)
            g = np.radians(g)
            d = np.sin(g)[:, None] * f.u + np.cos(g)[:, None] * f.n
            hon = 1 - (.075 * (np.arange(len(g)) % 2) if est else 0) * np.ones(len(g))
            tramos = [(r, .42), (r * .98, alto * .42), (r * .83, alto - r * 1.0)]
            anillos_ = [ce + d * (R * hon)[:, None] + f.k * y for R, y in tramos]
            for A, B in zip(anillos_[:-1], anillos_[1:]):
                m.cuad(np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1), slot, color, marco=f)
    with m.en(0, 1):
        m.torno(ce, [(r * 1.34, 0), (r * 1.34, .12), (r * 1.18, .17), (r * 1.26, .28), (r * 1.05, .34), (r, .42)], slot, color, 12,
                (-90, 90) if media else (0, 360), f)
        y = alto - r * .55
        m.caja(f, a - r * 1.3, a + r * 1.3, b + y + r * .15, b + alto, c - (0 if media else r * 1.15), c + r * 1.15, slot, color, sin=())
        m.barras(f.p([a - r * 1.05], [b + y], c + r * .92), f.p([a + r * 1.05], [b + y], c + r * .92), r * .3, slot, color)
    with m.en(0):
        for sg in (-1, 1):
            t = np.linspace(0, 3.4 * math.pi, 18)
            q = r * .43 * (1 - t / 13)
            pts = f.p(a + sg * r * 1.0 - sg * q * np.sin(t), b + alto - r * .62 + q * np.cos(t), c + r * .98)
            m.barras(pts[:-1], pts[1:], r * .13, slot, color, lados=3)
    with m.en(2):
        m.caja(f, a - r, a + r, b + alto - r, b + alto, c - r, c + r, slot, color, sin=())
