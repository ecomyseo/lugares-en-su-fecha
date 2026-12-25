"""Lo común de la pieza powell_stockton. Todos los marcos tienen z = 0: la cota b es la altitud real (NAVD88)."""
import sys

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
from kit import *  # noqa: E402,F403
import cota  # noqa: E402

_, US, NT, _ = geo.eje_california()
US3 = np.array([US[0], US[1], 0.0])
NT3 = np.array([NT[0], NT[1], 0.0])


def suelo(s, t):
    x, y = geo.de_calle(s, t)
    return float(cota.cota(x, y))


def P(s, t, z):
    x, y = geo.de_calle(s, t)
    return np.array([float(x), float(y), float(z)])


def CAL(t, mira="sur"):
    """Marco sobre una línea t = cte; a = s (mira al sur) o -s (mira al norte)."""
    return Marco.calle(0.0, t, 0.0, mira)


class Cara:
    """Un lado de una huella: f, L (largo), lado (S, N, E, W = hacia dónde mira) y sus extremos en (s, t)."""

    def __init__(self, f, largo):
        self.f, self.L = f, largo
        ns, nt = float(f.n[:2] @ US), float(f.n[:2] @ NT)
        self.lado = ("E" if ns > 0 else "W") if abs(ns) > abs(nt) else ("N" if nt > 0 else "S")
        self.s0, self.t0 = (float(v) for v in geo.a_calle(*f.p(0, 0, 0)[:2]))
        self.s1, self.t1 = (float(v) for v in geo.a_calle(*f.p(largo, 0, 0)[:2]))
        self.s, self.t = (self.s0 + self.s1) / 2, (self.t0 + self.t1) / 2

    def a(self, q):
        """La coordenada de calle q (s en las caras S y N, t en las E y W) pasada a la a del marco."""
        u = (q - self.s0) / (self.s1 - self.s0) if self.lado in "SN" else (q - self.t0) / (self.t1 - self.t0)
        return float(u * self.L)

    def suelo_en(self, a, fuera=.15):
        x, y = self.f.p(a, 0, fuera)[:2]
        return float(cota.cota(x, y))

    def suelos(self, n=6):
        return [self.suelo_en(self.L * i / n) for i in range(n + 1)]


def poli_st(pts):
    """[(s, t), ...] -> polígono (x, y) del mundo."""
    return np.array([P(s, t, 0)[:2] for s, t in pts])


def caras_st(pts):
    return [Cara(f, l) for f, l in marcos_de(poli_st(pts), 0.0)]


def caras(bid):
    return [Cara(f, l) for f, l in marcos_de(huella(bid), 0.0)]


def por_lado(cs, lado, minimo=3.0):
    """La cara más larga que mira a ese lado."""
    L = [c for c in cs if c.lado == lado and c.L > minimo]
    return max(L, key=lambda c: c.L) if L else None


def reparto(L, n, margen):
    """Ejes de n vanos iguales dejando 'margen' de macizo a cada extremo."""
    if n == 1:
        return [L / 2]
    return list(np.linspace(margen, L - margen, n))


def lienzo(m, c, z1, slot, color, H=(), z0=None, c0=0.0, fondo=None, cortes=()):
    """El paño de una cara desde 1,5 m bajo la acera hasta z1, con sus huecos y jambas."""
    base = min(c.suelos()) - 1.5 if z0 is None else z0
    if z1 - base < .05 or c.L < .05:
        return
    H = list(H)
    if all(h.flecha < 1e-4 for h in H):
        pano(m, c.f, 0, c.L, base, z1, H, slot, color, c0, cortes)
    else:
        with m.en(0, 1):
            m.muro(c.f, 0, c.L, base, z1, H, slot, color, c=c0, fondo=fondo, orla=.3, cortes_b=cortes)
        with m.en(2):
            m.plano(c.f, 0, c.L, base, z1, c0, slot, color)


def calles(X, orla=.3):
    """Parte cada macizo entre huecos en una franja de 0,3 m a cada lado y el centro: la oclusión del alféizar se queda en la franja y no tiñe el macizo."""
    X = sorted(X)
    return sorted({*X, *[v for p, q in zip(X[:-1], X[1:]) if q - p > 2.6 * orla for v in (p + orla, q - orla)]})


def pano(m, f, a0, a1, b0, b1, H, slot, color, c=0.0, mas=(), bandas=()):
    """Muro con huecos rectos cortado en calles verticales (muchos menos triángulos que la retícula del kit)."""
    X = sorted({a0, a1, *[min(max(v, a0), a1) for h in H for v in (h.a - h.w / 2, h.a + h.w / 2)]})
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
            # cortes junto a cada hueco y bajo la cornisa: sin ellos la oclusión de un vértice tiñe la calle entera
            # bandas: relieves (abajo(a), arriba(a)); ningún vértice del muro puede caer dentro, o sale negro y tiñe el paño
            R_ = [(lo(x0), lo(x1), hi(x0), hi(x1)) for lo, hi in bandas]
            cortes = [y0]
            for v in sorted({*mas, b0 + .6, b0 + 2.2, b1 - 1.6, b1 - .7, *[h.b - .3 for h in H], *[h.b + h.h + .3 for h in H]}):
                if cortes[-1] + .28 < v < y1 - .28 and not any(min(r[0], r[1]) - .1 < v < max(r[2], r[3]) + .1 for r in R_):
                    cortes.append(v)
            pares = [(v, v) for v in cortes] + [(y1, y1)]
            for r in R_:
                for u, w in ((r[0] - .03, r[1] - .03), (r[2] + .03, r[3] + .03)):
                    if y0 + .01 < min(u, w) and max(u, w) < y1 - .01:
                        pares.append((u, w))
            pares.sort(key=lambda p_: p_[0] + p_[1])
            for (p, p2), (q, q2) in zip(pares[:-1], pares[1:]):
                Q.append(f.p([x0, x1, x1, x0], [p, p2, q2, q], c))
    if Q:
        with m.en(0, 1):
            m.cuad(np.array(Q), slot, color, marco=f)
        with m.en(2):
            m.plano(f, a0, a1, b0, b1, c, slot, color)
    with m.en(0):
        for h in H:
            m.jambas(f, h, slot, color, c)


def vent(m, f, h, tipo="guillotina", color="#e4ddcf", **k):
    """Ventana del kit solo a la altura de los ojos (primeros 7 m sobre la acera); más arriba, bastidor, travesaño y lunas.
    A media distancia la luna; de lejos, la luna a ras sobre el paño macizo."""
    cort = k.pop("cortina", None) or m.cortina()
    x, y = f.p(h.a, 0, .2)[:2]
    cerca = h.b - float(cota.cota(x, y)) < 3.0
    a0, a1 = h.a - h.w / 2, h.a + h.w / 2
    top = h.b + h.h - h.flecha
    caja_ = (a0, a1, h.b, h.b + h.h)
    z = -h.prof
    with m.en(0):
        if cerca:
            m.ventana(f, h, tipo, color=color, cortina=cort, **k)
        else:
            m.aro(f, a0, a1, h.b, top, .08, z, z - .07, "c_pintura", color)
            ym = (h.b + top) / 2
            if tipo == "abatible":
                m.cajas(f, [(h.a - .03, h.a + .03, h.b + .08, top - .08, z - .04, z - .012)], "c_pintura", color)
            elif tipo != "fija":
                m.cajas(f, [(a0 + .08, a1 - .08, ym - .03, ym + .03, z - .04, z - .012)], "c_pintura", color)
            if h.flecha > 1e-4:
                m.cristal(f, 0, 0, 0, 0, z - .045, caja_, cortina=cort, contorno=np.vstack([[a0, h.b], [a1, h.b], h.arco(10)[::-1]]))
                m.cajas(f, [(a0, a1, top - .03, top + .03, z - .04, z - .01)], "c_pintura", color)
            else:
                m.cristal(f, a0 + .07, a1 - .07, h.b + .07, top - .07, z - .045, caja_, cortina=cort)
    for nivel, prof in ((1, -.09), (2, .02)):
        with m.en(nivel):
            if h.flecha > 1e-4:
                m.cristal(f, 0, 0, 0, 0, prof, caja_, cortina=cort, contorno=np.vstack([[a0, h.b], [a1, h.b], h.arco(4)[::-1]]))
            else:
                m.cristal(f, a0, a1, h.b, h.b + h.h, prof, caja_, cortina=cort)


def chorreton(m, f, a, w, z, largo, slot, color, fuerza=.22, c=0.0):
    """Mancha que escurre bajo un alféizar o una cornisa: oscura arriba, del color del muro abajo."""
    with m.en(0):
        r = m.azar
        x = np.linspace(a - w / 2, a + w / 2, 5)
        l = np.minimum(largo * (.45 + .7 * r.random(5)), m.caida(f, a, w, z, 99.0))      # sin tapar el dintel de la ventana de abajo
        if l.max() < .05:
            return
        base = m.tinte(slot, color)
        osc = base * (1 - fuerza * (.5 + r.random(5)))[:, None]
        for i in range(4):
            q = f.p([x[i], x[i + 1], x[i + 1], x[i]], [z - l[i], z - l[i + 1], z, z], c + .005)
            m.cuad([q], slot, marco=f, C=np.array([[base, base, osc[i + 1], osc[i]]]))


def zocalo(m, c, slot, color, alto=.5, vuelo=.05, a0=0.0, a1=None):
    """Zócalo que sigue la cuesta, desde 0,4 m bajo la acera."""
    a1 = c.L if a1 is None else a1
    n = max(1, round((a1 - a0) / 2.5))
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        g0, g1 = c.suelo_en(p), c.suelo_en(q)
        m.cuad([c.f.p([p, q, q, p], [g0 - .4, g1 - .4, g1 + alto, g0 + alto], vuelo)], slot, color, marco=c.f)
        with m.en(0, 1):
            m.cuad([c.f.p([p, q, q, p], [g0 + alto, g1 + alto, g1 + alto, g0 + alto], [vuelo, vuelo, 0, 0])], slot, color, marco=c.f)


def suciedad(m, c, alto=1.6, fuerza=.3):
    g = c.suelos(2)
    x = [c.f.p(a, 0, d)[:2] for a in (0, c.L) for d in (-.4, .5)]
    lo, hi = np.min(x, 0), np.max(x, 0)
    m.manchas(((lo[0], lo[1], min(g) - .2), (hi[0], hi[1], max(g) + alto)), fuerza, "#40382e", hacia_abajo=False)


def azotea(m, poli, z, color="#6d6860", peto=0.0, color_peto="#9a968c", slot_peto="c_estuco"):
    p = np.asarray(poli, float)[:, :2]
    p = p[:-1] if np.allclose(p[0], p[-1]) else p
    T = triangular(p)
    V = np.column_stack([p, np.full(len(p), z)])[T]
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])[:, 2]
    V = np.where((n < 0)[:, None, None], V[:, ::-1], V)
    m.tri(V, "c_cubierta", color)
    if peto:
        m.peto(p, z, peto, slot_peto, color_peto)


def bloque(m, s0, s1, t0, t1, z0, z1, slot, color, tapa="#6d6860"):
    """Cuerpo macizo (casetón, chimenea ancha, caja de escalera)."""
    f = CAL(t0)
    m.caja(f, s0, s1, z0, z1, -(t1 - t0), 0, slot, color, sin=("abajo",), bisel=.02)


def tubo(m, s, t, z, alto, r=.12, color="#77787a"):
    m.barras([P(s, t, z)], [P(s, t, z + alto)], r * 2, "c_acero", color, lados=8)
    with m.en(0, 1):
        m.barras([P(s, t, z + alto)], [P(s, t, z + alto + .14)], r * 3, "c_acero", color, lados=8)


def chimenea(m, s, t, z, alto, w=.55, d=.55, color="#7a3b34", slot="c_ladrillo_klinker"):
    f = CAL(t - d / 2)
    m.caja(f, s - w / 2, s + w / 2, z, z + alto, -d, 0, slot, color, sin=("abajo",))
    with m.en(0, 1):
        m.caja(f, s - w / 2 - .07, s + w / 2 + .07, z + alto, z + alto + .14, -d - .07, .07, "c_piedra", "#a89c88", sin=("abajo",))
        m.caja(f, s - w / 2 + .1, s + w / 2 - .1, z + alto + .14, z + alto + .38, -d + .1, -.1, "c_terracota", "#8a5a44", sin=("abajo",))


def medianera(m, c, z1, slot, color, ventanas=(), z0=None, manchas=True):
    """Pared ciega (con los ventanucos que tenga: [(q, z, w, h)]), albardilla y churretes."""
    H = [Hueco(c.a(q), z, w, h, prof=.16) for q, z, w, h in ventanas]
    lienzo(m, c, z1, slot, color, H, z0=z0)
    for h in H:
        vent(m, c.f, h, "corredera", color="#d8d5cc")
        m.alfeizar(c.f, h, "c_estuco", "#b9b5aa")
        chorreton(m, c.f, h.a, h.w, h.b - .09, 1.2, slot, color, .2)
    with m.en(0, 1):
        m.caja(c.f, -.02, c.L + .02, z1, z1 + .12, -.28, .05, "c_hormigon", "#8d897f", sin=())
    if manchas:
        for i in range(int(c.L / 3.0)):
            chorreton(m, c.f, m.azar.uniform(.8, c.L - .8), m.azar.uniform(.4, 1.3), z1 - .02, m.azar.uniform(1.0, 3.5), slot, color, .14)
