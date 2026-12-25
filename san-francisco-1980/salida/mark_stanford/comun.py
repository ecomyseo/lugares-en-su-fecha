"""Utilidades de la pieza mark_stanford. Todas las fachadas usan marcos con b = altitud real y puntos (s, t) del sistema de calle."""
import sys

sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
from kit import *  # noqa: E402,F403
import cota as _cota  # noqa: E402


def _cornisa(self, f, a0, a1, b, perfil=CORNISA, vuelo=.8, alto=.7, slot="c_pintura", color=None, vueltas=(0, 0), c=0.0, camino=None, dentellon=0.0, mensula=0.0):
    """La del kit, pero a media distancia y de lejos con un perfil de cuatro tramos (esta pieza tiene kilómetros de moldura)."""
    with self.en(0):
        self.moldura(f, a0, a1, b, perfil, vuelo, alto, slot, color, vueltas, c, camino)
    with self.en(1, 2):
        self.moldura(f, a0, a1, b, [(0, 0), (1, .5), (1, 1), (0, 1)], vuelo, alto, slot, color, vueltas, c, camino)
    if dentellon and camino is None:
        with self.en(0):
            self.dentellones(f, a0, a1, b + alto * .12, dentellon * 1.4, alto * .18, vuelo * .30, slot, color, c)


Malla.cornisa = _cornisa                                   # solo en el proceso de esta pieza


def XY(s, t):
    x, y = geo.de_calle(s, t)
    return float(x), float(y)


def PT(s, t, z):
    return np.array([*XY(s, t), z])


def suelo(s, t):
    return float(_cota.cota(*geo.de_calle(s, t)))


def cara(p, q):
    """(marco, largo) de la fachada que va de p a q en (s, t), de izquierda a derecha vista desde fuera."""
    a, b = XY(*p), XY(*q)
    return Marco.entre(a, b, 0.0), float(np.hypot(b[0] - a[0], b[1] - a[1]))


def st_de(f, a, c=0.0):
    """(s, t) del punto (a, c) de una fachada."""
    p = f.p(a, 0.0, c)
    s, t = geo.a_calle(p[0], p[1])
    return float(s), float(t)


def suelo_en(f, a, c=0.6):
    return suelo(*st_de(f, a, c))


# ------------------------------------------------------------ ventanas

def hoja_guillotina(m, f, h, color, palillos=2, sill=None, cerco=.07, seis=False):
    """Ventana de guillotina: de cerca cerco, travesaño, dos lunas a distinta hondura, palillos, jambas y alféizar; de lejos, la luna."""
    z = -h.prof
    a0, a1, b0, b1 = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h
    caja = (a0, a1, b0, b1)
    cort = m.cortina()
    ym = b0 + h.h * .5
    with m.en(2):
        m.cristal(f, a0, a1, b0, b1, .03, caja, "c_ventana", cort)
    with m.en(1):
        m.cristal(f, a0, a1, b0, b1, z * .7, caja, "c_ventana", cort)
    with m.en(0):
        x0, x1, y0, y1 = a0 + cerco, a1 - cerco, b0 + cerco, b1 - cerco
        m.cuad([f.p([a0, a1, x1, x0], [b0, b0, y0, y0], z), f.p([a1, a1, x1, x1], [b0, b1, y1, y0], z),
                f.p([a1, a0, x0, x1], [b1, b1, y1, y1], z), f.p([a0, a0, x0, x0], [b1, b0, y0, y1], z)], "c_pintura", color, marco=f)
        m.plano(f, x0, x1, ym - .035, ym + .035, z - .012, "c_pintura", color)
        if seis:                                             # 6 sobre 1: arriba sin tela; abajo, visillo (sfmemory 1292, 1974)
            m.cristal(f, x0, x1, ym, y1, z - .02, caja, "c_ventana", ("nada", 0))
            m.cristal(f, x0, x1, y0, ym, z - .05, (a0, a1, y0, ym), "c_ventana", ("visillo", .9) if cort[0] != "nada" else cort)
        else:
            m.cristal(f, x0, x1, ym, y1, z - .02, caja, "c_ventana", cort)
            m.cristal(f, x0, x1, y0, ym, z - .05, caja, "c_ventana", cort)
        if seis:
            palillos = 2
            med = (ym + .035 + y1) / 2
            m.cajas(f, [(x0, x1, med - .011, med + .011, z - .02, z - .006)], "c_pintura", color, sin=("atras", "lados", "abajo"))
        if palillos and (seis or h.b < 112 or h.h > 2.5):
            L = [(x0 + (x1 - x0) * i / (palillos + 1) - .012, x0 + (x1 - x0) * i / (palillos + 1) + .012, ym + .035, y1, z - .02, z - .006) for i in range(1, palillos + 1)]
            m.cajas(f, L, "c_pintura", color, sin=("atras", "arriba", "abajo"))
        if sill:
            m.caja(f, a0, a1, b0, b0 + .085, z, .085, "c_piedra", sill, sin=("atras", "lados", "abajo"))


def jambas(m, f, h, slot, color):
    w, p, y = h.w / 2, -h.prof, h.b + h.h - h.flecha
    L, R = h.a - w, h.a + w
    with m.en(0):
        if h.flecha > 1e-4:
            m.jambas(f, h, slot, color, 0.0)
        else:                                               # sin la cara de abajo, que la tapa el alféizar o no se ve
            m.cuad([f.p([L, L, L, L], [h.b, h.b, y, y], [p, 0, 0, p])[[1, 0, 3, 2]], f.p([R, R, R, R], [h.b, h.b, y, y], [0, p, p, 0])[[1, 0, 3, 2]],
                    f.p([R, L, L, R], [y] * 4, [0, 0, p, p])], slot, color, marco=f)


def pano(m, f, a0, a1, b0, b1, huecos, slot, color, c=0.0, cortes_b=()):
    """Muro sin jambas automáticas (las pone cada ventana, solo de cerca)."""
    with m.en(0, 1):
        m.muro(f, a0, a1, b0, b1, huecos, slot, color, c=c, orla=0, jambas=False, cortes_b=cortes_b)
    with m.en(2):                                    # de lejos el paño va entero y las lunas, un dedo por delante
        m.plano(f, a0, a1, b0, b1, c, slot, color)


def ventanas(m, f, huecos, muro_slot, muro_color, color="#d6d0bd", palillos=2, sill=None, seis=False):
    for h in huecos:
        jambas(m, f, h, muro_slot, muro_color)
        hoja_guillotina(m, f, h, color, palillos, sill, seis=seis)


def pinaculo(m, p, alto, radio, slot, color):
    """Remate gótico: fuste cuadrado, collarín, aguja y bola."""
    f = Marco(p, (1, 0, 0))
    with m.en(0):
        m.torno(p, [(radio, 0), (radio, alto * .34), (radio * 1.45, alto * .38), (radio * 1.45, alto * .45), (radio * .8, alto * .5),
                    (radio * .34, alto * .82), (radio * .7, alto * .88), (radio * .6, alto * .95), (0.0, alto)], slot, color, 5, marco=f, suave=30)
    with m.en(1):
        m.torno(p, [(radio, 0), (radio * 1.2, alto * .45), (0.0, alto)], slot, color, 4, marco=f, suave=20)


def florón(m, f, a, b, r, slot, color, c=0.0, n=7):
    """Medallón redondo en relieve sobre la fachada."""
    with m.en(0):
        t = np.linspace(0, 2 * math.pi, n + 1)
        prev = None
        for rr, cc in ((r, 0.0), (r * .85, .07), (r * .55, .02), (0.001, .08)):
            P = f.p(a + rr * np.cos(t), b + rr * np.sin(t), c + cc)
            if prev is not None:
                m.cuad(np.stack([prev[:-1], prev[1:], P[1:], P[:-1]], 1), slot, color, marco=f)
            prev = P


# ------------------------------------------------------------ columnas y balaustradas ligeras (las del kit cuestan diez veces más)

def baranda(m, f, a0, a1, b, alto=.95, paso=.3, slot="c_piedra", color=None, c=0.0, grueso=.22, radio=.07):
    z = alto * .14
    with m.en(0, 1):
        m.caja(f, a0, a1, b, b + z, c - grueso / 2, c + grueso / 2, slot, color, sin=("abajo",))
        m.caja(f, a0, a1, b + alto - z, b + alto, c - grueso / 2 - .02, c + grueso / 2 + .02, slot, color, sin=())
    n = max(1, round((a1 - a0) / paso))
    xs = a0 + (np.arange(n) + .5) * (a1 - a0) / n
    h = alto - 2 * z
    with m.en(0):
        for x in xs:
            m.torno(f.p(x, b + z, c), [(radio * .5, 0), (radio, h * .32), (radio * .42, h * .76), (radio * .62, h)], slot, color, 5, marco=f, suave=50)
    with m.en(1):
        m.plano(f, a0, a1, b + z, b + alto - z, c, slot, "#8d857a")
    with m.en(2):
        m.plano(f, a0, a1, b, b + alto, c, slot, color)


def columnilla(m, f, a, b, alto, radio, slot="c_terracota", color=None, c=0.0, n=8):
    """Media columna con basa y capitel de campana."""
    R = radio
    with m.en(0):
        m.torno(f.p(a, b, c), [(R * 1.35, 0), (R * 1.35, R * .5), (R, R * .8), (R * .86, alto - R * 2.4), (R, alto - R * 2.2), (R * .9, alto - R * 2.0),
                               (R * 1.55, alto - R * .5), (R * 1.7, alto - R * .45), (R * 1.7, alto)], slot, color, n, (-100, 100), marco=f, suave=45)
    with m.en(1):
        m.torno(f.p(a, b, c), [(R, 0), (R * .86, alto - R * 2), (R * 1.6, alto)], slot, color, 3, (-90, 90), marco=f)
